"""
ClawBot 微信推送 Bridge
通过 subprocess 调用 openclaw message send 将消息发送到微信。

支持两种运行模式：
  1. HTTP 中转模式（供外部系统调用）：
       python clawbot_bridge.py --serve
       然后 POST http://127.0.0.1:7042/send  {"text": "..."}

  2. 直接调用模式（main.py 直接 import）：
       from clawbot_bridge import send_to_wechat
       send_to_wechat("hello from Python!")

前置要求：
  - openclaw CLI 在 PATH 中（通常在 D:\\QClaw\\...\\bin\\openclaw.cmd）
  - wechat-access 通道已配置并有活跃连接（Windows QQ/腾讯通在线）
  - 或通过 config.py 中的 WECOM_WEBHOOK_URL 配置企业微信降级
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional

# ── 配置 ────────────────────────────────────────────────
BRIDGE_PORT = 7042
BRIDGE_HOST = "127.0.0.1"

try:
    from config import WECOM_WEBHOOK_URL, CLAWBOT_WECHAT_USER_ID
except ImportError:
    WECOM_WEBHOOK_URL = os.environ.get(
        "WECOM_WEBHOOK_URL",
        "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=07f3a10c-d393-4942-8a51-d3190ab06fe7"
    )
    CLAWBOT_WECHAT_USER_ID = os.environ.get("CLAWBOT_WECHAT_USER_ID", "376710261")


def safe_print(msg: str) -> None:
    """Windows GBK 控制台安全输出"""
    try:
        print(msg)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "gbk"
        print(msg.encode(enc, errors="replace").decode(enc, errors="replace"))


# ── 核心：调用 openclaw message send ────────────────────
def _run_openclaw(args: list, timeout: int = 30) -> tuple[int, str]:
    """
    调用 openclaw CLI 并返回 (returncode, stdout+stderr)。
    Windows 下必须用 cmd /c 来处理 .cmd 文件扩展名。
    """
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        ["cmd", "/c", "openclaw"] + args,
        capture_output=True,
        text=False,
        timeout=timeout,
        env=env,
    )

    def decode_raw(raw: bytes) -> str:
        for enc in ("utf-8", "gbk", "cp936"):
            try:
                return raw.decode(enc)
            except Exception:
                pass
        return raw.decode("utf-8", errors="replace")

    combined = decode_raw(result.stdout) + decode_raw(result.stderr)
    return result.returncode, combined


def _send_via_openclaw_cli(text: str) -> tuple[bool, str]:
    """通过 openclaw message send 发送。返回 (ok, reason)"""
    args = [
        "message", "send",
        "--channel", "wechat-access",
        "--target", str(CLAWBOT_WECHAT_USER_ID),
        "--message", text,
        "--json",
    ]
    code, output = _run_openclaw(args, timeout=30)

    for line in output.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                data = json.loads(line)
                ok = data.get("result", {}).get("ok", False) if isinstance(data, dict) else data.get("ok", False)
                return ok, "ok" if ok else line[:200]
            except Exception:
                pass

    if "没有可用的 WebSocket 连接" in output or "no available WebSocket" in output.lower():
        return False, "no_connection"
    return code == 0, "ok" if code == 0 else f"exit_{code}"


def _send_via_wecom(text: str) -> bool:
    """通过企业微信 webhook 降级发送"""
    if not WECOM_WEBHOOK_URL:
        return False
    try:
        body = {"msgtype": "markdown", "markdown": {"content": text}}
        import urllib.request
        req = urllib.request.Request(
            WECOM_WEBHOOK_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
        return result.get("errcode", -1) == 0
    except Exception as e:
        safe_print(f"[Bridge] 企业微信降级失败: {e}")
        return False


def send_to_wechat(text: str, dry_run: bool = False) -> dict:
    """
    发送文本到微信。
    优先 openclaw → wechat-access，无连接时降级到企业微信。
    """
    safe_print(f"[Bridge] 发送: {text[:60]}...")

    if dry_run:
        return {"ok": True, "detail": f"[dry-run] {text[:100]}"}

    ok, reason = _send_via_openclaw_cli(text)

    if ok:
        return {"ok": True, "detail": "微信推送成功"}

    if reason == "no_connection" and WECOM_WEBHOOK_URL:
        safe_print("[Bridge] wechat-access 无连接，降级到企业微信...")
        fallback_ok = _send_via_wecom(text)
        return {"ok": fallback_ok, "detail": "降级企业微信" if fallback_ok else "降级失败"}

    return {"ok": False, "detail": reason}


def _md_to_plain(content: str) -> str:
    text = content
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1: \2', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'#{1,6}\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^>\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


# ── HTTP Bridge ─────────────────────────────────────────
class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/send":
            self.send_error(404, "Not Found")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
        except Exception as e:
            self.send_error(400, f"Bad Request: {e}")
            return

        text = body.get("text", "")
        if not text:
            self.send_error(400, "Missing 'text' field")
            return

        result = send_to_wechat(text)
        self.send_response(200 if result["ok"] else 502)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())

    def log_message(self, fmt, *args):
        safe_print(f"[Bridge] {fmt % args}")


def start_bridge(port: int = BRIDGE_PORT):
    srv = HTTPServer((BRIDGE_HOST, port), _Handler)
    safe_print(f"[Bridge] HTTP 中转已启动 → http://{BRIDGE_HOST}:{port}/send")
    safe_print(f"[Bridge] 目标用户：{CLAWBOT_WECHAT_USER_ID}")
    safe_print("[Bridge] 按 Ctrl+C 停止服务")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
        safe_print("[Bridge] 服务已停止")


# ── CLI 主入口 ─────────────────────────────────────────
def main():
    import argparse
    parser = argparse.ArgumentParser(description="ClawBot 微信推送 Bridge")
    parser.add_argument("--serve", action="store_true", help="启动 HTTP 中转服务器")
    parser.add_argument("--port", type=int, default=BRIDGE_PORT)
    parser.add_argument("--test", action="store_true", help="发送测试消息后退出")
    args = parser.parse_args()

    if args.serve:
        start_bridge(port=args.port)
        return

    if args.test:
        msg = f"ClawBot Bridge 测试成功！\n时间：{time.strftime('%Y-%m-%d %H:%M:%S')}"
        result = send_to_wechat(msg)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    # 无参数：交互模式
    print("ClawBot Bridge - 输入消息发送（输入 exit 退出）")
    while True:
        try:
            text = input("> ")
        except EOFError:
            break
        if text.strip().lower() == "exit":
            break
        if not text.strip():
            continue
        result = send_to_wechat(text)
        print(f"结果: {result}")


if __name__ == "__main__":
    main()

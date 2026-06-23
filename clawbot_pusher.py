"""
ClawBot 微信推送器
优先通过 openclaw message send 发微信（需 wechat-access 通道在线），
无连接时自动降级到企业微信。

推送器接口（统一抽象）：
  pusher.push_text(text)    -> bool
  pusher.push_markdown(md)  -> bool
  pusher.is_configured()    -> bool
"""
import re
import subprocess
import os
import json
import sys

# ── 配置（优雅降级） ────────────────────────────────────
try:
    from config import WECOM_WEBHOOK_URL, CLAWBOT_WECHAT_USER_ID
except ImportError:
    WECOM_WEBHOOK_URL = os.environ.get(
        "WECOM_WEBHOOK_URL",
        "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=07f3a10c-d393-4942-8a51-d3190ab06fe7"
    )
    CLAWBOT_WECHAT_USER_ID = os.environ.get("CLAWBOT_WECHAT_USER_ID", "376710261")

OPENCLAW_BIN = r"D:\QClaw\v0.2.27.560\resources\openclaw\config\bin\openclaw.cmd"


def safe_print(msg: str) -> None:
    """Windows GBK 控制台安全输出"""
    try:
        print(msg)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "gbk"
        print(msg.encode(enc, errors="replace").decode(enc, errors="replace"))


# ── 核心：调用 openclaw message send ────────────────────
def _run_openclaw(args: list, timeout: int = 30) -> tuple[int, str]:
    """调用 openclaw CLI，返回 (returncode, combined_output)"""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        ["cmd", "/c", "openclaw"] + args,
        capture_output=True,
        text=False,
        timeout=timeout,
        env=env,
    )

    def dec(raw: bytes) -> str:
        for enc in ("utf-8", "gbk", "cp936"):
            try:
                return raw.decode(enc)
            except Exception:
                pass
        return raw.decode("utf-8", errors="replace")

    return result.returncode, dec(result.stdout) + dec(result.stderr)


# ── 企业微信降级推送 ────────────────────────────────────
def _send_via_wecom(text: str) -> bool:
    """通过企业微信 webhook 发送（降级方案）"""
    if not WECOM_WEBHOOK_URL:
        safe_print("[ClawBot] 未配置企业微信 Webhook，降级失败")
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
        ok = result.get("errcode", -1) == 0
        if not ok:
            safe_print(f"[ClawBot] 企业微信返回错误: {result.get('errmsg', '')}")
        return ok
    except Exception as e:
        safe_print(f"[ClawBot] 企业微信降级失败: {e}")
        return False


def _md_to_plain(content: str) -> str:
    text = content
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1: \2', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'#{1,6}\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^>\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


# ── openclaw message send ────────────────────────────────
def _send_via_openclaw_cli(text: str) -> tuple[bool, str]:
    """
    通过 subprocess 调用 openclaw message send。
    返回 (ok: bool, reason: str)
    """
    safe_print(f"[ClawBot] 通过 openclaw message send 发送...")
    args = [
        "message", "send",
        "--channel", "wechat-access",
        "--target", str(CLAWBOT_WECHAT_USER_ID),
        "--message", text,
        "--json",
    ]
    code, output = _run_openclaw(args, timeout=30)

    # 解析 JSON 输出
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                data = json.loads(line)
                ok = data.get("result", {}).get("ok", False) if isinstance(data, dict) else data.get("ok", False)
                if ok:
                    safe_print("[ClawBot] ✅ 微信推送成功（openclaw）")
                    return True, "ok"
                # 发送了但返回 ok=false
                safe_print(f"[ClawBot] 微信推送返回失败: {line[:200]}")
                return False, line[:200]
            except Exception:
                pass

    # 检查常见错误
    if "没有可用的 WebSocket 连接" in output or "no available WebSocket" in output.lower():
        safe_print("[ClawBot] ⚠️  wechat-access 通道无活跃连接（需 Windows QQ/腾讯通在线）")
        return False, "no_connection"
    if code == 0:
        safe_print("[ClawBot] ✅ 推送成功")
        return True, "ok"
    safe_print(f"[ClawBot] ❌ 推送失败 (code={code})")
    return False, f"exit_{code}"


# ── 主推送器类 ─────────────────────────────────────────
class ClawBotPusher:
    def is_configured(self) -> bool:
        """始终返回 True，因为支持降级到企业微信"""
        return True

    def push_text(self, text: str) -> bool:
        """
        发送文本。优先 openclaw → wechat-access，
        连接不可用时降级到企业微信。
        """
        # 尝试 openclaw message send
        ok, reason = _send_via_openclaw_cli(text)

        if ok:
            return True

        if reason == "no_connection" and WECOM_WEBHOOK_URL:
            safe_print("[ClawBot] 🔄 降级到企业微信...")
            return _send_via_wecom(text)

        # 其他失败也降级
        if WECOM_WEBHOOK_URL:
            return _send_via_wecom(text)
        return False

    def push_markdown(self, content: str) -> bool:
        """Markdown 转纯文本后发送"""
        return self.push_text(_md_to_plain(content))

import json
import sys
import requests
from config import REQUEST_TIMEOUT, REQUEST_HEADERS, WECOM_MARKDOWN_MAX_BYTES


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode(sys.stdout.encoding or "utf-8", errors="replace").decode(sys.stdout.encoding or "utf-8", errors="replace"))


class WechatPusher:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def push_markdown(self, content: str) -> bool:
        if not self.webhook_url:
            _safe_print("[WechatPusher] 未配置 Webhook URL，消息内容如下：\n")
            _safe_print(content)
            _safe_print("\n--- END ---")
            return False

        content_bytes = content.encode("utf-8")
        if len(content_bytes) > WECOM_MARKDOWN_MAX_BYTES:
            content = content_bytes[:WECOM_MARKDOWN_MAX_BYTES].decode("utf-8", errors="ignore")
            idx = content.rfind("\n")
            if idx > 0:
                content = content[:idx] + "\n> ...(内容过长已截断)"

        payload = {
            "msgtype": "markdown",
            "markdown": {"content": content},
        }

        try:
            resp = requests.post(
                self.webhook_url,
                json=payload,
                headers=REQUEST_HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
            data = resp.json()
            if data.get("errcode") == 0:
                _safe_print("[WechatPusher] 推送成功")
                return True
            else:
                _safe_print(f"[WechatPusher] 推送失败: {data}")
                return False
        except Exception as e:
            _safe_print(f"[WechatPusher] 请求异常: {e}")
            return False

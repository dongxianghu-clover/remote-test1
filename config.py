import os
from datetime import date, timedelta


WECOM_WEBHOOK_URL = os.environ.get(
    "WECOM_WEBHOOK_URL",
    "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=07f3a10c-d393-4942-8a51-d3190ab06fe7"
)

_YESTERDAY = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
TARGET_DATE = os.environ.get("TARGET_DATE", _YESTERDAY)

RADARAI_LIST_URL = "https://radarai.top/updates"

QBITAI_URL = "https://www.qbitai.com/category/%e8%b5%84%e8%ae%af"
QBITAI_AJAX_URL = "https://www.qbitai.com?cat=21&page={page}"

FUTURETOOLS_URL = "https://futuretools.io/news"
FUTURETOOLS_PAGE_URL = "https://futuretools.io/news?page={page}"

ANALYTICSINSIGHT_URL = "https://www.analyticsinsight.net/latest-news"

REQUEST_TIMEOUT = 30
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

WECOM_MARKDOWN_MAX_BYTES = 4096

TRANSLATE_FROM = "en"
TRANSLATE_TO = "zh"

BAIDU_APPID = os.environ.get("BAIDU_APPID", "20260622002635797")
BAIDU_SECRET = os.environ.get("BAIDU_SECRET", "GboryRc8Q5iagr_cXSW9")

# ── ClawBot 微信推送配置 ──────────────────────────────────
CLAWBOT_GATEWAY_URL = os.environ.get(
    "CLAWBOT_GATEWAY_URL", "http://127.0.0.1:7041"
)
CLAWBOT_GATEWAY_TOKEN = os.environ.get(
    "CLAWBOT_GATEWAY_TOKEN", "80d12c2f57c1f67aec12b75e630749bb95df2fc38e68c7d8"
)
# 推送目标：留空则推送给自己（config 中配置的 wechat-access userId）
CLAWBOT_WECHAT_USER_ID = os.environ.get("CLAWBOT_WECHAT_USER_ID", "376710261")

import time
import json
import hashlib
import random
import requests
from config import TRANSLATE_FROM, TRANSLATE_TO, BAIDU_APPID, BAIDU_SECRET


def _translate_baidu(text: str) -> str:
    if not BAIDU_APPID or not BAIDU_SECRET:
        return text
    salt = str(random.randint(32768, 65536))
    sign_raw = BAIDU_APPID + text + salt + BAIDU_SECRET
    sign = hashlib.md5(sign_raw.encode("utf-8")).hexdigest()
    params = {
        "q": text,
        "from": TRANSLATE_FROM,
        "to": TRANSLATE_TO,
        "appid": BAIDU_APPID,
        "salt": salt,
        "sign": sign,
    }
    try:
        resp = requests.get("https://fanyi-api.baidu.com/api/trans/vip/translate",
                            params=params, timeout=15)
        data = resp.json()
        if "trans_result" in data:
            return data["trans_result"][0]["dst"]
        return text
    except Exception:
        return text


def translate_text(text: str) -> str:
    if not text or not text.strip():
        return text
    if BAIDU_APPID and BAIDU_SECRET:
        for attempt in range(3):
            result = _translate_baidu(text)
            if result != text:
                return result
            time.sleep(1.0)
        return text
    return text


def translate_articles(articles: list[dict]) -> list[dict]:
    for art in articles:
        if art.get("lang") == "en":
            art["title_cn"] = translate_text(art.get("title", ""))
            summary = art.get("summary", "")
            if summary:
                art["summary_cn"] = translate_text(summary[:1500])
            time.sleep(1.0)
        else:
            art["title_cn"] = art.get("title", "")
            art["summary_cn"] = art.get("summary", "")
    return articles

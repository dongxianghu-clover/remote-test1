import re
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from config import QBITAI_URL, QBITAI_AJAX_URL, REQUEST_HEADERS, REQUEST_TIMEOUT


class QbitAIScraper:
    def __init__(self, target_date: str):
        self.target_date = target_date
        self.target_dt = datetime.strptime(target_date, "%Y-%m-%d").date()
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)

    def _fetch_soup(self, url: str) -> BeautifulSoup:
        resp = self.session.get(url, timeout=REQUEST_TIMEOUT)
        resp.encoding = "utf-8"
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")

    def _parse_relative_date(self, text: str) -> str | None:
        text = text.strip()
        now = datetime.now()

        m = re.match(r"(\d+)小时前", text)
        if m:
            hours = int(m.group(1))
            return (now - timedelta(hours=hours)).strftime("%Y-%m-%d")

        m = re.match(r"昨天\s*(\d{2}:\d{2})?", text)
        if m:
            return (now - timedelta(days=1)).strftime("%Y-%m-%d")

        m = re.match(r"前天\s*(\d{2}:\d{2})?", text)
        if m:
            return (now - timedelta(days=2)).strftime("%Y-%m-%d")

        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
        if m:
            return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

        return None

    def get_articles(self) -> list[dict]:
        articles = []
        seen_urls = set()

        for page in range(1, 4):
            url = QBITAI_AJAX_URL.format(page=page) if page > 1 else QBITAI_URL
            soup = self._fetch_soup(url)

            cards = soup.select("div.picture_text") if page == 1 else soup.select(".picture_text")

            for card in cards:
                title_el = card.select_one(".text_box h4 a")
                if not title_el:
                    continue

                href = title_el.get("href", "")
                if href in seen_urls:
                    continue
                seen_urls.add(href)

                time_el = card.select_one(".info span.time")
                time_text = time_el.get_text(strip=True) if time_el else ""
                article_date = self._parse_relative_date(time_text)

                if article_date != self.target_date:
                    continue

                excerpt_el = card.select_one(".text_box > p")
                summary = ""
                if excerpt_el:
                    inner_p = excerpt_el.find("p")
                    summary = inner_p.get_text(strip=True) if inner_p else excerpt_el.get_text(strip=True)

                author_el = card.select_one(".info span.author a")
                author = author_el.get_text(strip=True) if author_el else ""

                articles.append({
                    "title": title_el.get_text(strip=True),
                    "date": time_text,
                    "summary": summary,
                    "author": author,
                    "url": href,
                    "source": "量子位",
                    "lang": "zh",
                })

            if len(cards) == 0:
                break

        return articles

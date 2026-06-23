import re
import requests
from bs4 import BeautifulSoup
from config import RADARAI_LIST_URL, REQUEST_HEADERS, REQUEST_TIMEOUT, TARGET_DATE

BASE_URL = "https://radarai.top"


class RadarAIScraper:
    def __init__(self, target_date: str = TARGET_DATE):
        self.target_date = target_date
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)

    def _fetch_page(self, url: str) -> BeautifulSoup:
        resp = self.session.get(url, timeout=REQUEST_TIMEOUT)
        resp.encoding = "utf-8"
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")

    def get_today_articles(self) -> list[dict]:
        soup = self._fetch_page(RADARAI_LIST_URL)
        articles = []

        for card in soup.select("article.post-card.updates-feed-card"):
            title_link = card.select_one("a.post-title-link")
            if not title_link:
                continue

            time_el = card.select_one("time")
            date_text = time_el.get_text(strip=True) if time_el else ""
            date_part = date_text.split(" ")[0] if " " in date_text else date_text

            if date_part != self.target_date:
                continue

            summary_el = card.select_one("p.post-summary")
            summary = summary_el.get_text(strip=True) if summary_el else ""

            type_badge = card.select_one("span.post-type-badge")
            article_type = type_badge.get_text(strip=True) if type_badge else ""

            href = title_link.get("href", "")
            if href and not href.startswith("http"):
                href = BASE_URL + href

            articles.append({
                "title": title_link.get_text(strip=True),
                "date": date_text,
                "summary": summary,
                "type": article_type,
                "url": href,
            })

        return articles

    def get_article_detail(self, url: str) -> str:
        soup = self._fetch_page(url)
        content_el = soup.select_one("#markdown-content")
        if not content_el:
            return ""
        return content_el.get_text("\n", strip=True)

    @staticmethod
    def parse_detail_sections(raw_md: str) -> dict:
        sections = {
            "core_insight": "",
            "highlights": [],
            "sources": [],
        }

        insight_match = re.search(
            r"##\s*🔍\s*核心洞察\s*\n(.+?)(?=\n##\s|\Z)",
            raw_md, re.DOTALL
        )
        if insight_match:
            sections["core_insight"] = insight_match.group(1).strip()

        highlights_match = re.search(
            r"##\s*🚀\s*重点动态\s*\n([\s\S]*?)(?=\n##\s*\S|\Z)",
            raw_md, re.DOTALL
        )
        if highlights_match:
            for line in highlights_match.group(1).strip().split("\n"):
                line = line.strip()
                if line.startswith("- "):
                    sections["highlights"].append(line[2:].strip())

        sources_match = re.search(
            r"##\s*🔗\s*Sources\s*\n([\s\S]*?)(?=\n##\s|\Z)",
            raw_md, re.DOTALL
        )
        if sources_match:
            for line in sources_match.group(1).strip().split("\n"):
                line = line.strip()
                if line.startswith("["):
                    sections["sources"].append(line)

        return sections

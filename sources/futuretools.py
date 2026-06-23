import requests
from bs4 import BeautifulSoup
from config import FUTURETOOLS_URL, FUTURETOOLS_PAGE_URL, REQUEST_HEADERS, REQUEST_TIMEOUT


class FutureToolsScraper:
    def __init__(self, target_date: str):
        self.target_date = target_date
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)

    def _fetch_soup(self, url: str) -> BeautifulSoup:
        resp = self.session.get(url, timeout=REQUEST_TIMEOUT)
        resp.encoding = "utf-8"
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")

    def get_articles(self) -> list[dict]:
        articles = []
        seen_titles = set()

        for page in range(1, 5):
            url = FUTURETOOLS_PAGE_URL.format(page=page) if page > 1 else FUTURETOOLS_URL
            soup = self._fetch_soup(url)

            day_headers = soup.select("h2.font-display.text-sm.font-semibold")
            card_containers = soup.select(".space-y-2 > .rounded-xl")

            for card in card_containers:
                title_el = card.select_one("a[target=_blank] p.select-text")
                if not title_el:
                    title_el = card.select_one("a[target=_blank] p.text-sm")
                if not title_el:
                    continue

                title = title_el.get_text(strip=True)
                if title in seen_titles:
                    continue
                seen_titles.add(title)

                link_el = card.select_one("a[target=_blank]")
                url = link_el.get("href", "") if link_el else ""

                source_els = card.select("p.select-none")
                source = source_els[0].get_text(strip=True) if source_els else ""

                date_text = self._find_date_for_card(card, day_headers)
                if date_text != self.target_date:
                    continue

                tldr = self._extract_tldr(card)

                articles.append({
                    "title": title,
                    "date": date_text or "",
                    "summary": tldr,
                    "source": f"FutureTools ({source})",
                    "url": url,
                    "lang": "en",
                })

        return articles

    def _find_date_for_card(self, card, day_headers) -> str | None:
        from datetime import datetime

        prev_h2 = card.find_previous("h2")
        if prev_h2 and "font-display" in str(prev_h2.get("class", "")):
            raw = prev_h2.get_text(strip=True)
        else:
            parent_date = card.find_parent(attrs={"data-key": True})
            if parent_date:
                raw = parent_date.get("data-key", "")
                try:
                    return datetime.strptime(raw, "%Y-%m-%d").strftime("%Y-%m-%d")
                except ValueError:
                    return raw
            return None

        try:
            return datetime.strptime(raw, "%A, %B %d, %Y").strftime("%Y-%m-%d")
        except ValueError:
            pass

        return None

    def _extract_tldr(self, card) -> str:
        tldr_p = card.select_one(".grid p.text-sm.leading-relaxed")
        if tldr_p:
            text = tldr_p.get_text(strip=True)
            if text and "TLDR is processing" not in text:
                return text

        panels = card.select("p.text-sm.leading-relaxed")
        for p in panels:
            text = p.get_text(strip=True)
            if len(text) > 80 and "Show TLDR" not in text:
                return text

        return ""

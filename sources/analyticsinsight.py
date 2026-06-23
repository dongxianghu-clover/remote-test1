import re  #正则表达式库
import requests  #发送网络请求，爬网页、调用接口、爬数据
from bs4 import BeautifulSoup #解析网页 HTML/XML，提取网页里文字、标签、图片、链接
from config import ANALYTICSINSIGHT_URL, REQUEST_HEADERS, REQUEST_TIMEOUT


class AnalyticsInsightScraper:
    # (?i)---表示忽略大小写，Ai、ai、AI 全都能匹配到
    # \b---表示单词边界，只匹配完整独立单词
    AI_KEYWORDS = re.compile(  # 预编译正则规则，提升匹配速度，适合多次重复调用
        r"(?i)\b(AI|artificial intelligence|machine learning|deep learning|"
        r"LLM|GPT|ChatGPT|Claude|Gemini|Copilot|Codex|OpenAI|Anthropic|"
        r"Google|NVIDIA|GPU|chip|model|neural|transformer|agent|"
        r"robot|automation|generative|data science|big data|"
        r"programming|coding|developer)\b"
    )

    def __init__(self, target_date: str):
        self.target_date = target_date
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)

    def _fetch_soup(self, url: str) -> BeautifulSoup:
        resp = self.session.get(url, timeout=REQUEST_TIMEOUT)
        print("Get结果：" + str(resp))
        resp.encoding = "utf-8"
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")

    def get_articles(self) -> list[dict]:
        soup = self._fetch_soup(ANALYTICSINSIGHT_URL)
        print("bs4解析结果：", str(soup)[:500])
        articles = []
        seen_urls = set()

        cards = soup.select("[data-test-id=story-card]")
        for card in cards:
            # select_one---用 CSS 选择器，精准选中页面里 **** 第一个匹配的标签元素。
            # 适配两种不同标题结构<div data-test-id="headline"><a>标题</a></div> 和 <a aria-label="headline">标题</a>
            title_el = card.select_one("[data-test-id=headline] a, a[aria-label=headline]")
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            if href in seen_urls:
                continue
            seen_urls.add(href)

            time_el = card.select_one("time.arr__timeago")  # 选中 class 为 arr__timeago 的 time 标签
            if not time_el:
                continue

            date_time = time_el.get("datetime", "")
            if not date_time:
                continue

            article_date = date_time[:10]
            if article_date != self.target_date:
                continue

            author_el = card.select_one("[data-test-id=author-name]")
            author = author_el.get_text(strip=True) if author_el else ""

            articles.append({
                "title": title,
                "date": date_time,
                "summary": "",
                "author": author,
                "url": href,
                "source": "Analytics Insight",
                "lang": "en",
            })

        articles = [a for a in articles if self.AI_KEYWORDS.search(a["title"])]
        return articles

# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "D:\\open code\\projects\\AI_News")

from config import TARGET_DATE
from scraper import RadarAIScraper
from sources.qbitai import QbitAIScraper
from sources.futuretools import FutureToolsScraper
from sources.analyticsinsight import AnalyticsInsightScraper
from translator import translate_articles

date_str = "2026-06-22"
print(f"=== {date_str} AI 资讯日报 详细内容 ===\n")

# RadarAI
print("【📡 RadarAI 速报】")
radar = RadarAIScraper(target_date=date_str)
arts = radar.get_today_articles()
arts = translate_articles(arts)
for i, a in enumerate(arts, 1):
    title = a.get("title_cn") or a.get("title", "")
    url = a.get("url", "")
    summary = a.get("summary_cn") or a.get("summary", "")
    print(f"  {i}. {title}")
    print(f"     🔗 {url}")
    print(f"     📝 {summary}")
    print()

# 量子位
print("【📰 量子位】")
qbitai = QbitAIScraper(target_date=date_str)
arts2 = qbitai.get_articles()
arts2 = translate_articles(arts2)
for i, a in enumerate(arts2, 1):
    title = a.get("title_cn") or a.get("title", "")
    url = a.get("url", "")
    summary = a.get("summary_cn") or a.get("summary", "")
    print(f"  {i}. {title}")
    print(f"     🔗 {url}")
    print(f"     📝 {summary}")
    print()

# FutureTools
print("【🌐 FutureTools】")
ft = FutureToolsScraper(target_date=date_str)
arts3 = ft.get_articles()
if arts3:
    arts3 = translate_articles(arts3)
    for i, a in enumerate(arts3, 1):
        title = a.get("title_cn") or a.get("title", "")
        url = a.get("url", "")
        summary = a.get("summary_cn") or a.get("summary", "")
        print(f"  {i}. {title}")
        print(f"     🔗 {url}")
        print(f"     📝 {summary}")
        print()
else:
    print("  (当日无文章)")
    print()

# Analytics Insight
print("【🌐 Analytics Insight】")
ai = AnalyticsInsightScraper(target_date=date_str)
arts4 = ai.get_articles()
if arts4:
    arts4 = translate_articles(arts4)
    for i, a in enumerate(arts4, 1):
        title = a.get("title_cn") or a.get("title", "")
        url = a.get("url", "")
        summary = a.get("summary_cn") or a.get("summary", "")
        print(f"  {i}. {title}")
        print(f"     🔗 {url}")
        print(f"     📝 {summary}")
        print()
else:
    print("  (当日无文章)")
    print()

import argparse  # 运行 python 脚本.py 时，在黑窗口传参数，不用改代码
from config import WECOM_WEBHOOK_URL, TARGET_DATE, WECOM_MARKDOWN_MAX_BYTES
from scraper import RadarAIScraper
from sources.qbitai import QbitAIScraper
from sources.futuretools import FutureToolsScraper
from sources.analyticsinsight import AnalyticsInsightScraper
from translator import translate_articles, translate_text
from wechat_pusher import WechatPusher
from clawbot_pusher import ClawBotPusher


def _truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def _all_pushers(pushers: list, method: str, *args, **kwargs) -> None:
    """将同一个推送调用广播到所有 pusher"""
    for p in pushers:
        getattr(p, method)(*args, **kwargs)


def _push_articles(pushers: list, source_label: str, articles: list[dict]) -> None:
    if not articles:
        return

    lines = [f"## {source_label}", ""]
    for i, art in enumerate(articles, 1):
        title = art.get("title_cn") or art.get("title", "")
        title = _truncate(title, 120)
        url = art.get("url", "")
        summary = art.get("summary_cn") or art.get("summary", "")
        summary = _truncate(summary, 200)

        if url:
            lines.append(f"**{i}. [{title}]({url})**")
        else:
            lines.append(f"**{i}. {title}**")

        if summary:
            lines.append(f"> {summary}")
        lines.append("")

    msg = "\n".join(lines)
    msg_bytes = msg.encode("utf-8")
    if len(msg_bytes) > WECOM_MARKDOWN_MAX_BYTES:
        msg = msg_bytes[:WECOM_MARKDOWN_MAX_BYTES - 30].decode("utf-8", errors="ignore")
        idx = msg.rfind("\n")
        if idx > 0:
            msg = msg[:idx]
        msg += "\n> ...(内容过长已截断)"

    _all_pushers(pushers, "push_markdown", msg)


def main():
    parser = argparse.ArgumentParser(description="多源 AI 资讯爬虫 + 企业微信推送")
    parser.add_argument("--webhook", default=WECOM_WEBHOOK_URL, help="企业微信机器人 Webhook URL")
    parser.add_argument("--date", default=TARGET_DATE, help="目标日期，格式 YYYY-MM-DD（默认前一天）")
    parser.add_argument("--detail", action="store_true", help="RadarAI: 逐篇推送详情")
    # action参数---布尔开关参数，不带值，只写参数名就生效；store_true出现参数为True，默认为False
    parser.add_argument("--no-translate", action="store_true", help="跳过英文翻译")
    parser.add_argument("--clawbot", action="store_true", help="同时推送到 ClawBot 微信")
    parser.add_argument("--clawbot-only", action="store_true", help="只推送到 ClawBot 微信，不推企业微信")
    args = parser.parse_args()
    print(f"运行参数为：{args}")

    # ── 初始化推送器 ────────────────────────────────────────
    pushers = []
    if not args.clawbot_only:
        pushers.append(WechatPusher(webhook_url=args.webhook))
    if args.clawbot or args.clawbot_only:
        clawbot = ClawBotPusher()
        pushers.append(clawbot)
        print("[ClawBot] 已启用（wechat-access 优先，微信无连接时自动降级到企业微信）")

    if not pushers:
        print("[错误] 未配置任何推送通道！")
        return

    date_str = args.date
    print("查询日期：", date_str)

    header_msg = f"# {date_str} AI 资讯日报\n> 来源: RadarAI | 量子位 | FutureTools | Analytics Insight"
    _all_pushers(pushers, "push_markdown", header_msg)
    #
    total = 0
    #
    print(f"[1/4] RadarAI - 爬取中...")
    radar_scraper = RadarAIScraper(target_date=date_str)
    radar_articles = radar_scraper.get_today_articles()
    total += len(radar_articles)
    print(f"     找到 {len(radar_articles)} 篇")
    if args.detail:
        for art in radar_articles:
            raw_md = radar_scraper.get_article_detail(art["url"])
            sections = radar_scraper.parse_detail_sections(raw_md) if raw_md else None
            msg_lines = [
                f"## {art['title']}",
                f"> {art['date']}  |  [原文]({art['url']})",
                "",
            ]
            if sections:
                if sections.get("core_insight"):
                    msg_lines.append("**核心洞察**")
                    msg_lines.append(sections["core_insight"])
                    msg_lines.append("")
                for h in sections.get("highlights", [])[:5]:
                    msg_lines.append(f"- {_truncate(h, 180)}")
            _all_pushers(pushers, "push_markdown", "\n".join(msg_lines))
    else:
        radar_articles = translate_articles(radar_articles)
        _push_articles(pushers, "📡 RadarAI 速报", radar_articles)

    print(f"[2/4] 量子位 - 爬取中...")
    qbitai = QbitAIScraper(target_date=date_str)
    qbitai_articles = qbitai.get_articles()
    total += len(qbitai_articles)
    print(f"     找到 {len(qbitai_articles)} 篇")
    if qbitai_articles:
        qbitai_articles = translate_articles(qbitai_articles)
        _push_articles(pushers, "📰 量子位", qbitai_articles)

    print(f"[3/4] FutureTools - 爬取中...")
    futuretools = FutureToolsScraper(target_date=date_str)
    ft_articles = futuretools.get_articles()
    total += len(ft_articles)
    print(f"     找到 {len(ft_articles)} 篇")
    if ft_articles:
        if not args.no_translate:
            print("     翻译中...")
            ft_articles = translate_articles(ft_articles)
        _push_articles(pushers, "🌐 FutureTools", ft_articles)

    print(f"[4/4] Analytics Insight - 爬取中...")
    analytics = AnalyticsInsightScraper(target_date=date_str)
    ai_articles = analytics.get_articles()
    total += len(ai_articles)
    print(f"     找到 {len(ai_articles)} 篇")
    if ai_articles:
        if not args.no_translate:
            print("     翻译中...")
            ai_articles = translate_articles(ai_articles)
        _push_articles(pushers, "🌐 Analytics Insight", ai_articles)

    print(f"\n[*] 完成！共收集 {total} 篇昨日 AI 资讯")


if __name__ == "__main__":
    main()

"""小红书搜索工具 — 基于 CDP 浏览器自动化。

通过 Chrome DevTools Protocol 驱动真实 Chrome 浏览器访问小红书搜索页，
从页面 SSR 数据（__INITIAL_STATE__）中提取结构化搜索结果，
并逐条进入详情页获取正文内容和图片列表。

用法:
    python search_tool.py "杭州三日游攻略"
    python search_tool.py "北京美食推荐" -k 10
    python search_tool.py "iPhone测评" --sort-by 最新 --note-type 视频
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys

# 确保 scripts/ 目录在 sys.path 中，以便 chrome_launcher 和 xhs 包能正确导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from chrome_launcher import ensure_chrome, has_display
from xhs.cdp import Browser
from xhs.feed_detail import get_feed_detail
from xhs.search import search_feeds
from xhs.types import Feed, FilterOption

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("xhs-search")


def _output(data: dict, exit_code: int = 0) -> None:
    """输出 JSON 并退出。"""
    print(json.dumps(data, ensure_ascii=False, indent=2))
    sys.exit(exit_code)


def _enrich_feed(page, feed: Feed) -> dict:
    """获取详情页补齐正文和图片，失败时降级返回搜索列表数据。"""
    base = feed.to_dict()
    base["url"] = f"https://www.xiaohongshu.com/explore/{feed.id}"

    try:
        detail = get_feed_detail(page, feed.id, feed.xsec_token)
        base["content"] = detail.desc
        base["image_urls"] = [
            img.url_default for img in detail.image_list if img.url_default
        ]
    except Exception as e:
        logger.warning("获取详情失败 (id=%s): %s，跳过正文和图片", feed.id, e)
        base["content"] = ""
        base["image_urls"] = []

    return base


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="xhs-search",
        description="小红书搜索 — 基于浏览器自动化",
    )
    parser.add_argument("query", help="搜索关键词")
    parser.add_argument("-k", "--top-k", type=int, default=5, help="返回结果数量 (default: 5)")
    parser.add_argument("--sort-by", help="排序: 综合|最新|最多点赞|最多评论|最多收藏")
    parser.add_argument("--note-type", help="类型: 不限|视频|图文")
    parser.add_argument("--publish-time", help="时间: 不限|一天内|一周内|半年内")
    parser.add_argument("--port", type=int, default=9222, help="Chrome 调试端口 (default: 9222)")
    parser.add_argument("--headless", action="store_true", help="无头模式（无图形界面环境使用）")
    parser.add_argument(
        "--no-detail", action="store_true",
        help="跳过详情获取，仅返回搜索列表数据（更快但无正文和图片）",
    )

    args = parser.parse_args()

    # 自动检测是否需要无头模式
    headless = args.headless or not has_display()

    # 确保 Chrome 可用
    if not ensure_chrome(port=args.port, headless=headless):
        _output(
            {"success": False, "error": "无法启动 Chrome，请检查 Chrome 是否已安装"},
            exit_code=2,
        )

    browser = Browser(port=args.port)
    browser.connect()
    page = browser.get_or_create_page()

    try:
        filter_opt = FilterOption(
            sort_by=args.sort_by or "",
            note_type=args.note_type or "",
            publish_time=args.publish_time or "",
        )

        feeds = search_feeds(page, args.query, filter_opt)
        top_feeds = feeds[: args.top_k]

        if args.no_detail:
            # 快速模式：仅搜索列表数据
            results = []
            for f in top_feeds:
                d = f.to_dict()
                d["url"] = f"https://www.xiaohongshu.com/explore/{f.id}"
                results.append(d)
        else:
            # 完整模式：逐条获取详情补齐正文和图片
            results = []
            for i, f in enumerate(top_feeds):
                logger.info("获取详情 [%d/%d]: %s", i + 1, len(top_feeds), f.note_card.display_title)
                results.append(_enrich_feed(page, f))

        _output({"results": results, "count": len(results), "source": "browser"})
    except Exception as e:
        logger.error("搜索失败: %s", e, exc_info=True)
        _output({"success": False, "error": str(e)}, exit_code=2)
    finally:
        browser.close_page(page)
        browser.close()


if __name__ == "__main__":
    main()

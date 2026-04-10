#!/usr/bin/env python3
"""车站搜索 - 支持中文/拼音/简拼/三字码"""

import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import get_station_service, output_json, output_error


def main():
    parser = argparse.ArgumentParser(description="搜索12306车站信息")
    parser.add_argument("query", help="搜索关键词（中文/拼音/简拼/三字码）")
    parser.add_argument("--limit", type=int, default=10, help="最大返回数量（默认10）")
    args = parser.parse_args()

    query = args.query.strip()
    limit = min(max(args.limit, 1), 50)

    if not query:
        output_error("请输入搜索关键词")

    service = get_station_service()
    results = service.search_stations(query, limit)

    if results:
        stations_data = []
        for s in results:
            station_dict = {
                "name": s.name,
                "code": s.code,
                "pinyin": s.pinyin,
                "py_short": s.py_short if s.py_short else "",
            }
            if hasattr(s, 'num') and s.num:
                station_dict["num"] = s.num
            stations_data.append(station_dict)
        output_json({
            "success": True,
            "query": query,
            "count": len(stations_data),
            "stations": stations_data,
        })
    else:
        output_json({
            "success": False,
            "query": query,
            "count": 0,
            "stations": [],
            "message": "未找到匹配的车站",
            "suggestions": [
                "尝试完整城市名称 (如: 北京)",
                "尝试拼音 (如: beijing)",
                "尝试简拼 (如: bj)",
                "检查拼写是否正确",
            ],
        })


if __name__ == "__main__":
    main()

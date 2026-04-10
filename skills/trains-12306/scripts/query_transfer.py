#!/usr/bin/env python3
"""换乘查询 - 查询一次中转换乘方案"""

import sys
import os
import argparse
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    get_station_service, ensure_telecode, validate_date_not_past,
    create_client, get_init_cookie,
    HTTP_URLS, HTTP_HEADERS, MAX_RETRIES,
    output_json, output_error,
)


def main():
    parser = argparse.ArgumentParser(description="查询12306换乘方案")
    parser.add_argument("from_station", help="出发站名称")
    parser.add_argument("to_station", help="到达站名称")
    parser.add_argument("train_date", help="出发日期（YYYY-MM-DD）")
    parser.add_argument("--middle-station", dest="middle_station", default="", help="指定中转站（可选）")
    args = parser.parse_args()

    from_station = args.from_station.strip()
    to_station = args.to_station.strip()
    train_date = args.train_date.strip()
    middle_station = args.middle_station.strip()

    # 校验
    if not from_station or not to_station or not train_date:
        output_error("请输入出发站、到达站和出发日期")
    is_valid, error_msg = validate_date_not_past(train_date)
    if not is_valid:
        output_error(error_msg)

    from_code = ensure_telecode(from_station)
    to_code = ensure_telecode(to_station)
    if not from_code:
        output_error(f"出发站无效或无法识别：{from_station}")
    if not to_code:
        output_error(f"到达站无效或无法识别：{to_station}")

    middle_station_code = ""
    if middle_station:
        middle_station_code = ensure_telecode(middle_station)
        if not middle_station_code:
            middle_station_code = middle_station

    # 查询换乘
    all_transfer_list = []
    last_exception = None

    for attempt in range(MAX_RETRIES):
        try:
            with create_client() as client:
                get_init_cookie(client)
                page_size = 10
                result_index = 0
                page_num = 1

                while True:
                    params = {
                        "train_date": train_date,
                        "from_station_telecode": from_code,
                        "to_station_telecode": to_code,
                        "middle_station": middle_station_code,
                        "result_index": str(result_index),
                        "can_query": "Y",
                        "isShowWZ": "N",
                        "purpose_codes": "00",
                        "channel": "E",
                    }
                    resp = client.get(HTTP_URLS["query_transfer"], headers=HTTP_HEADERS, params=params)

                    if resp.status_code == 302 or "error.html" in str(resp.headers.get("location", "")):
                        if page_num == 1:
                            output_error("12306反爬虫拦截（302跳转），请稍后重试")
                        break

                    try:
                        data = resp.json().get("data", {})
                        transfer_list = data.get("middleList", [])
                    except Exception:
                        if page_num == 1:
                            output_error("12306反爬拦截或数据异常，请稍后重试")
                        break

                    if not transfer_list:
                        break

                    all_transfer_list.extend(transfer_list)
                    if len(transfer_list) < page_size:
                        break

                    result_index += page_size
                    page_num += 1
                break
        except Exception as e:
            last_exception = e
            all_transfer_list = []
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)
    else:
        output_error(f"网络请求失败 (已重试{MAX_RETRIES}次): {str(last_exception)}")

    if not all_transfer_list:
        output_json({
            "success": False,
            "from_station": from_station,
            "to_station": to_station,
            "train_date": train_date,
            "count": 0,
            "transfers": [],
            "message": "未查到中转方案",
        })
        return

    # 解析换乘方案
    transfers_list = []
    for item in all_transfer_list:
        full_list = item.get("fullList") or item.get("trainList") or []
        if len(full_list) < 2:
            continue

        segments = []
        for seg in full_list:
            seats = {}
            seat_fields = [
                ("swz_num", "商务座"), ("tz_num", "特等座"),
                ("zy_num", "一等座"), ("ze_num", "二等座"),
                ("gr_num", "高级软卧"), ("rw_num", "软卧"),
                ("rz_num", "一等卧"), ("yw_num", "硬卧"),
                ("yz_num", "硬座"), ("wz_num", "无座"),
            ]
            for key, name in seat_fields:
                val = seg.get(key, "")
                if val and val != "--":
                    seats[name] = val

            segments.append({
                "train_code": seg.get("station_train_code", ""),
                "from_station": seg.get("from_station_name", ""),
                "to_station": seg.get("to_station_name", ""),
                "start_time": seg.get("start_time", ""),
                "arrive_time": seg.get("arrive_time", ""),
                "duration": seg.get("lishi", ""),
                "seats": seats,
            })

        transfers_list.append({
            "middle_station": item.get("middle_station_name") or (full_list[0].get("to_station_name", "") if full_list else ""),
            "wait_time": item.get("wait_time", ""),
            "total_duration": item.get("all_lishi", ""),
            "segments": segments,
        })

    output_json({
        "success": True,
        "from_station": from_station,
        "to_station": to_station,
        "train_date": train_date,
        "count": len(transfers_list),
        "transfers": transfers_list,
    })


if __name__ == "__main__":
    main()

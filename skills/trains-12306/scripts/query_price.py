#!/usr/bin/env python3
"""票价查询 - 查询指定车次的各座位类型票价"""

import sys
import os
import argparse
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    ensure_telecode, validate_date_not_past,
    create_client, get_init_cookie,
    HTTP_URLS, HTTP_HEADERS, MAX_RETRIES,
    output_json, output_error,
)

PRICE_MAP = {
    "wz_price": "无座",
    "yz_price": "硬座",
    "yw_price": "硬卧",
    "rw_price": "软卧",
    "gr_price": "高级软卧",
    "ze_price": "二等座",
    "zy_price": "一等座",
    "swz_price": "商务座",
    "tdz_price": "特等座",
    "dw_price": "动卧",
}


def format_price(price_val):
    """12306 价格格式：最后一位是角，如 '00230' -> '23.0' 元"""
    if not price_val or price_val == "--":
        return None
    try:
        if price_val.isdigit():
            price_int = int(price_val)
            price_str = str(price_int)
            if len(price_str) == 1:
                return "0." + price_str
            return price_str[:-1] + "." + price_str[-1]
        return price_val
    except Exception:
        return price_val


def main():
    parser = argparse.ArgumentParser(description="查询12306票价信息")
    parser.add_argument("from_station", help="出发站名称")
    parser.add_argument("to_station", help="到达站名称")
    parser.add_argument("train_date", help="出发日期（YYYY-MM-DD）")
    parser.add_argument("--train-code", dest="train_code", default="", help="指定车次号过滤（如 G1）")
    args = parser.parse_args()

    from_station = args.from_station.strip()
    to_station = args.to_station.strip()
    train_date = args.train_date.strip()
    train_code = args.train_code.strip().upper()

    # 校验
    if not from_station or not to_station or not train_date:
        output_error("请输入出发站、到达站和出发日期")
    is_valid, error_msg = validate_date_not_past(train_date)
    if not is_valid:
        output_error(error_msg)

    from_code = ensure_telecode(from_station)
    to_code = ensure_telecode(to_station)
    if not from_code:
        output_error(f"出发站无效: {from_station}")
    if not to_code:
        output_error(f"到达站无效: {to_station}")

    # 查询票价
    last_exception = None
    json_data = None

    for attempt in range(MAX_RETRIES):
        try:
            with create_client() as client:
                get_init_cookie(client)
                params = {
                    "leftTicketDTO.train_date": train_date,
                    "leftTicketDTO.from_station": from_code,
                    "leftTicketDTO.to_station": to_code,
                    "purpose_codes": "ADULT",
                }
                resp = client.get(HTTP_URLS["query_price"], headers=HTTP_HEADERS, params=params)
                if resp.status_code != 200:
                    output_error(f"12306接口返回异常: {resp.status_code}")
                json_data = resp.json()
                break
        except Exception as e:
            last_exception = e
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)
    else:
        output_error(f"网络请求失败 (已重试{MAX_RETRIES}次): {str(last_exception)}")

    # 解析
    if not json_data or "data" not in json_data:
        output_error("12306返回数据异常")

    result_data = []
    for item in json_data.get("data", []):
        dto = item.get("queryLeftNewDTO", {})
        current_code = dto.get("station_train_code", "")
        if train_code and current_code != train_code:
            continue

        prices = {}
        for key, name in PRICE_MAP.items():
            formatted = format_price(dto.get(key))
            if formatted:
                prices[name] = formatted

        result_data.append({
            "train_no": dto.get("train_no"),
            "train_code": current_code,
            "from_station": dto.get("from_station_name"),
            "to_station": dto.get("to_station_name"),
            "start_time": dto.get("start_time"),
            "arrive_time": dto.get("arrive_time"),
            "duration": dto.get("lishi"),
            "train_class_name": dto.get("train_class_name"),
            "prices": prices,
        })

    output_json({
        "success": True,
        "from_station": from_station,
        "to_station": to_station,
        "train_date": train_date,
        "count": len(result_data),
        "data": result_data,
    })


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""列车经停站查询 - 查询指定列车的所有经停站及时刻表"""

import sys
import os
import re
import argparse
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    get_station_service, ensure_telecode, validate_date_not_past,
    create_client, get_init_cookie,
    HTTP_URLS, HTTP_HEADERS, MAX_RETRIES,
    output_json, output_error,
)


def get_train_no_by_code(client, train_code, from_code, to_code, train_date):
    """通过车次号（如 G1）查询列车内部编号"""
    params = {
        "leftTicketDTO.train_date": train_date,
        "leftTicketDTO.from_station": from_code,
        "leftTicketDTO.to_station": to_code,
        "purpose_codes": "ADULT",
    }
    resp = client.get(HTTP_URLS["query_left_ticket"], headers=HTTP_HEADERS, params=params)
    try:
        data = resp.json().get("data", {})
        tickets_data = data.get("result", [])
    except Exception:
        return None

    for ticket_str in tickets_data:
        parts = ticket_str.split('|')
        try:
            idx = parts.index('预订')
            found_no = parts[idx + 1].strip()
            found_code = parts[idx + 2].strip().upper()
            if found_code == train_code:
                return found_no
        except (ValueError, IndexError):
            continue
    return None


def main():
    parser = argparse.ArgumentParser(description="查询12306列车经停站")
    parser.add_argument("train_no", help="车次号（如 G1）或列车编号")
    parser.add_argument("from_station", help="出发站名称")
    parser.add_argument("to_station", help="到达站名称")
    parser.add_argument("train_date", help="出发日期（YYYY-MM-DD）")
    args = parser.parse_args()

    train_no = args.train_no.strip()
    from_station = args.from_station.strip()
    to_station = args.to_station.strip()
    train_date = args.train_date.strip()

    # 校验
    if not train_no:
        output_error("车次号不能为空")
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

    # 检测是车次号（如 G1234）还是列车编号（如 57000C95690L）
    is_train_code = bool(re.match(r'^[A-Z]+\d+$', train_no))

    last_exception = None
    json_data = None

    for attempt in range(MAX_RETRIES):
        try:
            with create_client() as client:
                get_init_cookie(client)

                # 如果是车次号，先转换为列车编号
                actual_train_no = train_no
                if is_train_code:
                    resolved = get_train_no_by_code(client, train_no.upper(), from_code, to_code, train_date)
                    if not resolved:
                        output_error(f"无法获取车次 {train_no} 的列车编号")
                    actual_train_no = resolved

                # 查询经停站
                params = {
                    "train_no": actual_train_no,
                    "from_station_telecode": from_code,
                    "to_station_telecode": to_code,
                    "depart_date": train_date,
                }
                resp = client.get(HTTP_URLS["query_route_stations"], headers=HTTP_HEADERS, params=params)

                if resp.status_code != 200:
                    output_error(f"12306接口返回异常: {resp.status_code}")
                if "error.html" in str(resp.url) or "ntce" in str(resp.url):
                    output_error("12306反爬虫拦截，请稍后重试")

                json_data = resp.json()
                break
        except SystemExit:
            raise
        except Exception as e:
            last_exception = e
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)
    else:
        output_error(f"网络请求失败 (已重试{MAX_RETRIES}次): {str(last_exception)}")

    if not json_data:
        output_error("12306接口返回空数据")

    # 解析经停站
    data = json_data.get("data", {})
    stations = data.get("data", [])
    if not stations and "middleList" in data:
        stations = []
        for m in data["middleList"]:
            if "fullList" in m:
                stations.extend(m["fullList"])
    if not stations and "fullList" in data:
        stations = data["fullList"]
    if not stations and "route" in data:
        stations = data["route"]

    if not stations:
        output_error(f"未找到车次 {train_no} 的经停站信息")

    stations_list = []
    for station in stations:
        stations_list.append({
            "station_no": station.get("station_no", station.get("from_station_no", "")),
            "station_name": station.get("station_name", station.get("from_station_name", "")),
            "arrive_time": station.get("arrive_time", "----"),
            "start_time": station.get("start_time", "----"),
            "stopover_time": station.get("stopover_time", "----"),
        })

    output_json({
        "success": True,
        "train_no": train_no,
        "train_date": train_date,
        "count": len(stations_list),
        "stations": stations_list,
    })


if __name__ == "__main__":
    main()

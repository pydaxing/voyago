#!/usr/bin/env python3
"""余票查询 - 查询指定日期、出发地、目的地的车次及余票信息"""

import sys
import os
import argparse
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    get_station_service, ensure_telecode, parse_ticket_string,
    validate_date, validate_date_not_past,
    create_client, get_init_cookie,
    HTTP_URLS, HTTP_HEADERS, MAX_RETRIES,
    output_json, output_error,
)


def main():
    parser = argparse.ArgumentParser(description="查询12306余票信息")
    parser.add_argument("from_station", help="出发站名称")
    parser.add_argument("to_station", help="到达站名称")
    parser.add_argument("train_date", help="出发日期（YYYY-MM-DD）")
    args = parser.parse_args()

    from_station = args.from_station.strip()
    to_station = args.to_station.strip()
    train_date = args.train_date.strip()

    # 参数校验
    errors = []
    if not from_station:
        errors.append("出发站不能为空")
    if not to_station:
        errors.append("到达站不能为空")
    if not train_date:
        errors.append("出发日期不能为空")
    elif not validate_date(train_date):
        errors.append("日期格式错误，请使用 YYYY-MM-DD 格式")
    else:
        is_valid, error_msg = validate_date_not_past(train_date)
        if not is_valid:
            errors.append(error_msg)
    if errors:
        output_error("参数校验失败", errors=errors)

    # 站名转三字码
    from_code = ensure_telecode(from_station)
    to_code = ensure_telecode(to_station)
    if not from_code or not to_code:
        suggestions = []
        service = get_station_service()
        if not from_code:
            matches = service.search_stations(from_station, 3)
            if matches:
                suggestions.append({
                    "station_type": "from", "input": from_station,
                    "matches": [{"name": s.name, "code": s.code} for s in matches]
                })
        if not to_code:
            matches = service.search_stations(to_station, 3)
            if matches:
                suggestions.append({
                    "station_type": "to", "input": to_station,
                    "matches": [{"name": s.name, "code": s.code} for s in matches]
                })
        output_error("车站名称无效", suggestions=suggestions,
                     hint="可尝试拼音、简拼、三字码或用 search_stations.py 辅助查询")

    # 查询余票
    service = get_station_service()
    last_exception = None
    tickets_data = []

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
                resp = client.get(HTTP_URLS["query_left_ticket"], headers=HTTP_HEADERS, params=params)
                if resp.status_code != 200:
                    output_error("12306接口返回异常", status_code=resp.status_code, detail=resp.text[:200])
                data = resp.json().get("data", {})
                tickets_data = data.get("result", [])
                break
        except Exception as e:
            last_exception = e
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)
    else:
        output_error(f"网络请求失败 (已重试{MAX_RETRIES}次): {str(last_exception)}")

    # 解析结果
    tickets = []
    for ticket_str in tickets_data:
        ticket = parse_ticket_string(ticket_str, {
            "from_station": from_station,
            "to_station": to_station,
            "train_date": train_date,
        })
        if ticket:
            tickets.append((ticket, ticket_str))

    if not tickets:
        output_json({
            "success": False,
            "from_station": from_station,
            "to_station": to_station,
            "train_date": train_date,
            "count": 0,
            "trains": [],
            "message": "未找到该线路的余票",
        })
        return

    trains_list = []
    for ticket, ticket_str in tickets:
        parts = ticket_str.split('|')
        from_code_actual = parts[6] if len(parts) > 6 else None
        to_code_actual = parts[7] if len(parts) > 7 else None
        from_obj = service.get_station_by_code(from_code_actual) if from_code_actual else None
        to_obj = service.get_station_by_code(to_code_actual) if to_code_actual else None
        from_name = from_obj.name if from_obj else (from_code_actual or "未知")
        to_name = to_obj.name if to_obj else (to_code_actual or "未知")

        seats = {}
        if ticket['business_seat_num']: seats["business"] = ticket['business_seat_num']
        if ticket['first_class_num']: seats["first_class"] = ticket['first_class_num']
        if ticket['second_class_num']: seats["second_class"] = ticket['second_class_num']
        if ticket['advanced_soft_sleeper_num']: seats["advanced_soft_sleeper"] = ticket['advanced_soft_sleeper_num']
        if ticket['soft_sleeper_num']: seats["soft_sleeper"] = ticket['soft_sleeper_num']
        if ticket['hard_sleeper_num']: seats["hard_sleeper"] = ticket['hard_sleeper_num']
        if ticket['soft_seat_num']: seats["soft_seat"] = ticket['soft_seat_num']
        if ticket['hard_seat_num']: seats["hard_seat"] = ticket['hard_seat_num']
        if ticket['no_seat_num']: seats["no_seat"] = ticket['no_seat_num']
        if ticket['dongwo_num']: seats["dongwo"] = ticket['dongwo_num']

        trains_list.append({
            "train_no": ticket['train_no'],
            "from_station": from_name,
            "from_station_code": from_code_actual,
            "to_station": to_name,
            "to_station_code": to_code_actual,
            "start_time": ticket['start_time'],
            "arrive_time": ticket['arrive_time'],
            "duration": ticket['duration'],
            "seats": seats,
        })

    output_json({
        "success": True,
        "from_station": from_station,
        "to_station": to_station,
        "train_date": train_date,
        "count": len(trains_list),
        "trains": trains_list,
    })


if __name__ == "__main__":
    main()

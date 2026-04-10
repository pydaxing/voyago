"""
trains-12306 公共模块
提供车站数据加载/搜索、HTTP 常量、日期校验、工具函数
"""

import os
import re
import sys
import json
import logging
from datetime import datetime, date, timedelta

# 抑制 SSL 警告
import warnings
warnings.filterwarnings("ignore", message="Unverified HTTPS request")

try:
    import httpx
except ImportError:
    print(json.dumps({
        "success": False,
        "error": "缺少 httpx 依赖，请运行: pip install httpx"
    }, ensure_ascii=False))
    sys.exit(1)

# ========== 常量 ==========

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36"
)

HTTP_URLS = {
    "init": "https://kyfw.12306.cn/otn/leftTicket/init",
    "query_left_ticket": "https://kyfw.12306.cn/otn/leftTicket/queryG",
    "query_transfer": "https://kyfw.12306.cn/lcquery/queryG",
    "query_price": "https://kyfw.12306.cn/otn/leftTicketPrice/queryAllPublicPrice",
    "query_route_stations": "https://kyfw.12306.cn/otn/czxx/queryByTrainNo",
}

HTTP_HEADERS = {
    "User-Agent": USER_AGENT,
    "Referer": "https://kyfw.12306.cn/otn/leftTicket/init",
    "Host": "kyfw.12306.cn",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Connection": "keep-alive",
    "X-Requested-With": "XMLHttpRequest",
    "Origin": "https://kyfw.12306.cn",
}

MAX_RETRIES = 3
TIMEOUT = 8

# ========== 日期校验 ==========

def validate_date(date_str):
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return False
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_date_not_past(date_str):
    if not validate_date(date_str):
        return False, "日期格式错误，请使用 YYYY-MM-DD 格式"
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        query_date = dt.date()
        today = date.today()
        max_date = today + timedelta(days=14)
        if query_date < today:
            return False, f"出发日期不能早于今天（{today.strftime('%Y-%m-%d')}），12306无法查询历史日期的车次信息"
        if query_date > max_date:
            return False, f"出发日期不能晚于{max_date.strftime('%Y-%m-%d')}，12306仅支持提前14天购票"
        return True, ""
    except Exception as e:
        return False, f"日期校验失败: {str(e)}"

# ========== 车站数据服务 ==========

class Station:
    def __init__(self, name, code, pinyin, py_short, num, city=None):
        self.name = name
        self.code = code
        self.pinyin = pinyin
        self.py_short = py_short
        self.num = num
        self.city = city


class StationService:
    def __init__(self):
        self.stations = []

    def load_stations(self, path=None):
        if path is None:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'station_name.js')
        path = os.path.normpath(path)
        if not os.path.exists(path):
            logging.warning(f"车站数据文件不存在: {path}")
            return
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        m = re.search(r"var station_names ?= ?'(.*?)';", content)
        if not m:
            m = re.search(r"'(@[^']+)';", content)
        if not m:
            logging.error("未能解析到站点JS内容")
            return
        data = m.group(1)
        stations_raw = [s for s in data.split('@') if s]
        result = []
        for st in stations_raw:
            parts = st.split('|')
            if len(parts) < 8:
                continue
            name = parts[1].strip()
            code = parts[2].strip()
            pinyin = parts[3].strip()
            py_short = parts[4].strip()
            num = parts[5].strip()
            city = parts[7].strip()

            def is_code(val):
                return val.isalpha() and val.isupper() and len(val) == 3
            def is_pinyin(val):
                return val.isalpha() and val.islower() and len(val) >= 2
            def is_py_short(val):
                return val.isalpha() and val.islower() and 1 <= len(val) <= 8

            if not is_code(code):
                for idx in range(1, min(5, len(parts))):
                    if is_code(parts[idx]):
                        code = parts[idx]
                        break
            if not is_pinyin(pinyin):
                for idx in range(1, min(6, len(parts))):
                    if is_pinyin(parts[idx]):
                        pinyin = parts[idx]
                        break
            if not is_py_short(py_short):
                for idx in range(1, min(7, len(parts))):
                    if is_py_short(parts[idx]):
                        py_short = parts[idx]
                        break
            result.append(Station(name, code, pinyin, py_short, num, city))
        self.stations = result

    def get_station_code(self, query):
        if not query:
            return None
        q = query.strip()
        if q.endswith("站") and len(q) > 2:
            q = q[:-1]
        for s in self.stations:
            if q == s.name:
                return s.code
        for s in self.stations:
            if q == s.code:
                return s.code
        return None

    def get_station_by_code(self, code):
        for s in self.stations:
            if s.code == code:
                return s
        return None

    def search_stations(self, query, limit=10):
        query = query.strip().lower()
        if query.endswith("站") and len(query) > 2:
            query = query[:-1]
        results = []
        matched_ids = set()
        for s in self.stations:
            if (query == s.name.strip().lower() or
                query == s.code.lower() or
                query == s.pinyin.lower() or
                query == s.py_short.lower()):
                results.append(s)
                matched_ids.add(id(s))
                if len(results) >= limit:
                    return results
        for s in self.stations:
            if id(s) in matched_ids:
                continue
            if (query in s.name.strip().lower() or
                query in s.pinyin.lower() or
                query in s.py_short.lower() or
                query in s.code.lower() or
                (s.city and query in s.city.lower())):
                results.append(s)
                if len(results) >= limit:
                    break
        return results

# 单例
_station_service = None

def get_station_service():
    global _station_service
    if _station_service is None:
        _station_service = StationService()
        _station_service.load_stations()
    return _station_service

# ========== 工具函数 ==========

def ensure_telecode(val):
    val = val.strip()
    if val.isalpha() and val.isupper() and len(val) == 3:
        return val
    return get_station_service().get_station_code(val)


def parse_ticket_string(ticket_str, query):
    parts = ticket_str.split('|')
    if len(parts) < 35:
        return None
    return {
        "train_no": parts[3],
        "start_time": parts[8],
        "arrive_time": parts[9],
        "duration": parts[10],
        "business_seat_num": parts[32] or "",
        "first_class_num": parts[31] or "",
        "second_class_num": parts[30] or "",
        "advanced_soft_sleeper_num": parts[21] or "",
        "soft_sleeper_num": parts[23] or "",
        "dongwo_num": parts[33] or "",
        "hard_sleeper_num": parts[28] or "",
        "soft_seat_num": parts[24] or "",
        "hard_seat_num": parts[29] or "",
        "no_seat_num": parts[26] or "",
        "from_station": query["from_station"],
        "to_station": query["to_station"],
        "train_date": query["train_date"],
    }


def create_client():
    return httpx.Client(follow_redirects=False, timeout=TIMEOUT, verify=False)


def get_init_cookie(client):
    client.get(HTTP_URLS["init"], headers=HTTP_HEADERS)


def output_json(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def output_error(msg, **extra):
    data = {"success": False, "error": msg}
    data.update(extra)
    output_json(data)
    sys.exit(1)

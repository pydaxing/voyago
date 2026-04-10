---
name: trains-12306
version: 1.0.0
description: >
  12306 火车票直连查询。支持：余票查询、票价查询、换乘方案、列车经停站、车站搜索。
  直接运行 Python 脚本查询 12306 官方数据。
  例如："查北京到上海明天的高铁"、"G1票价多少"、"杭州到西安换乘方案"、"查一下北京南站"、"G1经停哪些站"等。
author: chengsong06@meituan.com
tags:
  - 12306
  - train
  - tickets
  - travel
---

# 火车票查询 Skill (trains-12306)

直连 12306 官方 API 的火车票查询工具，无需启动任何服务。

## 安装

需要 Python 3.10+ 和 httpx：
```bash
pip install httpx
```

## 使用指南（重要）

**当用户查询火车票时，请遵循以下最佳实践：**

### 信息完整性原则

查询车票时，尽可能提供**完整的**车次信息，包括：

1. **基础信息** - 车次号、出发站/到达站、出发/到达时间、行程时长
2. **余票信息** - 各座位类型余票数
3. **票价信息** - 各座位类型的价格
4. **经停站信息**（可选，视用户需求）

### 推荐查询流程

**典型用户请求**："帮我查一下明天北京到上海的高铁"

**推荐响应步骤**：

1. **余票查询**（`query_tickets.py`）- 返回至少 10 个候选车次
2. **票价查询**（`query_price.py`，**必须单独查**）- 余票查询**不包含票价**，需要单独查询
3. **补充信息**（根据用户追问）- 经停站查询、换乘方案

### 信息展示格式

**推荐使用表格化格式**，示例：

```
【候选 1】
  车次号：G10
  出发站：上海虹桥  →  到达站：北京南
  出发时间：09:00     到达时间：13:26     行程时长：04:26

  座位类型            余票              票价
  ------------------------------------------------------------
  商务座             1               2318 元
  一等座             14              1060 元
  二等座             有               662 元
```

### 注意事项

- **禁止命令后处理**：所有脚本命令必须直接执行并返回原始输出，**严禁在命令后追加管道或后处理逻辑**（如 `| python3 -c "..."`、`| jq`、`| grep` 等）。正确做法是直接执行命令，获取完整原始 JSON 后由 AI 自行解读
- **多展示几个选项**：至少 10 个候选车次，让用户有更多选择
- **信息完整性**：不要遗漏余票、票价、站点、时间任何一项
- **时间筛选**：默认筛选上午 9 点到下午 5 点的班次（除非用户特别要求）
- **有票优先**：只展示有票的车次，避免"无票"干扰
- **格式清晰**：使用表格或分段格式，便于阅读

---

## 功能列表

### 1. 车站搜索

查找车站代码和信息，支持中文/拼音/简拼/三字码。

**用法**：
```bash
python ./scripts/search_stations.py <查询关键词> [--limit N]
```

**示例**：
```bash
# 搜索北京的车站
python ./scripts/search_stations.py 北京

# 搜索上海的车站，限制返回 5 个
python ./scripts/search_stations.py 上海 --limit 5

# 使用三字码精确查询
python ./scripts/search_stations.py BJP
```

**返回字段**：
| 字段 | 类型 | 说明 |
|------|------|------|
| name | string | 车站名称 |
| code | string | 三字码 |
| pinyin | string | 全拼 |
| py_short | string | 简拼 |

---

### 2. 余票查询

查询指定日期、出发地、目的地的所有车次及余票情况。

**重要**：此接口**只返回余票数量，不包含票价**。如需票价，请使用功能 3 `query_price.py`。

**用法**：
```bash
python ./scripts/query_tickets.py <出发站> <到达站> <日期>
```

**示例**：
```bash
# 查询北京到上海的所有车次
python ./scripts/query_tickets.py 北京 上海 2026-04-15
```

**返回字段**：
| 字段 | 类型 | 说明 |
|------|------|------|
| train_no | string | 车次号 |
| from_station | string | 出发站 |
| to_station | string | 到达站 |
| start_time | string | 出发时间 |
| arrive_time | string | 到达时间 |
| duration | string | 历时 |
| seats | object | 各席别余票数（"无"/"有"/数字） |

seats 包含：business(商务座)、first_class(一等座)、second_class(二等座)、soft_sleeper(软卧)、hard_sleeper(硬卧)、hard_seat(硬座)、no_seat(无座)

**完整查询建议**：
```bash
# 1. 先查余票，获取车次列表
python ./scripts/query_tickets.py 北京 上海 2026-04-15

# 2. 对感兴趣的车次查询票价
python ./scripts/query_price.py 北京 上海 2026-04-15 --train-code G1
```

---

### 3. 票价查询

查询指定车次的票价信息。

**用法**：
```bash
python ./scripts/query_price.py <出发站> <到达站> <日期> [--train-code 车次号]
```

**示例**：
```bash
# 查询所有车次票价
python ./scripts/query_price.py 北京 上海 2026-04-15

# 查询 G1 次列车票价
python ./scripts/query_price.py 北京 上海 2026-04-15 --train-code G1
```

**返回字段**：
| 字段 | 类型 | 说明 |
|------|------|------|
| train_code | string | 车次号 |
| from_station | string | 出发站 |
| to_station | string | 到达站 |
| start_time | string | 出发时间 |
| arrive_time | string | 到达时间 |
| duration | string | 历时 |
| prices | object | 各席别价格（元） |

prices 包含：商务座、一等座、二等座、软卧、硬卧、硬座 等

---

### 4. 换乘查询

查询一次中转换乘方案，自动拼接最优中转路线。

**用法**：
```bash
python ./scripts/query_transfer.py <出发站> <到达站> <日期> [--middle-station 中转站]
```

**示例**：
```bash
# 查询杭州到西安的换乘方案
python ./scripts/query_transfer.py 杭州 西安 2026-04-15

# 指定南京作为中转站
python ./scripts/query_transfer.py 杭州 西安 2026-04-15 --middle-station 南京
```

**返回字段**：
| 字段 | 类型 | 说明 |
|------|------|------|
| middle_station | string | 中转站 |
| total_duration | string | 总历时 |
| wait_time | string | 等候时间 |
| segments | array | 车次段列表（两段） |

每段 segment 包含：train_code、from_station、to_station、start_time、arrive_time、duration、seats

---

### 5. 列车经停站查询

查询指定列车的所有经停站及时刻表。

**用法**：
```bash
python ./scripts/get_route.py <车次号> <出发站> <到达站> <日期>
```

**示例**：
```bash
# 查询 G1 次列车经停站
python ./scripts/get_route.py G1 北京 上海 2026-04-15
```

**返回字段**：
| 字段 | 类型 | 说明 |
|------|------|------|
| station_no | string | 站序 |
| station_name | string | 车站名称 |
| arrive_time | string | 到达时间 |
| start_time | string | 出发时间 |
| stopover_time | string | 停留时间 |

---

## 使用技巧

### 日期格式
- 使用 `YYYY-MM-DD` 格式，如 `2026-04-15`
- 可查询今天到14天后的日期（12306预售期限制）

### 车站名称
- 支持中文全称：`北京`、`上海`、`杭州`
- 支持简称：`北京南`、`上海虹桥`
- 建议先用 `search_stations.py` 确认车站名称

### 车次类型
- `G`: 高速动车组（高铁）
- `D`: 动车组
- `Z`: 直达特快
- `T`: 特快
- `K`: 快速

---

## 实战示例

### 示例 1：完整查询流程

**用户**："帮我查一下明天北京到上海的高铁"

**AI 响应步骤**：

1. **查询余票**
```bash
python ./scripts/query_tickets.py 北京 上海 2026-04-10
```

2. **查询票价**（对感兴趣的车次）
```bash
python ./scripts/query_price.py 北京 上海 2026-04-10 --train-code G1
```

3. **用户追问**："G1 经过哪些站？"
```bash
python ./scripts/get_route.py G1 北京 上海 2026-04-10
```

### 示例 2：换乘方案

**用户**："杭州到西安，直达票没了，有换乘方案吗？"

```bash
python ./scripts/query_transfer.py 杭州 西安 2026-04-10
```

### 示例 3：只查票价

**用户**："G1 多少钱？"

```bash
python ./scripts/query_price.py 北京 上海 2026-04-10 --train-code G1
```

---

## 免责声明

本 Skill 仅供学习研究使用，数据来源于 12306 官方公开接口。
请遵守相关法律法规和 12306 使用条款。

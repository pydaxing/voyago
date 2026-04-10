# SCHEMA.md — 结构化 JSON Schema

**⛔ 本文档定义了旅行规划的结构化 JSON 数据格式。Step 7 阶段 A 组装 JSON 时必须严格按此 Schema 填充，字段名不可修改，模块不可省略。**

---

## 顶层结构

```json
{
  "title": "旅行规划：{目的地} ({出发日期}~{返程日期})",
  "modules": [
    {"type": "overview",     "data": { ... }},
    {"type": "transport",    "data": { ... }},
    {"type": "hotels",       "data": { ... }},
    {"type": "itinerary",    "data": [ ... ]},
    {"type": "tickets",      "data": { ... }},
    {"type": "restaurants",  "data": [ ... ]},
    {"type": "budget",       "data": { ... }},
    {"type": "weather",      "data": { ... }},
    {"type": "tips",         "data": { ... }},
    {"type": "checklist",    "data": { ... }}
  ]
}
```

**⛔ 完整规划必须包含全部 10 个模块，禁止省略任何一个。**

---

## 1. overview（→ 一、行程概览）

```json
{
  "destination": "杭州",
  "date_range": "2026-04-05 ~ 2026-04-06",
  "days": 2,
  "nights": 1,
  "people": 2,
  "budget_level": "标准型",
  "accommodation": "舒适型酒店",
  "highlights": ["西湖环线骑行赏春", "灵隐寺祈福", "河坊街夜市美食"]
}
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `destination` | string | ✅ | 目的地城市 |
| `date_range` | string | ✅ | 日期范围 |
| `days` | number | ✅ | 天数 |
| `nights` | number | ✅ | 晚数 |
| `people` | number | ✅ | 人数 |
| `budget_level` | string | ✅ | 经济型/标准型/豪华型 |
| `accommodation` | string | ✅ | 住宿类型描述 |
| `highlights` | string[] | ✅ | 行程亮点（至少 3 条） |

---

## 2. transport（→ 二、往返交通）

```json
{
  "outbound": {
    "date": "2026-04-05",
    "trains": [ ... ],
    "flights": [ ... ],
    "recommendation": {
      "train": {"no": "G7543", "reason": "始发站，用时最短"},
      "flight": {"no": "MU5101", "reason": "早班直飞，准点率最高"}
    }
  },
  "return": {
    "date": "2026-04-06",
    "trains": [ ... ],
    "flights": [ ... ],
    "recommendation": { ... }
  }
}
```

**⛔ `trains[]` 和 `flights[]` 必须包含 API 返回的全部结果，不可只放推荐的几个。去程和返程都要查。**

### train 对象

```json
{
  "train_no": "G7543",
  "from_station": "上海虹桥",
  "to_station": "杭州东",
  "depart_time": "07:11",
  "arrive_time": "08:10",
  "duration": "59分钟",
  "seats": {
    "商务座": {"price": 405, "available": "有"},
    "一等座": {"price": 215, "available": "有"},
    "二等座": {"price": 87, "available": "有"}
  }
}
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `train_no` | string | ✅ | 车次号 |
| `from_station` | string | ✅ | 出发站 |
| `to_station` | string | ✅ | 到达站 |
| `depart_time` | string | ✅ | 出发时间 HH:MM |
| `arrive_time` | string | ✅ | 到达时间 HH:MM |
| `duration` | string | ✅ | 历时 |
| `seats` | object | ✅ | 各席别价格和余票 |

**seats 字段**支持两种格式：
```json
// 对象格式（含价格+余票）— 推荐
{"商务座": {"price": 405, "available": "有"}, "一等座": {"price": 215, "available": 5}}

// 字符串格式（仅余票）
{"商务座": "有", "一等座": "5", "二等座": "无"}
```

**available 值说明**：`"有"` = 余票充足(>10)，`"5"` = 具体余票数，`"无"` = 无票，`"无此席别"` = 不提供

### flight 对象

```json
{
  "flight_no": "MU5101",
  "airline": "东航",
  "aircraft": "320",
  "from_airport": "虹桥T2",
  "to_airport": "萧山T3",
  "depart_time": "08:00",
  "arrive_time": "09:15",
  "duration": "1h15m",
  "price": 480,
  "on_time_rate": "92%",
  "available": "有"
}
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `flight_no` | string | ✅ | 航班号 |
| `airline` | string | ✅ | 航司 |
| `aircraft` | string | | 机型 |
| `from_airport` | string | ✅ | 出发机场+航站楼 |
| `to_airport` | string | ✅ | 到达机场+航站楼 |
| `depart_time` | string | ✅ | 起飞时间 |
| `arrive_time` | string | ✅ | 降落时间 |
| `duration` | string | ✅ | 飞行时长 |
| `price` | number | ✅ | 最低价格（纯数字） |
| `on_time_rate` | string | | 准点率 |
| `available` | string | ✅ | 余票情况 |

---

## 3. hotels（→ 三、住宿推荐）

**⛔ `tiers` 必须有 3 个档次（经济/舒适/豪华），每个档次都必须有实际的酒店数据。**

```json
{
  "strategy": "距离西湖步行 10 分钟以内，兼顾地铁站",
  "tiers": [
    {
      "level": "经济型",
      "price_range": "¥150-250/晚",
      "hotels": [ ... ]
    },
    {
      "level": "舒适型",
      "price_range": "¥250-400/晚",
      "hotels": [ ... ]
    },
    {
      "level": "豪华型",
      "price_range": "¥400+/晚",
      "hotels": [ ... ]
    }
  ],
  "recommendation": {
    "name": "亚朵酒店(西湖店)",
    "reason": "性价比高，距西湖步行5分钟"
  }
}
```

### hotel 对象

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `name` | string | ✅ | 酒店名称 |
| `price` | number | ✅ | 每晚价格（纯数字） |
| `distance` | string | | 距核心区距离 |
| `star` | string | | 星级 |
| `facilities` | string | | 设施 |
| `brand` | string | | 品牌 |
| `score` | number | | 评分 |

---

## 4. itinerary（→ 四、Day-by-Day 行程）

`data` 为数组，每个元素代表一天：

```json
[
  {
    "day": 1,
    "date": "2026-04-05",
    "title": "西湖经典环线",
    "blocks": [ ... ]
  }
]
```

### block 类型详解

每个 block 必须包含 `type` 和 `time_range`。

#### type = "departure"（出发/到达）

```json
{
  "type": "departure",
  "time_range": "07:11 - 08:10",
  "title": "🚄 上海虹桥 → 杭州东",
  "description": "乘坐 G7543，二等座 ¥87，历时59分钟"
}
```

#### type = "attraction"（景点）

```json
{
  "type": "attraction",
  "time_range": "09:00 - 09:40",
  "attraction": {
    "name": "断桥残雪",
    "ticket_price": "免费",
    "duration": "约40分钟",
    "address": "杭州市西湖区北山街",
    "opening_hours": "全天",
    "highlights": ["西湖十景之一", "白蛇传故事发生地", "远眺宝石山"],
    "warnings": ["建议早到避开人流"],
    "xhs_tips": ["📷 最佳拍照点在桥的东侧，面朝宝石山方向", "⏰ 早上7点前人最少，适合拍空景", "🌅 日落时分断桥剪影是经典机位"]
  }
}
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `name` | string | ✅ | 景点名称 |
| `ticket_price` | string | ✅ | 门票价格（如 `"¥75"` 或 `"免费"`） |
| `duration` | string | ✅ | 建议游玩时长 |
| `address` | string | ✅ | 地址（来自 POI 查询） |
| `opening_hours` | string | ✅ | 开放时间 |
| `highlights` | string[] | ✅ | 游览重点（至少 2 条） |
| `warnings` | string[] | | 注意事项 |
| `xhs_tips` | string[] | ✅ | 小红书达人推荐（Step 6 补充：拍照点、隐藏玩法、省钱技巧等） |

#### type = "route"（路线导航）⛔ 最关键的 block 类型，禁止省略

**⛔ v3.0 重大变更：每段路线必须提供多种交通方案（`options[]`），让用户自主对比选择。**

```json
{
  "type": "route",
  "time_range": "08:10 - 09:00",
  "route": {
    "from": "杭州东站",
    "to": "断桥残雪",
    "distance": "8.5km",
    "options": [
      {
        "mode": "公共交通",
        "route_type": "metro",
        "recommended": true,
        "steps": [
          "🚶 步行至地铁站（3分钟）",
          "🚇 地铁1号线（往湘湖方向）",
          "   火车东站 → 龙翔桥站（5站，约15分钟）",
          "🚪 B出口",
          "🚶 步行至断桥（约15分钟，1.2公里）"
        ],
        "total_time": "约33分钟",
        "total_cost": "¥4",
        "nav_link": "https://uri.amap.com/navigation?from=120.2136,30.2910,杭州东站&to=120.1593,30.2614,断桥残雪&mode=bus&coordinate=gaode&callnative=1"
      },
      {
        "mode": "打车",
        "route_type": "taxi",
        "recommended": false,
        "steps": [
          "🚕 打车/网约车",
          "   约25分钟（8.5公里）"
        ],
        "total_time": "约25分钟",
        "total_cost": "约¥30-40",
        "nav_link": "https://uri.amap.com/navigation?from=120.2136,30.2910,杭州东站&to=120.1593,30.2614,断桥残雪&mode=car&coordinate=gaode&callnative=1"
      },
      {
        "mode": "骑行",
        "route_type": "riding",
        "recommended": false,
        "steps": [
          "🚲 共享单车（美团/哈啰）",
          "   沿天城路→凤起路→湖滨路（约35分钟，7.8公里）"
        ],
        "total_time": "约35分钟",
        "total_cost": "¥1.5",
        "nav_link": "https://uri.amap.com/navigation?from=120.2136,30.2910,杭州东站&to=120.1593,30.2614,断桥残雪&mode=ride&coordinate=gaode&callnative=1"
      }
    ]
  }
}
```

### route 顶层字段

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `from` | string | ✅ | 起点名称 |
| `to` | string | ✅ | 终点名称 |
| `distance` | string | ✅ | 两点间直线距离（如 `"8.5km"`） |
| `options` | option[] | ✅ | 多种交通方案（**至少 2 个**） |

### option 对象字段

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `mode` | string | ✅ | 交通方式描述（如 "公共交通"、"打车"、"步行"、"骑行"） |
| `route_type` | string | ✅ | 路线类型枚举（见下方） |
| `recommended` | boolean | ✅ | 是否为推荐方案（有且仅有 1 个为 true） |
| `steps` | string[] | ✅ | 逐步路线（用 emoji 标注交通方式） |
| `total_time` | string | ✅ | 全程耗时 |
| `total_cost` | string | ✅ | 全程费用 |
| `nav_link` | string | ✅ | 高德导航深链（**每种方案独立链接**） |

**⛔ route block 强制规则**：
- 每两个相邻景点/餐厅之间**都必须有一个 route block**
- `options[]` **至少 2 个方案**（推荐 + 至少 1 个备选）
- 每个 option 都必须有独立的 `steps[]`、`nav_link`
- 有且仅有 1 个 option 的 `recommended` 为 true
- **数据必须来自 amap-lbs Skill 的路线规划 API**

### 按距离推荐的 options 组合

| 距离 | 推荐 options 组合 |
|------|------------------|
| < 1km | 步行(推荐) + 骑行 |
| 1-3km | 步行 + 公交/地铁(推荐) + 打车 |
| 3-5km | 公交/地铁(推荐) + 打车 + 骑行 |
| 5-15km | 公交/地铁(推荐) + 打车 |
| > 15km | 打车(推荐) + 公交/地铁 |

### route_type 枚举值

| route_type | 说明 | 适用场景 |
|-----------|------|---------|
| `walking` | 步行导航 | 距离 < 1km |
| `metro` | 地铁导航 | 1-5km，有地铁覆盖 |
| `bus` | 公交导航 | 1-5km，无地铁 |
| `taxi` | 打车导航 | 偏远景区/无公共交通 |
| `transfer` | 换乘导航（地铁换乘/地铁+公交） | > 5km，需换乘 |
| `riding` | 骑行导航 | 1-5km，天气好 |

### steps[] 书写规范

每一步用 emoji 前缀标注交通方式，缩进表示附属信息：

| emoji | 含义 | 示例 |
|-------|------|------|
| 🚶 | 步行 | `🚶 步行至地铁站（3分钟）` |
| 🚇 | 地铁 | `🚇 地铁1号线（往湘湖方向）` |
| 🚌 | 公交 | `🚌 7路公交（往灵隐方向）` |
| 🚕 | 打车 | `🚕 打车/网约车` |
| 🚲 | 骑行 | `🚲 共享单车（约10分钟）` |
| 🔄 | 换乘 | `🔄 换乘2号线（往良渚方向）` |
| 🚪 | 出口 | `🚪 B出口` |

附属信息用缩进 + 箭头：
```
├─ 🚇 地铁1号线（往湘湖方向）
│   └─ 火车东站 → 龙翔桥站（5站，约15分钟）
```

### 高德导航链接格式

```
https://uri.amap.com/navigation?from={经度},{纬度},{起点名}&to={经度},{纬度},{终点名}&mode={walk|bus|car|ride}&policy={0|1|2|3}&coordinate=gaode&callnative=1
```

**mode 对应关系**：
| route_type | mode |
|-----------|------|
| `walking` | `walk` |
| `metro` / `bus` / `transfer` | `bus` |
| `taxi` | `car` |
| `riding` | `ride` |

**policy（可选，仅 car 有效）**：`0` 速度优先 / `1` 费用优先 / `2` 距离优先 / `3` 不走高速

**坐标必须来自 amap-lbs POI 查询，不可凭记忆编造。**

#### type = "meal"（餐饮）

```json
{
  "type": "meal",
  "time_range": "12:00 - 13:30",
  "meal": {
    "restaurant": "楼外楼",
    "address": "孤山路30号",
    "avg_price": "¥150-200",
    "recommended_dishes": ["西湖醋鱼", "龙井虾仁", "叫化鸡"],
    "specialty": "始创于1848年的杭帮菜老字号",
    "phone": "0571-87968888",
    "warnings": ["周末排队1-2小时，建议11:30前到"],
    "alternatives": ["知味观·味庄（杨公堤10-12号，人均¥120）"],
    "xhs_tips": ["🍴 必点西湖醋鱼，糖醋口味偏甜，本地人说味道正宗", "⏰ 工作日11:00到不用排队，周末至少提前1小时", "💰 人均比大众点评显示的贵20%，做好预算"]
  }
}
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `restaurant` | string | ✅ | 餐厅名称 |
| `address` | string | ✅ | 地址 |
| `avg_price` | string | ✅ | 人均消费 |
| `recommended_dishes` | string[] | ✅ | 推荐菜品 |
| `specialty` | string | | 特色介绍 |
| `phone` | string | | 联系电话（来自 POI 查询） |
| `warnings` | string[] | | 注意事项 |
| `alternatives` | string[] | | 备选餐厅 |
| `xhs_tips` | string[] | ✅ | 小红书达人推荐（Step 6 补充：必点菜品、排队技巧、真实人均等） |

#### type = "night_activity"（夜间活动）

```json
{
  "type": "night_activity",
  "time_range": "18:30 - 20:30",
  "title": "南宋御街 + 西湖音乐喷泉",
  "description": "📍 南宋御街：仿南宋建筑步行街\n📍 西湖音乐喷泉：每晚19:00和20:00各一场\n⚠️ 建议18:30到占位"
}
```

#### type = "hotel_checkin"（入住/休息）

```json
{
  "type": "hotel_checkin",
  "time_range": "21:00",
  "title": "返回酒店休息 🌙"
}
```

#### type = "alternative_plans"（备选方案）

```json
{
  "type": "alternative_plans",
  "time_range": "下午",
  "title": "下午可选方案",
  "alternatives": [
    {"name": "方案A：早返程（推荐）", "description": "13:30出发，15:00高铁返沪"},
    {"name": "方案B：加游西溪湿地", "description": "打车15分钟，门票¥80，17:00后返程"}
  ]
}
```

---

## 5. tickets（→ 五、景点门票汇总）

**⛔ 行程涉及的每个景点都必须出现，免费景点 price 写"免费"。**

```json
{
  "items": [
    {
      "name": "灵隐寺（飞来峰）",
      "price": "¥75",
      "opening_hours": "07:00 - 18:00",
      "duration": "2小时",
      "booking": "途牛 / 美团",
      "notes": "另需香花券 ¥30"
    }
  ],
  "total": "¥145"
}
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `name` | string | ✅ | 景点名称 |
| `price` | string | ✅ | 门票价格（如 `"¥75"` 或 `"免费"`） |
| `opening_hours` | string | | 开放时间 |
| `duration` | string | | 建议游玩时长 |
| `booking` | string | | 预订方式 |
| `notes` | string | | 备注 |

---

## 6. restaurants（→ 六、美食地图）

**⛔ 数据必须来自 amap-lbs POI 查询，不可凭记忆编造。**

`data` 为数组：

```json
[
  {
    "name": "楼外楼",
    "address": "孤山路30号",
    "avg_price": "¥150-200",
    "recommended_dishes": ["西湖醋鱼", "龙井虾仁"],
    "hours": "10:00 - 21:00",
    "specialty": "百年杭帮菜老字号",
    "phone": "0571-87968888"
  }
]
```

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `name` | string | ✅ | 餐厅名称 |
| `address` | string | ✅ | 地址 |
| `avg_price` | string | ✅ | 人均价格 |
| `recommended_dishes` | string[] | | 推荐菜品 |
| `hours` | string | | 营业时间 |
| `specialty` | string | | 特色介绍 |
| `phone` | string | | 联系电话（来自 POI 查询） |

---

## 7. budget（→ 七、费用预算明细）

**⛔ 必须有 3 个档次，每个档次都必须有详细的 items[]（不可为空），费用必须基于 API 查询的真实价格计算。**

```json
{
  "tiers": [
    {
      "level": "经济型",
      "total_per_person": 1002,
      "items": [
        {"category": "交通", "icon": "🚄", "detail": "高铁二等座往返 ¥87×2", "cost": "¥174"},
        {"category": "住宿", "icon": "🏨", "detail": "如家精选×1晚", "cost": "¥162"},
        {"category": "餐饮", "icon": "🍜", "detail": "2天×3餐×¥50", "cost": "¥300"},
        {"category": "门票", "icon": "🎫", "detail": "灵隐寺¥105+雷峰塔¥40", "cost": "¥145"},
        {"category": "市内交通", "icon": "🚇", "detail": "地铁+公交", "cost": "¥30"},
        {"category": "购物", "icon": "🛍️", "detail": "纪念品", "cost": "¥100"},
        {"category": "预备金", "icon": "💰", "detail": "10%", "cost": "¥91"}
      ]
    },
    {
      "level": "标准型",
      "total_per_person": 1839,
      "items": [
        {"category": "交通", "icon": "🚄", "detail": "高铁一等座往返 ¥215×2", "cost": "¥430"},
        {"category": "住宿", "icon": "🏨", "detail": "亚朵酒店×1晚", "cost": "¥337"},
        {"category": "餐饮", "icon": "🍜", "detail": "2天×3餐×¥80", "cost": "¥480"},
        {"category": "门票", "icon": "🎫", "detail": "灵隐寺¥105+雷峰塔¥40", "cost": "¥145"},
        {"category": "市内交通", "icon": "🚇", "detail": "地铁+打车", "cost": "¥80"},
        {"category": "购物", "icon": "🛍️", "detail": "纪念品+伴手礼", "cost": "¥200"},
        {"category": "预备金", "icon": "💰", "detail": "10%", "cost": "¥167"}
      ]
    },
    {
      "level": "豪华型",
      "total_per_person": 3878,
      "items": [
        {"category": "交通", "icon": "✈️", "detail": "机票经济舱往返 ¥480×2", "cost": "¥960"},
        {"category": "住宿", "icon": "🏨", "detail": "洲际酒店×1晚", "cost": "¥820"},
        {"category": "餐饮", "icon": "🍜", "detail": "2天×3餐×¥150", "cost": "¥900"},
        {"category": "门票", "icon": "🎫", "detail": "灵隐寺¥105+雷峰塔¥40", "cost": "¥145"},
        {"category": "市内交通", "icon": "🚕", "detail": "全程打车", "cost": "¥200"},
        {"category": "购物", "icon": "🛍️", "detail": "纪念品+丝绸", "cost": "¥500"},
        {"category": "预备金", "icon": "💰", "detail": "10%", "cost": "¥353"}
      ]
    }
  ],
  "recommendation": {
    "level": "标准型",
    "reason": "兼顾舒适与性价比"
  }
}
```

### budget item 对象

| 字段 | 类型 | 必须 | 说明 |
|------|------|:----:|------|
| `category` | string | ✅ | 费用分类（交通/住宿/餐饮/门票/市内交通/购物/预备金） |
| `icon` | string | ✅ | emoji 图标 |
| `detail` | string | ✅ | 明细描述 |
| `cost` | string | ✅ | 费用金额 |

---

## 8. weather（→ 八、天气和穿搭建议）

```json
{
  "forecast": {
    "temperature": "12°C ~ 22°C",
    "weather": "多云转晴",
    "wind": "东南风 3级"
  },
  "clothing": {
    "top": "薄毛衣 / 卫衣",
    "bottom": "牛仔裤 / 休闲裤",
    "shoes": "运动鞋 / 舒适步行鞋",
    "outerwear": "薄外套 / 冲锋衣",
    "accessories": "遮阳帽、防晒霜、雨伞备用"
  }
}
```

---

## 9. tips（→ 九、注意事项和避坑指南）

**⛔ 必须至少有交通、住宿、景点、美食四个分类。每个分类至少 2 条。**

```json
{
  "categories": [
    {
      "category": "交通避坑",
      "items": [
        "节假日高铁票提前3天抢，始发站更容易买到",
        "杭州东站到西湖地铁约40分钟，不要打车（堵车更慢）"
      ]
    },
    {
      "category": "住宿避坑",
      "items": [
        "西湖边酒店周末溢价30-50%，提前预订",
        "河坊街附近酒店隔音差，怕吵建议住龙翔桥地铁口"
      ]
    },
    {
      "category": "景点避坑",
      "items": [
        "灵隐寺需先买飞来峰门票再买香花券，分两次购买",
        "雷峰塔电梯排队1小时以上，建议爬楼梯"
      ]
    },
    {
      "category": "美食避坑",
      "items": [
        "楼外楼周末排队1-2小时，建议工作日或11:30前到",
        "河坊街小吃街偏游客化，本地人推荐去大学路"
      ]
    }
  ],
  "xhs_tips": ["🚫 西湖边拉客的'环湖游船'是黑船，正规码头在花港观鱼", "📱 灵隐寺现在需要支付宝预约，现场买不了票", "🍜 奎元馆的片儿川比楼外楼性价比高得多"]
}
```

---

## 10. checklist（→ 十、预订提醒和准备清单）

```json
{
  "booking_reminders": [
    "火车票/机票：提前 3 天预订（12306 App / 途牛）",
    "酒店：提前 7 天预订（节假日更早）",
    "景点门票：提前 1 天预订（需实名制）",
    "灵隐寺：需提前预约（支付宝搜"灵隐飞来峰"）"
  ],
  "packing_list": [
    "证件：身份证、学生证（门票优惠）",
    "电子产品：手机、充电宝、相机",
    "衣物：根据天气准备（参考第八章）",
    "药品：常备药、防晒霜、创可贴",
    "其他：雨伞、水杯"
  ]
}
```

---

## JSON 组装检查清单

**⛔ 组装 JSON 后必须逐项核对，任何一项不通过都必须修正：**

- [ ] `overview` — 所有字段都填了吗？highlights 至少 3 条？
- [ ] `transport.outbound.trains[]` — 包含了**全部**查到的车次？（不是只有推荐的几个）
- [ ] `transport.outbound.flights[]` — 包含了**全部**查到的航班？
- [ ] `transport.return` — 返程也填充了？trains[] 和 flights[] 都有数据？
- [ ] `hotels.tiers` — 有 3 个档次？**每个档次**都有酒店数据？
- [ ] `itinerary` — 每一天，相邻地点之间都有 `route` block？
- [ ] 每个 `route` block — `options[]` 至少有 2 种交通方案？
- [ ] 每个 option — 都有 `route_type`、`steps[]`、`nav_link`？
- [ ] 每个 option 的 `steps[]` — 用 emoji 标注了交通方式？标注了站数/方向/出口？
- [ ] 有且仅有 1 个 option 的 `recommended` 为 true？
- [ ] 每个 `attraction` block — 都有 `opening_hours`、`highlights`、`xhs_tips`？
- [ ] 每个 `meal` block — 都有 `address`、`avg_price`、`xhs_tips`？
- [ ] `tickets.items[]` — **每个**景点的门票信息都在？（含免费景点）
- [ ] `restaurants` — 包含了 API 查到的**所有**餐厅？
- [ ] `budget.tiers` — 有 3 个档次？每个档次的 `items[]` 都有详细明细（至少含交通/住宿/餐饮/门票/市内交通/预备金）？
- [ ] `weather` — forecast 和 clothing 都填了？
- [ ] `tips.categories` — 至少 4 个分类？每个分类至少 2 条？
- [ ] `tips.xhs_tips` — 小红书避坑补充内容有吗？
- [ ] `checklist` — booking_reminders 和 packing_list 都有内容？
- [ ] **所有 `xhs_tips` 字段** — attraction、meal、tips 的 xhs_tips 都填充了吗？（Step 6 补充）

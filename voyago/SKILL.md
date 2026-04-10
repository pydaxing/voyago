---
name: voyago
version: 4.0.0
description: >
  旅行规划 Ability（Skill 套装）。编排火车票、机票、酒店、门票、地图导航、攻略等 Skill，
  产出结构化 JSON（10 模块）并渲染为 Markdown。
  前置依赖：trains-12306、tuniu、hotel、amap-lbs、xiaohongshu-search。
  触发词："旅行规划"、"帮我安排行程"、"做个出行方案"、"周末游规划"、"完整行程"。
author: chengsong06@meituan.com
tags: [travel, planner, ability, itinerary, workflow]
---

# Voyago — 旅行规划 (多阶段编排)

## 架构概述

采用 **5 Phase 串行子 Agent** 架构，每个 Phase 独立上下文、通过 JSON 中间文件传递数据，彻底避免上下文膨胀导致后续步骤被跳过。

```
主 Agent（编排层）
  ├─ Phase 1 子Agent → S1-S2（需求+攻略）   → phase1.json
  ├─ Phase 2 子Agent → S3  （交通/门票/POI） → phase2.json
  ├─ Phase 3 子Agent → S4-S5（酒店+路线导航）→ phase3.json
  ├─ Phase 4 子Agent → S6  （小红书深度）    → phase4.json
  └─ Phase 5 子Agent → S7-SF（组装+渲染）    → final.json + final.md
```

## 前置依赖

| Skill | 用途 | Phase |
|-------|------|-------|
| `xiaohongshu-search` | 小红书攻略搜索 | 1, 4 |
| `trains-12306` | 火车票（余票/票价/换乘） | 2 |
| `tuniu` | 机票/酒店/门票 | 2, 3 |
| `hotel` | RollingGo 酒店搜索 | 3 |
| `amap-lbs` | POI/路线规划/周边查询 | 2, 3 |

---

## 执行入口（主 Agent 职责）

收到旅行规划请求后，主 Agent **必须按以下顺序执行**：

### 全局约束：禁止命令后处理

**所有 Skill 调用命令必须直接执行并返回原始输出，严禁在命令后追加管道或后处理逻辑。**

- 禁止：`tuniu call ticket query_cheapest_tickets -a '...' | python3 -c "..."`
- 禁止：`python ./scripts/query_tickets.py ... | jq '.results'`
- 禁止：`node scripts/poi-search.js ... 2>&1 | grep ...`
- 正确：直接执行命令，获取完整原始 JSON 输出后，由 AI 自行解读和提取所需信息

原因：管道后处理（如 `| python3 -c`、`| jq`、`| grep` 等）在解析输出时极易失败导致报错，且会丢失错误信息。

### Step 0: 初始化

1. 创建数据目录：`mkdir -p ~/.openclaw/voyago/data/{目的地}/`
2. 创建 TODO 文件：`~/.openclaw/voyago/todos/{目的地}-旅行规划.todo.md`
   - 将本文档「TODO 模板」部分原样写入，`{...}` 换成实际值

### Step 1~5: 按顺序 spawn 5 个子 Agent

**严格串行**：等 Phase N 完成并确认输出文件存在后，才 spawn Phase N+1。

每个 spawn 调用格式：
```
sessions_spawn({
  runtime: "subagent",
  mode: "run",
  task: "<见各 Phase 的 task 指令>",
  runTimeoutSeconds: <见各 Phase 的超时>
})
```

每个 Phase 完成后，主 Agent 必须 `read` 对应的输出 JSON 文件确认存在且非空。

### Step 6: 交付

读取 `~/.openclaw/voyago/data/{目的地}/final.md` 展示给用户。

---

## Phase 1: 需求确认 + 攻略 (S1-S2)

**超时**: 600 秒
**输出**: `~/.openclaw/voyago/data/{目的地}/phase1.json`

### task 指令模板

```
你是旅行规划助手 Voyago Phase 1。严格执行以下步骤：

工作目录: ~/Workspace/XiaMi
数据目录: ~/.openclaw/voyago/data/{目的地}/
TODO 文件: ~/.openclaw/voyago/todos/{目的地}-旅行规划.todo.md

【执行协议】
- 严格串行逐条执行，不跳过
- 每完成一条：write 更新 TODO（[ ] → [x]，___ 填实际数字）
- 调用 Skill 前：先 read 该 Skill 的 SKILL.md
- 所有 Skill 命令直接执行，禁止追加管道后处理（| python3 / | jq / | grep 等）

【步骤】
S1-1: 明确用户需求。需求信息：目的地={目的地} 出发地={出发地} 日期={出发}~{返程} 人数={N} 预算={档次} 偏好={偏好}
S2-1: read xiaohongshu-search SKILL.md → 搜索「{目的地} 旅行攻略」top_k=10-15 → 提取灵感：景点/美食/避坑。攻略仅作灵感，价格/地址以后续 API 为准。Skill 未装或无法访问标注原因跳过。

【输出】
完成后将结果写入 {数据目录}/phase1.json，格式：
{
  "requirements": {
    "destination": "目的地",
    "origin": "出发地",
    "date_start": "YYYY-MM-DD",
    "date_end": "YYYY-MM-DD",
    "days": N,
    "nights": N,
    "people": N,
    "budget_level": "经济型/标准型/豪华型",
    "preferences": ["偏好1", "偏好2"]
  },
  "xhs_inspiration": {
    "attractions": ["景点1", "景点2", ...],
    "foods": ["美食1", "美食2", ...],
    "tips": ["避坑1", "避坑2", ...]
  }
}
```

---

## Phase 2: 多维数据查询 (S3)

**超时**: 1200 秒
**读取**: phase1.json
**输出**: `~/.openclaw/voyago/data/{目的地}/phase2.json`

### task 指令模板

```
你是旅行规划助手 Voyago Phase 2。严格执行以下步骤：

工作目录: ~/Workspace/XiaMi
数据目录: ~/.openclaw/voyago/data/{目的地}/
TODO 文件: ~/.openclaw/voyago/todos/{目的地}-旅行规划.todo.md

【前置】先 read {数据目录}/phase1.json 获取需求参数。

【执行协议】
- 严格串行逐条执行，不跳过
- 每完成一条：write 更新 TODO（[ ] → [x]，___ 填实际数字）
- 调用 Skill 前：先 read 该 Skill 的 SKILL.md
- 所有 Skill 命令直接执行，禁止追加管道后处理（| python3 / | jq / | grep 等）

【步骤】
S3-1: 火车票：read trains-12306 SKILL.md → 查去程+返程全部车次（全量展示，有翻页必翻）→ 余票不含票价，需单独调票价查询
S3-2: 机票：read tuniu SKILL.md → 查去程+返程至少 2-3 页（tuniu 格式：tuniu call <server> <tool> -a '<JSON>'）
S3-3: 门票：read tuniu SKILL.md → 逐景点查所有票型。无结果换关键词重试 → 用 amap POI 获基本信息 → 标注"参考价格，以现场为准"
S3-4: POI 验证：read amap-lbs SKILL.md → 每个景点查坐标+开放时间。⚠️ 坐标必须记录，Phase 3 路线导航依赖
S3-5: 美食 POI：amap-lbs 搜核心景点周边餐厅 radius=3000。获取地址、坐标、营业时间

【输出】
完成后写入 {数据目录}/phase2.json，格式：
{
  "trains": {
    "outbound": [完整车次数组，每个含 train_no/from_station/to_station/depart_time/arrive_time/duration/seats],
    "return": [同上]
  },
  "train_prices": {
    "outbound": [查过票价的车次数组，含 prices],
    "return": [同上]
  },
  "flights": {
    "outbound": [完整航班数组],
    "return": [同上]
  },
  "tickets": [
    {"name": "景点名", "types": [票型数组], "source": "tuniu/amap/参考"}
  ],
  "attractions": [
    {"name": "景点名", "location": {"lng": x, "lat": y}, "address": "地址", "hours": "开放时间"}
  ],
  "restaurants": [
    {"name": "餐厅名", "location": {"lng": x, "lat": y}, "address": "地址", "hours": "营业时间", "category": "分类"}
  ]
}
```

---

## Phase 3: 酒店 + 路线导航 (S4-S5)

**超时**: 1200 秒
**读取**: phase1.json + phase2.json
**输出**: `~/.openclaw/voyago/data/{目的地}/phase3.json`

### task 指令模板

```
你是旅行规划助手 Voyago Phase 3。严格执行以下步骤：

工作目录: ~/Workspace/XiaMi
数据目录: ~/.openclaw/voyago/data/{目的地}/
TODO 文件: ~/.openclaw/voyago/todos/{目的地}-旅行规划.todo.md

【前置】
- read {数据目录}/phase1.json 获取需求
- read {数据目录}/phase2.json 获取景点/餐厅坐标（attractions[].location、restaurants[].location）

【执行协议】
- 严格串行逐条执行，不跳过
- 每完成一条：write 更新 TODO（[ ] → [x]，___ 填实际数字）
- 调用 Skill 前：先 read 该 Skill 的 SKILL.md
- 所有 Skill 命令直接执行，禁止追加管道后处理（| python3 / | jq / | grep 等）

【步骤 S4: 酒店查询】
S4-1: read hotel SKILL.md → RollingGo --size 15（--place-type 使用精确枚举值：城市/景点/机场/火车站/地铁站/酒店/区县/详细地址）
S4-2: read tuniu SKILL.md → 途牛酒店至少 2 页
S4-3: 分 3 档：经济/舒适/豪华。记录推荐酒店坐标

【步骤 S5: 路线导航】
S5-1: 梳理全部路线点对，必须覆盖：
  - 到达交通（火车站/机场）→ 酒店
  - 酒店 → 当日第一个景点
  - 景点 → 景点
  - 景点 ↔ 餐厅
  - 当日最后景点 → 酒店
  - 酒店 → 离开交通（火车站/机场）
  列出全部段，标上编号

S5-2: 逐段查询：read amap-lbs SKILL.md → 每段至少 2 种交通方案
  - 按距离选方案：< 1km 步行+骑行 / 1-5km 公交+步行+打车 / > 5km 公交+打车
  - 每种方案含：起终点坐标+名称、全程时间、费用、逐步步骤详情、独立高德导航链接
  - 标注一个推荐方案（综合时间、费用、便捷度）
  - 路线类型用 transfer（不是 transit），公交路线必须加 --city
  - ⚠️ 查完逐一核对 S5-1 列表，确认每段都有结果

【输出】
完成后写入 {数据目录}/phase3.json，格式：
{
  "hotels": {
    "economy": [酒店数组],
    "comfort": [酒店数组],
    "luxury": [酒店数组],
    "recommended": {"name": "推荐酒店", "location": {"lng": x, "lat": y}}
  },
  "routes": [
    {
      "segment_id": 1,
      "from": {"name": "地名", "location": {"lng": x, "lat": y}},
      "to": {"name": "地名", "location": {"lng": x, "lat": y}},
      "distance_km": N,
      "options": [
        {
          "type": "walking/transit/driving/cycling",
          "duration": "时间",
          "cost": "费用",
          "steps": ["步骤1", "步骤2"],
          "nav_link": "高德导航链接",
          "recommended": true/false
        }
      ]
    }
  ],
  "itinerary_outline": {
    "day1": ["地点1", "地点2", ...],
    "day2": ["地点1", "地点2", ...]
  }
}
```

---

## Phase 4: 小红书深度补充 (S6)

**超时**: 1200 秒
**读取**: phase1.json + phase3.json（itinerary_outline）
**输出**: `~/.openclaw/voyago/data/{目的地}/phase4.json`

### task 指令模板

```
你是旅行规划助手 Voyago Phase 4。严格执行以下步骤：

工作目录: ~/Workspace/XiaMi
数据目录: ~/.openclaw/voyago/data/{目的地}/
TODO 文件: ~/.openclaw/voyago/todos/{目的地}-旅行规划.todo.md

【前置】
- read {数据目录}/phase1.json 获取目的地
- read {数据目录}/phase3.json 的 itinerary_outline 获取确认的景点/餐厅列表

【执行协议】
- 严格串行逐条执行，不跳过
- 每完成一条：write 更新 TODO（[ ] → [x]，___ 填实际数字）
- 调用 Skill 前：先 read xiaohongshu-search 的 SKILL.md
- 所有 Skill 命令直接执行，禁止追加管道后处理（| python3 / | jq / | grep 等）
- Skill 未装或无法访问则标注原因跳过

【步骤】
S6-1: 拟定初步大纲（从 itinerary_outline 提取每日景点 + 餐厅列表）
S6-2: 逐景点搜 xhs_tips。提取：拍照打卡点、最佳游览路线、隐藏玩法、真实排队时长
S6-3: 逐餐厅搜 xhs_tips。提取：必点菜品、真实人均、排队技巧
S6-4: 搜「{目的地} 避坑/踩雷」。搜索失败标注"暂无"

【输出】
完成后写入 {数据目录}/phase4.json，格式：
{
  "attraction_tips": {
    "景点名": {
      "photo_spots": ["打卡点1"],
      "best_route": "最佳游览路线",
      "hidden_gems": ["隐藏玩法"],
      "queue_time": "真实排队时长"
    }
  },
  "restaurant_tips": {
    "餐厅名": {
      "must_order": ["必点菜品"],
      "avg_price": "真实人均",
      "queue_tips": "排队技巧"
    }
  },
  "avoid_tips": ["避坑1", "避坑2", ...]
}
```

---

## Phase 5: 组装 JSON + 渲染 Markdown (S7-SF)

**超时**: 1800 秒
**读取**: phase1~phase4 全部 JSON + reference/SCHEMA.md + reference/TEMPLATE.md
**输出**: `~/.openclaw/voyago/data/{目的地}/final.json` + `final.md`

### task 指令模板

```
你是旅行规划助手 Voyago Phase 5（最终阶段）。严格执行以下步骤：

工作目录: ~/Workspace/XiaMi
数据目录: ~/.openclaw/voyago/data/{目的地}/
TODO 文件: ~/.openclaw/voyago/todos/{目的地}-旅行规划.todo.md
Ability 目录: ~/Workspace/XiaMi/abilities/voyago/

【前置：读取全部数据】
1. read {数据目录}/phase1.json（需求+攻略）
2. read {数据目录}/phase2.json（交通/门票/POI）
3. read {数据目录}/phase3.json（酒店/路线/行程大纲）
4. read {数据目录}/phase4.json（小红书深度数据）
5. read {Ability 目录}/reference/SCHEMA.md（JSON Schema 定义）
6. read {Ability 目录}/reference/TEMPLATE.md（Markdown 渲染规则）

【执行协议】
- 严格串行逐条执行
- 每完成一条：write 更新 TODO（[ ] → [x]）
- 所有 Skill 命令直接执行，禁止追加管道后处理（| python3 / | jq / | grep 等）

【步骤】
S7-1: 按 SCHEMA.md 组装 10 模块 JSON：
  - overview: 从 phase1 requirements 填充
  - transport: 从 phase2 trains/flights 填充（⚠️ trains[]/flights[] 必须包含全部结果，不可只放推荐）
  - hotels: 从 phase3 hotels 填充（3 档）
  - itinerary: 从 phase3 itinerary_outline + phase3 routes + phase2 attractions 组装 Day-by-Day（每两个地点间必须有 route block）
  - tickets: 从 phase2 tickets 填充
  - restaurants: 从 phase2 restaurants + phase4 restaurant_tips 填充
  - budget: 根据实际数据计算 3 档预算
  - weather: 根据目的地和日期填充
  - tips: 从 phase4 avoid_tips + phase1 xhs_inspiration.tips 填充
  - checklist: 生成预订提醒和准备清单
  - 所有价格/余票/时间必须来自 API 查询结果
  - 核对 SCHEMA.md 末尾「JSON 组装检查清单」

  组装完成后写入 {数据目录}/final.json

S7-2: 按 TEMPLATE.md 渲染 10 章节 Markdown：
  - 10 章节标题一字不差，顺序固定，章节不可删减
  - 路线导航链接用 Markdown 格式，放在代码块外
  - 路线渲染为对比表格 + 推荐方案详情
  - 景点/餐厅下有「小红书达人推荐」（从 phase4 attraction_tips/restaurant_tips 填充）
  - 火车票/机票用表格展示全部结果，数据多时分档次但不删减
  - 核对 TEMPLATE.md 末尾「渲染检查清单」

  渲染完成后写入 {数据目录}/final.md

SF-1: 最终检查：read TODO 确认全部勾选 → read final.json 确认 10 模块完整 → read final.md 确认 10 章节齐全标题一字不差
```

---

## TODO 模板

```markdown
# {目的地} 旅行规划 TODO

## Phase 1: 需求确认 + 攻略 (S1-S2)
- [ ] **S1-1** 明确需求：目的地={目的地} 出发地={出发地} 日期={出发}~{返程} 人数={N} 预算={档次} 偏好={偏好}
- [ ] **S2-1** xiaohongshu-search → 搜索「{目的地} 旅行攻略」top_k=10-15 → 提取灵感：景点___个 美食___个 避坑___条
→ 输出: phase1.json

## Phase 2: 多维数据查询 (S3)
- [ ] **S3-1** 火车票：trains-12306 → 去程___趟 返程___趟（全量+票价）
- [ ] **S3-2** 机票：tuniu → 去程___班 返程___班（至少 2-3 页）
- [ ] **S3-3** 门票：tuniu → 逐景点查询（{景点1}/{景点2}/... 共___个）
- [ ] **S3-4** POI 验证：amap-lbs → 每景点查坐标+开放时间（共___个）
- [ ] **S3-5** 美食 POI：amap-lbs → 核心景点周边餐厅 radius=3000（共___家）
→ 输出: phase2.json

## Phase 3: 酒店 + 路线导航 (S4-S5)
- [ ] **S4-1** RollingGo 酒店 --size 15（返回___家）
- [ ] **S4-2** 途牛酒店至少 2 页（返回___家）
- [ ] **S4-3** 分 3 档：经济___家 舒适___家 豪华___家
- [ ] **S5-1** 梳理全部路线点对（共___段）
- [ ] **S5-2** 逐段查询路线（已完成 ___/___ 段，每段 ≥2 方案）
→ 输出: phase3.json

## Phase 4: 小红书深度补充 (S6)
- [ ] **S6-1** 拟定初步大纲（每日景点 + 餐厅列表）
- [ ] **S6-2** 逐景点搜 xhs_tips（{景点1}/{景点2}/... 共___个）
- [ ] **S6-3** 逐餐厅搜 xhs_tips（{餐厅1}/{餐厅2}/... 共___个）
- [ ] **S6-4** 搜「{目的地} 避坑/踩雷」
→ 输出: phase4.json

## Phase 5: 组装 + 渲染 (S7-SF)
- [ ] **S7-1** 按 SCHEMA.md 组装 10 模块 JSON → final.json
- [ ] **S7-2** 按 TEMPLATE.md 渲染 10 章节 Markdown → final.md
- [ ] **SF-1** 最终检查：全部勾选 + JSON 10 模块完整 + Markdown 10 章节齐全
```

---

## 参考文档

| 文件 | 何时读 | 谁读 |
|------|--------|------|
| `./reference/SCHEMA.md` | Phase 5 S7-1 前 | Phase 5 子Agent |
| `./reference/TEMPLATE.md` | Phase 5 S7-2 前 | Phase 5 子Agent |

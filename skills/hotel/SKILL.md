---
name: hotel
version: 2.0.0
description: >
  全球酒店实时搜索与预订查询。支持按城市、景点、机场、火车站、地铁站等地点搜索酒店，可指定入住日期、住宿天数、星级范围、每晚预算上限、最小房间面积、距离范围等条件精确筛选。支持通过标签过滤酒店特色（如免费WiFi、户外泳池、宠物友好、提供家庭房等71个标签），支持海外酒店搜索（日本、美国等）。可查询单个酒店的全部房型、实时价格、取消政策，支持指定成人数、儿童数及年龄、房间数。
  例如："找杭州西湖附近4星以上酒店，4月10号住2晚"、"东京迪士尼附近有泳池的亲子酒店"、"上海浦东机场附近500元以内的酒店"、"查一下北京王府井天伦王朝酒店的房型和价格"等。
author: chengsong06@meituan.com
tags:
  - hotel
  - travel
  - booking
---

# Hotel

基于 RollingGo CLI 的智能酒店搜索技能。支持标签元数据查询、酒店搜索（含日期/星级/价格/标签/距离筛选）、酒店详情及房型价格查询。

## Setup

首次使用时检查 `rollinggo` 是否已安装，未安装则直接执行安装：

```bash
which rollinggo || npm install -g rollinggo@latest
```

---

## 功能 1: 获取搜索标签（hotel-tags）

获取所有可用的酒店标签及分类，供 search-hotels 的标签筛选参数使用。

```bash
rollinggo hotel-tags --api-key mcp_0b0860659a20485c9790cd6ecf59842b
```

### 出参

`tags` 数组（71 个标签），每个标签对象：

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 标签名称（直接用于筛选参数） |
| `category` | string | 所属分类 |
| `description` | string | 标签说明 |

**标签分类速查（10 类 71 个）**:

| 分类 | 数量 | 常用标签 |
|------|------|---------|
| 品牌与评分 | 3 | 国际连锁品牌、当地热门品牌、单体酒店 |
| 特色卖点 | 12 | 临近商场、提供SPA服务、仅限成人入住 |
| 核心设施 | 9 | 室内恒温泳池、户外泳池、健身房、免费WiFi、免费停车场 |
| 亲子家庭 | 5 | 儿童乐园、儿童泳池、提供家庭房 |
| 服务细节 | 3 | 宠物友好、中文服务、中文标识 |
| 服务与餐饮 | 5 | 供应中式早餐、24小时前台、客房点餐 |
| 交通与支付 | 4 | 机场接送班车、支持支付宝/微信、支持银联卡 |
| 景观与房型 | 19 | 提供大床房、提供双床房、部分客房带有海景/城景/山景 |
| 酒店类型 | 9 | 性价比酒店、度假酒店、商务酒店、亲子酒店 |
| 价格相关 | 2 | 预估最低价、城市价格排名 |

---

## 功能 2: 酒店搜索（search-hotels）

### 入参

| 参数 | 必填 | 说明 | 有效性 | 示例 |
|------|------|------|--------|------|
| `--api-key` | ✅ | API密钥 | - | mcp_0b0860659a20485c9790cd6ecf59842b |
| `--origin-query` | ✅ | 用户原始自然语言需求 | ✅ 影响语义排序 | "上海外滩五星酒店" |
| `--place` | ✅ | 地点名称 | ✅ 生效 | "上海外滩" / "东京迪士尼" |
| `--place-type` | ✅ | 地点类型（枚举值见下方） | ✅ 生效 | "景点" |
| `--size` | ❌ | 返回数量，默认5，最大20 | ✅ 生效 | 10 |
| `--check-in-date` | ❌ | 入住日期 YYYY-MM-DD | ✅ 影响价格和bookingUrl | "2026-04-10" |
| `--stay-nights` | ❌ | 住宿天数，>=1 | ✅ 影响bookingUrl | 2 |
| `--adult-count` | ❌ | 每间房成人数，默认2 | ✅ 反映在bookingUrl | 2 |
| `--star-ratings` | ❌ | 星级范围 min,max（0.0-5.0，步长0.5） | ✅ 硬过滤 | "4.5,5.0" |
| `--distance-in-meter` | ❌ | 距离上限（米），对POI类地点有效 | ✅ 硬过滤 | 3000 |
| `--max-price-per-night` | ❌ | 每晚价格上限（CNY） | ✅ 硬过滤 | 500 |
| `--min-room-size` | ❌ | 最小房间面积（㎡） | ✅ 硬过滤 | 50 |
| `--required-tag` | ❌ | 必须包含的标签，硬过滤，可重复 | ✅ 生效 | "免费WiFi" |
| `--preferred-tag` | ❌ | 偏好标签，影响排序，可重复 | ✅ 匹配的排前面 | "户外泳池" |
| `--excluded-tag` | ❌ | 排除标签，硬过滤，可重复 | ✅ 生效 | "仅限成人入住" |
| `--preferred-brand` | ❌ | 偏好品牌，软偏好，可重复 | ⚠️ 弱影响 | "万豪" |
| `--country-code` | ❌ | ISO 3166-1 alpha-2 国家码 | ✅ 跨国搜索时使用 | "JP" |
| `--format` | ❌ | 输出格式 json/table | ✅ 仅search-hotels支持table | "table" |

**place-type 枚举值**: `城市` / `景点` / `机场` / `火车站` / `地铁站` / `酒店` / `区/县` / `详细地址`

### 示例

```bash
# 基础搜索（仅必填参数）
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "上海外滩酒店" \
  --place "上海外滩" \
  --place-type "景点"

# 带日期+星级+数量
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "杭州西湖4星以上酒店，4月10号住2晚" \
  --place "杭州西湖" \
  --place-type "景点" \
  --check-in-date "2026-04-10" \
  --stay-nights 2 \
  --adult-count 2 \
  --star-ratings "4.0,5.0" \
  --size 10

# 价格+距离限制
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "杭州西湖附近1500以内的酒店" \
  --place "杭州西湖" \
  --place-type "景点" \
  --max-price-per-night 1500 \
  --distance-in-meter 3000 \
  --size 10

# 最小房间面积
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "上海大房间酒店" \
  --place "上海" \
  --place-type "城市" \
  --min-room-size 50 \
  --size 5

# 标签筛选（多标签组合）
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "上海有泳池和健身房的酒店" \
  --place "上海" \
  --place-type "城市" \
  --preferred-tag "户外泳池" \
  --preferred-tag "健身房" \
  --required-tag "免费WiFi" \
  --excluded-tag "仅限成人入住" \
  --size 10

# 海外搜索（需指定country-code）
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "东京迪士尼附近亲子酒店" \
  --place "东京迪士尼" \
  --place-type "景点" \
  --country-code "JP" \
  --preferred-tag "提供家庭房" \
  --size 5

# 机场附近酒店
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "浦东机场附近酒店" \
  --place "上海浦东国际机场" \
  --place-type "机场" \
  --size 5

# 火车站附近酒店
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "虹桥火车站附近酒店" \
  --place "上海虹桥火车站" \
  --place-type "火车站" \
  --size 5

# 表格格式输出
rollinggo search-hotels \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --origin-query "北京酒店" \
  --place "北京" \
  --place-type "城市" \
  --size 5 \
  --format table
```

### 出参

`hotelInformationList` 酒店数组，每个对象：

| 字段 | 类型 | 说明 |
|------|------|------|
| `hotelId` | int | 酒店ID（用于 hotel-detail 查询） |
| `name` | string | 酒店名称（中英文） |
| `brand` | string/null | 品牌名称 |
| `starRating` | float | 星级（如 5.0, 4.0） |
| `address` | string | 地址 |
| `latitude` / `longitude` | float | 经纬度 |
| `distanceInMeters` | int | 距搜索地点距离（米） |
| `price.lowestPrice` | int | 最低价（元/晚） |
| `price.currency` | string | 币种（CNY） |
| `price.hasPrice` | bool | 是否有价格 |
| `imageUrl` | string | 酒店封面图URL |
| `bookingUrl` | string | 预订链接（含日期/人数参数） |
| `hotelAmenities` | string[] | 酒店设施列表 |
| `tags` | object[] | 标签列表（含name/category/description） |
| `description` | string | 酒店描述 |
| `areaCode` | string | 地区代码（如CN） |
| `destinationId` | int | 目的地ID |
| `score` | float | 评分 |

---

## 功能 3: 酒店详情（hotel-detail）

### 入参

| 参数 | 必填 | 说明 | 有效性 | 示例 |
|------|------|------|--------|------|
| `--api-key` | ✅ | API密钥 | - | mcp_0b0860659a20485c9790cd6ecf59842b |
| `--hotel-id` | ✅* | 酒店ID（优先使用） | ✅ 生效 | 43615 |
| `--name` | ✅* | 酒店名称（模糊匹配，无ID时用） | ✅ 生效 | "北京王府井天伦" |
| `--check-in-date` | ❌ | 入住日期 YYYY-MM-DD | ✅ 影响价格和URL | "2026-04-10" |
| `--check-out-date` | ❌ | 离店日期（必须晚于check-in-date） | ✅ 影响价格 | "2026-04-12" |
| `--adult-count` | ❌ | 每间房成人数，默认2 | ✅ 影响价格和URL | 2 |
| `--child-count` | ❌ | 每间房儿童数（须与child-age次数一致） | ✅ 影响房型数和价格 | 2 |
| `--child-age` | ❌ | 儿童年龄（可重复，次数=child-count） | ✅ 反映在URL | --child-age 3 --child-age 7 |
| `--room-count` | ❌ | 房间数，默认1 | ✅ 反映在URL | 1 |
| `--country-code` | ❌ | 国家码 | ✅ 生效 | "JP" |
| `--currency` | ❌ | 币种，默认CNY | ⚠️ 仅CNY有效 | "CNY" |

> `--hotel-id` 和 `--name` 二选一，有 hotel-id 时优先使用

### 示例

```bash
# 基础查询（带日期，推荐）
rollinggo hotel-detail \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --hotel-id 43615 \
  --check-in-date "2026-04-10" \
  --check-out-date "2026-04-12" \
  --adult-count 2 \
  --room-count 1

# 不带日期（返回默认明天的参考价）
rollinggo hotel-detail \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --hotel-id 43615

# 带儿童查询
rollinggo hotel-detail \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --hotel-id 29527 \
  --check-in-date "2026-04-10" \
  --check-out-date "2026-04-11" \
  --adult-count 2 \
  --child-count 2 \
  --child-age 3 \
  --child-age 7 \
  --room-count 1

# 多间房查询
rollinggo hotel-detail \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --hotel-id 43615 \
  --check-in-date "2026-04-10" \
  --check-out-date "2026-04-11" \
  --adult-count 2 \
  --room-count 2

# 按名称模糊查询（无hotel-id时使用）
rollinggo hotel-detail \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --name "北京王府井天伦" \
  --check-in-date "2026-04-10" \
  --check-out-date "2026-04-12"

# 海外酒店详情
rollinggo hotel-detail \
  --api-key mcp_0b0860659a20485c9790cd6ecf59842b \
  --hotel-id 118607 \
  --check-in-date "2026-04-10" \
  --check-out-date "2026-04-11" \
  --country-code "JP"
```

### 出参

**顶层字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| `success` | bool | 查询是否成功 |
| `errorMessage` | string/null | 错误信息（失败时） |
| `hotelId` | int | 酒店ID |
| `name` | string | 酒店名称 |
| `checkIn` | string | 实际入住日期 |
| `checkOut` | string | 实际离店日期 |
| `bookingUrl` | string | 预订链接（含完整日期/人数参数） |
| `roomRatePlans` | array | 房型方案列表 |

**roomRatePlans 每个房型对象**:

| 字段 | 类型 | 说明 |
|------|------|------|
| `roomTypeId` | int | 房型ID |
| `roomName` | string | 房型英文名 |
| `roomNameCn` | string | 房型中文名 |
| `ratePlanId` | string | 价格方案ID |
| `ratePlanName` | string | 价格方案名称 |
| `bedType` | int | 床型代码 |
| `bedTypeDescription` | string | 床型描述 |
| `currency` | string | 币种 |
| `totalPrice` | float | 总价（通常为0，见下方说明） |
| `cancellationPolicies` | array | 取消政策数组 |
| `cancellationPolicies[0].amount` | float | **实际价格** |
| `cancellationPolicies[0].fromDate` | string | 免费取消截止日期 |

> **价格读取**: `totalPrice` 通常为 0，实际价格从 `cancellationPolicies[0].amount` 读取

---

## Key Rules

1. **禁止命令后处理**：所有 `rollinggo` 命令必须直接执行并返回原始输出，**严禁在命令后追加管道或后处理逻辑**（如 `| python3 -c "..."`、`| jq`、`| grep` 等）。正确做法是直接执行命令，获取完整原始 JSON 后由 AI 自行解读
2. **`--place-type` 必须使用精确枚举值**: 城市 / 景点 / 机场 / 火车站 / 地铁站 / 酒店 / 区/县 / 详细地址
2. **`--star-ratings` 格式**: `min,max`（如 `4.0,5.0`），范围 0.0-5.0，步长 0.5
3. **`--format table` 仅 search-hotels 支持**；hotel-detail 和 hotel-tags 不可使用
4. **`--child-count` 必须与 `--child-age` 出现次数完全一致**
5. **`--check-out-date` 必须晚于 `--check-in-date`**
6. **search-hotels 用 `--stay-nights`，hotel-detail 用 `--check-out-date`** —— 不可混用
7. **tag 字符串必须先通过 hotel-tags 获取**，不得自行编造
8. **不存在 `--tag` 参数**，标签过滤只能用 `--required-tag` / `--preferred-tag` / `--excluded-tag`
9. **`--currency` 目前仅支持 CNY**，传其他币种会导致查询失败返回空
10. **已知 hotel-id 时优先使用 `--hotel-id`**，`--name` 仅在无 ID 时使用

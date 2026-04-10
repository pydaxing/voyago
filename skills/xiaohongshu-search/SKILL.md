---
name: xiaohongshu-search
version: 1.0.0
description: >
  小红书内容搜索（浏览器版）。通过 Chrome 浏览器自动化搜索小红书平台笔记，
  返回标题、正文内容、图片列表、作者、互动数据和原文链接。
  支持按排序方式、笔记类型、发布时间等条件筛选。
  适用于生活攻略、旅游美食、穿搭护肤、购物测评等场景。
  例如："杭州三日游攻略"、"北京美食推荐"、"iPhone测评"、"护肤心得"等。
author: chengsong06@meituan.com
tags:
  - xiaohongshu
  - search
  - travel
  - lifestyle
---

# 小红书搜索 (xiaohongshu-search)

通过 Chrome 浏览器自动化搜索小红书平台笔记，返回标题、正文内容、图片和原文链接等结构化搜索结果。

## 环境要求

- Python 3.11+
- Chrome 浏览器（自动检测路径，或设置 `CHROME_BIN` 环境变量）
- 依赖安装：`pip install requests websockets`

## 使用方法

### 命令行

```bash
# 基础搜索（默认返回5条，含正文和图片）
python ./scripts/search_tool.py "成都三日游攻略"

# 指定返回数量
python ./scripts/search_tool.py "北京美食推荐" -k 10

# 带筛选条件
python ./scripts/search_tool.py "iPhone测评" --sort-by 最新 --note-type 视频

# 快速模式（跳过详情获取，仅返回标题和互动数据，更快）
python ./scripts/search_tool.py "杭州旅游" --no-detail

# 无头模式（无图形界面环境）
python ./scripts/search_tool.py "杭州旅游" --headless
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `query` | 搜索关键词（必填） | - |
| `-k` / `--top-k` | 返回结果数量 | 5 |
| `--sort-by` | 排序方式：综合 / 最新 / 最多点赞 / 最多评论 / 最多收藏 | 综合 |
| `--note-type` | 笔记类型：不限 / 视频 / 图文 | 不限 |
| `--publish-time` | 发布时间：不限 / 一天内 / 一周内 / 半年内 | 不限 |
| `--no-detail` | 跳过详情获取（更快，但无正文和图片） | false |
| `--port` | Chrome 调试端口 | 9222 |
| `--headless` | 无头模式 | false |

### 返回字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 笔记 ID |
| `displayTitle` | string | 笔记标题 |
| `content` | string | 笔记正文内容 |
| `url` | string | 小红书原文链接 |
| `image_urls` | array | 图片 URL 列表 |
| `type` | string | 笔记类型（normal/video） |
| `user.userId` | string | 作者 ID |
| `user.nickname` | string | 作者昵称 |
| `interactInfo.likedCount` | string | 点赞数 |
| `interactInfo.collectedCount` | string | 收藏数 |
| `interactInfo.commentCount` | string | 评论数 |
| `cover` | string | 封面图 URL |
| `xsecToken` | string | 安全令牌 |

### 返回示例

```json
{
  "results": [
    {
      "id": "66ceedb50000000025008fa7",
      "displayTitle": "杭州西湖三日游攻略",
      "content": "Day1: 断桥残雪→白堤→孤山...",
      "url": "https://www.xiaohongshu.com/explore/66ceedb50000000025008fa7",
      "image_urls": [
        "https://sns-webpic-qc.xhscdn.com/xxx.jpg",
        "https://sns-webpic-qc.xhscdn.com/yyy.jpg"
      ],
      "type": "normal",
      "user": {
        "userId": "5f1a2b3c4d5e6f",
        "nickname": "旅行达人"
      },
      "interactInfo": {
        "likedCount": "1234",
        "collectedCount": "567",
        "commentCount": "89",
        "sharedCount": "23"
      },
      "cover": "https://sns-webpic-qc.xhscdn.com/xxx.jpg",
      "xsecToken": "ABcde..."
    }
  ],
  "count": 1,
  "source": "browser"
}
```

## 适用场景

- **旅游攻略**: 目的地攻略、景点推荐、行程规划
- **美食探店**: 餐厅推荐、菜品测评、美食打卡
- **穿搭时尚**: 穿搭建议、搭配技巧、潮流趋势
- **美妆护肤**: 护肤心得、化妆教程、产品测评
- **购物决策**: 商品测评、开箱分享、性价比对比
- **家居生活**: 家居收纳、装修灵感、好物分享

## 首次使用

首次运行时会自动启动 Chrome 浏览器。小红书搜索对未登录用户也返回结果，但登录后可获得更完整的搜索结果。

登录方式：运行搜索命令后，在自动打开的 Chrome 窗口中手动登录小红书账号，后续搜索将自动使用已登录状态。

## 注意事项

- **禁止命令后处理**：搜索命令必须直接执行并返回原始输出，**严禁在命令后追加管道或后处理逻辑**（如 `| python3 -c "..."`、`| jq`、`| grep` 等）。正确做法是直接执行命令，获取完整原始 JSON 后由 AI 自行解读
- 默认模式会逐条获取笔记详情（正文+图片），每条约 3-5 秒；使用 `--no-detail` 可跳过，仅获取标题和互动数据
- 搜索结果数量由小红书平台控制（通常 10-20 条），`top_k` 参数从中截取前 N 条
- Chrome 用户数据存储在 `~/.xhs/chrome-profile/`，用于保持登录状态
- 建议 top_k 范围：精准查询 3-5，浏览发现 10-15
- 若详情获取失败（笔记不可访问等），该条结果的 `content` 和 `image_urls` 为空，不影响其余结果

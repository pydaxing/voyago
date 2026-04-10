# Voyago

**AI 驱动的一站式旅行规划套件** — 你说「帮我规划西安7日游」，AI 自动跑遍 12306、途牛、高德、小红书，20 分钟交付一份完整旅行规划。

## 架构

**1 个 Ability + 5 个 Skill**，基于 [OpenClaw](https://github.com/openclaw/openclaw) 平台构建。

```
主 Agent（编排层 - Voyago Ability）
  ├─ Phase 1 子Agent → 需求确认 + 攻略搜索
  ├─ Phase 2 子Agent → 交通/门票/POI 多维数据查询
  ├─ Phase 3 子Agent → 酒店搜索 + 路线导航
  ├─ Phase 4 子Agent → 小红书深度补充
  └─ Phase 5 子Agent → 组装输出
```

## 组件

| 组件 | 类型 | 说明 |
|------|------|------|
| [voyago](./voyago/) | Ability | 旅行规划编排层（调度 5 个 Skill） |
| [trains-12306](./skills/trains-12306/) | Skill | 12306 火车票查询（余票/票价/换乘） |
| [tuniu](./skills/tuniu/) | Skill | 途牛旅行助手（机票/酒店/门票/火车票） |
| [hotel](./skills/hotel/) | Skill | 全球酒店搜索（71 标签精确筛选） |
| [amap-lbs](./skills/amap-lbs/) | Skill | 高德地图服务（POI/路线/导航） |
| [xiaohongshu-search](./skills/xiaohongshu-search/) | Skill | 小红书搜索（攻略/美食/口碑） |

## 快速开始

在 OpenClaw 中安装所有组件后，对 AI 说：

> 帮我规划一下杭州两日游，4月15号出发，从北京走，2个人，标准预算

AI 会自动开始 5 阶段规划流程，约 20-30 分钟产出一份包含交通全量数据、三档酒店、逐日行程、导航路线、预算明细的完整规划。

## 输出成果

最终产出包含 10 大模块：行程概览、往返交通、住宿推荐、Day-by-Day 行程、景点门票、美食地图、费用预算、天气穿搭、避坑指南、预订清单。

## 作者

chengsong06

## License

MIT

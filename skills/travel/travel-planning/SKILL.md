---
name: travel-planning
description: 旅行规划技能。从小红书笔记链接中解析地点、攻略、美食，并结合地图信息生成行程。
metadata:
  tags: [travel, planning, itinerary, xiaohongshu, amap]
  always: false
---

# Travel Planning

从旅行笔记中提取地点、攻略与餐饮信息，输出结构化行程。

## 使用方式

- 优先读取用户给出的笔记链接
- 提取候选地点、交通、餐饮、注意事项
- 必要时调用地图工具完成校验
- 最终输出适合编辑与展示的旅行计划

## 输出要求

- 结构化
- 可编辑
- 可回溯
- 适合前端展示

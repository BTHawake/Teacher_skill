---
course: 调度实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day1
title: 次日复测 · 选择时刻与就绪队列
kind: review
layout: article
concepts: [选择时刻与就绪队列]
mode: assessment
assessment_kind: review
objectives:
  - 从到达时刻、执行长度与调度规则画出比例时间轴，说明第一个分歧点。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 从记忆中提取

先合上原课，独立给出依据。需要提示时可以展开，本次会记录帮助。

```quiz
{
  "questions": [
    {
      "prompt": "单核非抢占。甲在 0 到达需 5，乙在 1 到达需 1。SJF 能否在 1 改选乙？两者各等多久？",
      "answer": "不能，甲等 0，乙等 4。",
      "hint": "判断到达与调度是否必然同时发生。",
      "criterion": "说明非抢占前提和等待时间。",
      "explanation": "说明非抢占前提和等待时间。",
      "id": "Q1"
    }
  ]
}
```

---
course: 调度实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day7
title: 七日复测 · 选择时刻与就绪队列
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
      "prompt": "RR 时间片 2，唯一进程 A 在 0 到达需 5。第一个时间片结束后必须空闲吗？若 B 在时刻 2 到达且先于 A 回队，谁先运行？",
      "answer": "没有竞争时 A 继续。按题设 B 先入队，有 B 时选 B。",
      "hint": "分别写下两种情况下的就绪队列。",
      "criterion": "区分队空续跑和同刻入队约定。",
      "explanation": "区分队空续跑和同刻入队约定。",
      "id": "Q1"
    }
  ]
}
```

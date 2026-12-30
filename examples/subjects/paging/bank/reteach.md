---
course: 内存实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: reteach
title: 补讲 · 两只钟记录了什么？
kind: reteach
layout: article
concepts: [页面置换与缺页]
mode: learning
assessment_kind: practice
objectives:
  - 给定页框数与访问串，能定位四种策略第一次分歧，核算缺页并判断增加页框的影响。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 把装入与访问拆开记

桌上两本书，依次取 A、B，再翻 A。A 的入桌时间是 1，最后一次翻阅是 3。B 的两个时间都是 2。新书 C 需要位置时，按入桌时间换 A，按翻阅时间换 B。请把第三步改成翻 B，再观察两列最小值。

```quiz
{
  "questions": [
    {
      "prompt": "缓存只有两格。查红、蓝、红、绿，按最近使用淘汰谁？为什么？",
      "answer": "蓝。红刚刚重读，蓝的最近一次读取更早。",
      "hint": "写出绿色出现前的两个最后访问时刻。",
      "criterion": "能准确使用最后访问时间。",
      "explanation": "能准确使用最后访问时间。",
      "id": "Q1"
    }
  ]
}
```

---
course: 内存实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: transfer
title: 反向推理 · 怎样让两种策略分开？
kind: practice
layout: article
concepts: [页面置换与缺页]
mode: assessment
assessment_kind: variant
changed_condition: 由给串正向模拟改为构造满足指定分歧的最短操作。
prepared: true
objectives:
  - 给定页框数与访问串，能定位四种策略第一次分歧，核算缺页并判断增加页框的影响。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 从结果反推请求

这次请自己构造访问串。

```quiz
{
  "questions": [
    {
      "prompt": "三个空框按顺序装入甲、乙、丙。在丁到来前只许再访问一次已在内存中的页。怎样让 FIFO 和 LRU 在丁到来时换走不同的页？证明其他选择为何不行。",
      "answer": "再访问甲。FIFO 换甲，LRU 换乙。若访问乙或丙，甲的上次访问仍最早，二者都换甲。",
      "hint": "哪个页的上次使用时间最需要改变？",
      "criterion": "构造一次命中，比较结果并排除另外两种选择。",
      "explanation": "构造一次命中，比较结果并排除另外两种选择。",
      "id": "Q1"
    }
  ]
}
```

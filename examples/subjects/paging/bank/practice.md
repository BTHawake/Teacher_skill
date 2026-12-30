---
course: 内存实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: practice
title: 短练 · 两个易漏的条件
kind: practice
layout: article
concepts: [页面置换与缺页]
mode: learning
assessment_kind: practice
objectives:
  - 给定页框数与访问串，能定位四种策略第一次分歧，核算缺页并判断增加页框的影响。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 先判断，再解释

```quiz
{
  "questions": [
    {
      "prompt": "三框刚启动时查 A、A、B，发生几次置换？",
      "answer": "零次，两个不同页面都能进空框。",
      "hint": "区分缺页和置换。",
      "criterion": "说明存在空框。",
      "explanation": "说明存在空框。",
      "id": "Q1"
    },
    {
      "prompt": "某页是最早装入的，却刚被命中。下次满框缺页时 FIFO 还会选它吗？",
      "answer": "会，命中不会改变进入顺序。",
      "hint": "把装入和使用分两列。",
      "criterion": "解释 FIFO 的命中规则。",
      "explanation": "解释 FIFO 的命中规则。",
      "id": "Q2"
    }
  ]
}
```

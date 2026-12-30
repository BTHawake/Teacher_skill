---
course: 内存实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day7
title: 七日复测 · 页面置换与缺页
kind: review
layout: article
concepts: [页面置换与缺页]
mode: assessment
assessment_kind: review
objectives:
  - 给定页框数与访问串，能定位四种策略第一次分歧，核算缺页并判断增加页框的影响。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 从记忆中提取

先合上原课，独立给出依据。需要提示时可以展开，本次会记录帮助。

```quiz
{
  "questions": [
    {
      "prompt": "三框先有序装入 4、1、3，然后依次请求 4、2、3、1。第 5 步 LRU 和 OPT 分别换谁？为何后续缺页数不同？",
      "answer": "LRU 换 1，OPT 换 4。之后还会访问 1，4 不再出现。LRU 多缺一次。",
      "hint": "从请求页 2 的时刻分别向前和向后看。",
      "criterion": "根据过去和未来分别推断，解释差异。",
      "explanation": "根据过去和未来分别推断，解释差异。",
      "id": "Q1"
    }
  ]
}
```

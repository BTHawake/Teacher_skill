---
course: 浮点实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: practice
title: 短练 · 偏置与保留阶码
kind: practice
layout: article
concepts: [单精度编码与对阶]
mode: learning
assessment_kind: practice
objectives:
  - 拆解单精度位串，能说明对阶的依据，完成相消后的规格化并反向验算。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 把指数和阶码分开写

```quiz
{
  "questions": [
    {
      "prompt": "一个规格化数的真值指数为 −3，存入的阶码是多少？",
      "answer": "124。",
      "hint": "存入时需要补回偏置。",
      "criterion": "算出 −3+127。",
      "explanation": "算出 −3+127。",
      "id": "Q1"
    },
    {
      "prompt": "最小正规格化数的 E 是 0 还是 1？解释另一个值留给谁。",
      "answer": "1。0 留给零和非规格化数。",
      "hint": "检查保留区。",
      "criterion": "能区分保留阶码和最小正常阶码。",
      "explanation": "能区分保留阶码和最小正常阶码。",
      "id": "Q2"
    }
  ]
}
```

---
course: 浮点实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day1
title: 次日复测 · 单精度编码与对阶
kind: review
layout: article
concepts: [单精度编码与对阶]
mode: assessment
assessment_kind: review
objectives:
  - 拆解单精度位串，能说明对阶的依据，完成相消后的规格化并反向验算。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 从记忆中提取

先合上原课，独立给出依据。需要提示时可以展开，本次会记录帮助。

```quiz
{
  "questions": [
    {
      "prompt": "单精度计算 2.25 + (−1.75)。写出对阶后的尾数差、左规次数和编码。",
      "answer": "公共指数 1，1.001₂ − 0.111₂ = 0.010₂。左规两次，得到 0.5，0x3F000000。",
      "hint": "先求两个操作数各自的真值指数。",
      "criterion": "对阶、左规、编码和反算一致。",
      "explanation": "对阶、左规、编码和反算一致。",
      "id": "Q1"
    }
  ]
}
```

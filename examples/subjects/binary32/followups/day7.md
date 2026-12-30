---
course: 浮点实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day7
title: 七日复测 · 单精度编码与对阶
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
      "prompt": "某人把 1.5 + 1.5 编为 0x3FC00000。用读回值指出错误，再给出正确阶码与编码。",
      "answer": "原码读回 1.5。1.1₂ + 1.1₂ = 11.0₂，右规后阶码 128，结果 0x40400000。",
      "hint": "同号相加可能发生什么进位？",
      "criterion": "辨认右规、指数补偿与编码对应关系。",
      "explanation": "辨认右规、指数补偿与编码对应关系。",
      "id": "Q1"
    }
  ]
}
```

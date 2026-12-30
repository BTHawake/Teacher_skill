---
course: 浮点实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: transfer
title: 逆向构造 · 让阶码减少两级
kind: practice
layout: article
concepts: [单精度编码与对阶]
mode: assessment
assessment_kind: variant
changed_condition: 给定输出位模式和输入之一，反推另一输入及中间操作。
prepared: true
objectives:
  - 拆解单精度位串，能说明对阶的依据，完成相消后的规格化并反向验算。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 从目标结果反推第二个操作数

```quiz
{
  "questions": [
    {
      "prompt": "A=6.5，B 为负的规格化数。两数相加后恰为 0x3FC00000。求 B，说明对阶是否需要移位，以及相消后左规多少位。",
      "answer": "结果 1.5，所以 B=−5。二者指数同为 2，1.101₂ − 1.010₂ = 0.011₂，左规 2 次。",
      "hint": "先独立解码目标结果。",
      "criterion": "求出操作数，区分对阶与相消后的左规并给出位移依据。",
      "explanation": "求出操作数，区分对阶与相消后的左规并给出位移依据。",
      "id": "Q1"
    }
  ]
}
```

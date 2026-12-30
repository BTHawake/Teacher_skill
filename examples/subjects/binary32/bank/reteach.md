---
course: 浮点实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: reteach
title: 补讲 · 换算同一把尺
kind: reteach
layout: article
concepts: [单精度编码与对阶]
mode: learning
assessment_kind: practice
objectives:
  - 拆解单精度位串，能说明对阶的依据，完成相消后的规格化并反向验算。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 两条等长的刻度

0.11₂ × 2² 和 1.1₂ × 2¹ 都表示 3。尾数多乘一个 2，后面的尺度就要少乘一个 2。先把相等的两端各自转换成十进制，再把这个动作反过来。

```quiz
{
  "questions": [
    {
      "prompt": "把 0.011₂ × 2³ 规格化，写出真值。",
      "answer": "左移两位，得 1.1₂ × 2¹ = 3。",
      "hint": "找到第一个非零位，标出它离个位多远。",
      "criterion": "解释位移和指数补偿。",
      "explanation": "解释位移和指数补偿。",
      "id": "Q1"
    }
  ]
}
```

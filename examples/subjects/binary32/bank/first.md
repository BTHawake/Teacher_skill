---
course: 浮点实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: first
title: 独立重测 · 幅值相近的两个数
kind: practice
layout: article
concepts: [单精度编码与对阶]
mode: assessment
assessment_kind: first
objectives:
  - 拆解单精度位串，能说明对阶的依据，完成相消后的规格化并反向验算。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 更换操作数

```quiz
{
  "questions": [
    {
      "prompt": "计算 3.5 + (−2.75)，写出公共指数、相减结果、左规次数和最终单精度编码。",
      "answer": "e=1，1.11₂ − 1.011₂ = 0.011₂，左规两次到 1.1₂ × 2^−1，0x3F400000。",
      "hint": "用十进制差值核对数量级。",
      "criterion": "公共指数、尾数差、左规和编码都正确。",
      "explanation": "公共指数、尾数差、左规和编码都正确。",
      "id": "Q1"
    }
  ]
}
```

---
course: 算法与边界
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: transfer
title: 独立变式 · 二分查找的左边界
kind: practice
layout: article
concepts: [二分查找的左边界]
mode: assessment
assessment_kind: variant
prepared: true
changed_condition: 把不小于改为严格大于，等号所属分支变化。
first_step: 先独立作答，写下这次改变了什么。
objectives:
  - 在有序数组中找到第一个不小于目标值的位置，说明每次舍弃的依据。
sources:
  - 情境、材料、示范和练习均为本课自拟。
---
先独立完成新任务。若要看提示，先留下自己的尝试。

```quiz
{
  "questions": [
    {
      "prompt": "对 [1, 2, 2, 2, 7] 找第一个严格大于 2 的位置。写出应修改的比较、返回值和原因。",
      "answer": "改为 if a[m] <= x，返回 4。相等不再合格，必须连同中点一起排除。",
      "hint": "相等的元素现在是否合格？",
      "criterion": "指出等号的归属，解释整段排除的理由，返回位置 4。",
      "explanation": "指出等号的归属，解释整段排除的理由，返回位置 4。",
      "id": "Q1"
    }
  ]
}
```

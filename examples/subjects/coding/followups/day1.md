---
course: 算法与边界
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day1
title: 次日复测 · 二分查找的左边界
kind: review
layout: article
concepts: [二分查找的左边界]
mode: assessment
assessment_kind: review
objectives:
  - 在有序数组中找到第一个不小于目标值的位置，说明每次舍弃的依据。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 从记忆中提取

先合上原课，独立给出依据。需要提示时可以展开，本次会记录帮助。

```quiz
{
  "questions": [
    {
      "prompt": "数组 [2,5,5,9]。用左闭右开区间找首个不小于 5 的位置，写出每轮边界和下标。",
      "answer": "[0,4) → [0,2) → [0,1) → [1,1)，返回 1。",
      "hint": "中点等于目标时还能舍掉左侧吗？",
      "criterion": "保留更早相等的可能，说明停止条件。",
      "explanation": "保留更早相等的可能，说明停止条件。",
      "id": "Q1"
    }
  ]
}
```

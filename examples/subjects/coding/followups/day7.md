---
course: 算法与边界
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day7
title: 七日复测 · 二分查找的左边界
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
      "prompt": "按左闭右开约定查找 [0,4,4,6] 中首个不小于 8 的下标。结果能直接用作数组索引吗？空数组呢？",
      "answer": "返回 4，表示末尾之后，不能取元素。空数组返回 0，同样不可取。",
      "hint": "想一想右端点本身是否在区间内。",
      "criterion": "指出哨兵位置与越界边界。",
      "explanation": "指出哨兵位置与越界边界。",
      "id": "Q1"
    }
  ]
}
```

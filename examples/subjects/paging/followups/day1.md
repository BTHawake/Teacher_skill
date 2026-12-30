---
course: 内存实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: day1
title: 次日复测 · 页面置换与缺页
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
      "prompt": "三框起初为空。访问 3、4、3、5、6、3。第 5 步 FIFO 和 LRU 换出谁，全程各缺几次？",
      "answer": "FIFO 换 3，全程 5 次。LRU 换 4，全程 4 次。",
      "hint": "把进入顺序和最后出现的位置分开记。",
      "criterion": "定位分歧并算对最后一步。",
      "explanation": "定位分歧并算对最后一步。",
      "id": "Q1"
    }
  ]
}
```

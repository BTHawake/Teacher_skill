---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L02
artifact_id: variant-02
title: 变式 · 保护新的入口
kind: practice
layout: article
prepared: true
concepts: [权限保护]
mode: assessment
assessment_kind: variant
changed_condition: 从屏蔽位改为中断入口表
objectives:
  - 把判断依据迁移到变化后的条件。
sources:
  - [OSTEP 1.10 第 6 章，第 3–4、9 页](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---


```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "某机器禁止用户关时钟，却允许用户把时钟入口改到一段只会立即返回的代码。假定改写会生效。",
      "parts": [
        {
          "part_id": "fact",
          "prompt": "时钟请求还会到吗？",
          "answer": "仍可到达并被响应。这里没有改变计时或屏蔽条件。",
          "hint": "圈出题设中仍保持的条件。",
          "explanation": "仍可到达并被响应。这里没有改变计时或屏蔽条件。",
          "criterion": "仍可到达并被响应。这里没有改变计时或屏蔽条件。"
        },
        {
          "part_id": "why",
          "prompt": "为什么抢占保证仍会失效？",
          "answer": "预定的内核记账和调度路径被跳过，入口地址也需要保护。",
          "hint": "画出执行顺序，检查缺少哪一环。",
          "explanation": "预定的内核记账和调度路径被跳过，入口地址也需要保护。",
          "criterion": "预定的内核记账和调度路径被跳过，入口地址也需要保护。"
        }
      ]
    }
  ]
}
```

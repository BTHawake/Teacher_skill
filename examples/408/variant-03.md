---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L03
artifact_id: variant-03
title: 变式 · 一次还是两次
kind: practice
layout: article
prepared: true
concepts: [指令恢复点]
mode: assessment
assessment_kind: variant
changed_condition: 从未完成的取数改为已提交的扣款
objectives:
  - 把判断依据迁移到变化后的条件。
sources:
  - [OSTEP 1.10 第 21 章，第 5–7 页，图 21.3](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys.pdf)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---


```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "简化 CPU 已原子完成一次扣款，随后在指令边界响应了外设。下一条指令打印余额。",
      "parts": [
        {
          "part_id": "fact",
          "prompt": "正常恢复时先执行哪项操作？",
          "answer": "打印余额。",
          "hint": "圈出题设中仍保持的条件。",
          "explanation": "打印余额。",
          "criterion": "打印余额。"
        },
        {
          "part_id": "why",
          "prompt": "若重做刚才的指令会出现什么可观测错误？",
          "answer": "扣款已经生效，再扣一次使余额过低。",
          "hint": "画出执行顺序，检查缺少哪一环。",
          "explanation": "扣款已经生效，再扣一次使余额过低。",
          "criterion": "扣款已经生效，再扣一次使余额过低。"
        }
      ]
    }
  ]
}
```

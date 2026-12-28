---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L04
artifact_id: variant-04
title: 变式 · 缓冲区与权限
kind: practice
layout: article
prepared: true
concepts: [系统调用边界]
mode: assessment
assessment_kind: variant
changed_condition: 从磁盘读取改为队列消息
objectives:
  - 把判断依据迁移到变化后的条件。
sources:
  - [OSTEP 1.10 第 6 章，第 3 页](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf) 与 [Linux read(2) 的返回值和错误](https://man7.org/linux/man-pages/man2/read.2.html)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---


```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "用户程序从本地库缓存拿到上一条消息，随后请求内核读取另一个用户的私有消息队列。题设禁止跨用户读。",
      "parts": [
        {
          "part_id": "fact",
          "prompt": "第一次读取是否必然进入内核？",
          "answer": "若只从已有用户缓冲区取得且无其他事件，可以不进入。",
          "hint": "圈出题设中仍保持的条件。",
          "explanation": "若只从已有用户缓冲区取得且无其他事件，可以不进入。",
          "criterion": "若只从已有用户缓冲区取得且无其他事件，可以不进入。"
        },
        {
          "part_id": "why",
          "prompt": "第二次即使正确陷入，内核应该做什么？",
          "answer": "核对调用主体和队列权限，因无权读取而拒绝请求。",
          "hint": "画出执行顺序，检查缺少哪一环。",
          "explanation": "核对调用主体和队列权限，因无权读取而拒绝请求。",
          "criterion": "核对调用主体和队列权限，因无权读取而拒绝请求。"
        }
      ]
    }
  ]
}
```

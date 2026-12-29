---
course: 调度实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: transfer
title: 独立变式 · 选择时刻与就绪队列
kind: practice
layout: article
concepts: [选择时刻与就绪队列]
mode: assessment
assessment_kind: variant
prepared: true
changed_condition: 改变时间片边界的入队规则，保留同刻到达的情况。
first_step: 先独立作答，写下这次改变了什么。
objectives:
  - 从到达时刻、执行长度与调度规则画出比例时间轴，说明第一个分歧点。
sources:
  - [OSTEP 第 7 章，调度与指标](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf) 。数据与同刻入队约定为自拟，非历年真题。
---
先独立完成新任务。若要看提示，先留下自己的尝试。

```quiz
{
  "questions": [
    {
      "prompt": "P 在 0 到达、需 4，Q 在 2 到达、需 1。RR 取 q = 2。这次时间片用完的任务先回队，再加入同刻到达者。画出每次分配，指出相对原约定的第一处分歧，并算出 Q 的等待时间。",
      "answer": "P 0–2，P 2–4，Q 4–5。t = 2 时 P 先回队，原约定会选 Q。Q 等待 4 − 2 = 2。",
      "hint": "在 t = 2 的队列里按新约定逐个放入任务。",
      "criterion": "解释同刻事件顺序、首个分歧和 Q 的等待。连续两段 P 可合画，但须标出边界。",
      "explanation": "解释同刻事件顺序、首个分歧和 Q 的等待。连续两段 P 可合画，但须标出边界。",
      "id": "Q1"
    }
  ]
}
```

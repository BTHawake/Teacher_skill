---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: variant-01
title: 变式 · 控制权交给谁
kind: practice
layout: article
prepared: true
concepts: [夺回控制权]
mode: assessment
assessment_kind: variant
changed_condition: 定时器改成网络设备中断
objectives:
  - 把判断依据迁移到变化后的条件。
sources:
  - [OSTEP 1.10 第 6 章，第 8–11 页](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---


```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "机器取消了周期时钟，但网卡收到数据后可产生可响应的中断。服务器空闲时可能长时间没有数据。",
      "parts": [
        {
          "part_id": "fact",
          "prompt": "数据到达后发生什么变化？",
          "answer": "若中断被接受，内核的网卡处理程序获得执行机会。",
          "hint": "圈出题设中仍保持的条件。",
          "explanation": "若中断被接受，内核的网卡处理程序获得执行机会。",
          "criterion": "若中断被接受，内核的网卡处理程序获得执行机会。"
        },
        {
          "part_id": "why",
          "prompt": "能靠它保证每个进程最多等待 5 ms 吗？",
          "answer": "不能。网络流量没有到达上界保证，后续调度策略也未给出。",
          "hint": "画出执行顺序，检查缺少哪一环。",
          "explanation": "不能。网络流量没有到达上界保证，后续调度策略也未给出。",
          "criterion": "不能。网络流量没有到达上界保证，后续调度策略也未给出。"
        }
      ]
    }
  ]
}
```

---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: practice-control
title: 限定条件练习 · 谁能获得执行机会？
kind: practice
layout: article
prepared: true
concepts: [夺回控制权]
mode: learning
assessment_kind: practice
objectives:
  - 分别判断事件入口和调度结果。
sources:
  - [OSTEP 1.10 第 6 章，第 8–11 页](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---


```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "单核上 A 执行纯运算，外部时钟请求被持续屏蔽，且无其他接管路径。提高 B 的优先级会立刻改变谁在执行吗？",
      "answer": "B",
      "hint": "比较程序要在何处执行？",
      "explanation": "CPU 没有执行调度代码的机会，提高数值本身无法引发切换。",
      "criterion": "CPU 没有执行调度代码的机会，提高数值本身无法引发切换。",
      "type": "choice",
      "options": [
        "会",
        "不会"
      ]
    },
    {
      "id": "Q2",
      "prompt": "现在只把一项条件换成 A 主动请求一次系统服务。",
      "parts": [
        {
          "part_id": "entry",
          "prompt": "哪段代码获得了运行机会？",
          "answer": "内核的系统调用处理代码。",
          "hint": "沿着入口看执行位置。",
          "explanation": "指出内核通过受控入口得到控制。",
          "criterion": "指出内核通过受控入口得到控制。"
        },
        {
          "part_id": "outcome",
          "prompt": "是否保证下一次运行 B？为什么？",
          "answer": "不能。可能不调度，也可能继续选择 A。",
          "hint": "检查是否给出了调度触发条件。",
          "explanation": "指出缺少触发条件或最终选择依据。",
          "criterion": "指出缺少触发条件或最终选择依据。"
        }
      ]
    }
  ]
}
```

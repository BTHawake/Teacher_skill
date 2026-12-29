---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: reteach-01
title: 补讲 · 先找到比较优先级的那一刻
kind: reteach
layout: article
prepared: true
concepts: [夺回控制权]
mode: learning
assessment_kind: practice
objectives:
  - 画出发生调度之前必要的内核入口。
sources:
  - [OSTEP 1.10 第 6 章，第 8–11 页](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---
## 给调度器留出一格时间

把一颗核心的一段时间画成三个空格。第一格 A 在做加法，第三格你希望 B 开始运行。请先别填 B，把第二格留给做选择的那段代码。

| 条件 | 第一格 | 第二格 | 第三格 |
|---|---|---|---|
| 无事件、无请求、无异常 | A 加一 | A 跳回 | A 加一 |
| 时钟被响应且策略决定切换 | A 加一 | 内核处理并选择 B | B 运行 |

只改优先级，第一行的第二格依然是跳转。若时钟到达后策略允许 A 继续，第二行第三格同样可能填 A。自己写一个这样的例子。

```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "A 在时间片内被时钟打断，调度策略仍选择 A。进入内核和切换进程分别发生了吗？",
      "answer": "进了内核，未切进程。",
      "hint": "分别查看第二格和第三格。",
      "explanation": "内核处理已发生，恢复 A 表明没有改选别人。",
      "criterion": "内核处理已发生，恢复 A 表明没有改选别人。"
    }
  ]
}
```

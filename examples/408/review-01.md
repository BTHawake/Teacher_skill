---
course: 操作系统
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: review-01
title: 间隔复习 · 靠自愿交还够吗？
kind: review
layout: article
prepared: true
concepts: [夺回控制权]
mode: assessment
assessment_kind: review
objectives:
  - 辨认主动请求与强制接管的差别。
sources:
  - [OSTEP 1.10 第 6 章，第 8–11 页](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf)
  - 408 训练用自拟题。采用本页给出的简化模型，未对照指定考研教材版本或历年真题。
---


```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "某单核系统只在任务主动让出时重新调度。引入一个永不让出的压缩任务，它不出错，也没有其他入口。能保证后台同步任务继续运行吗？解释并给一个改造条件。",
      "answer": "不能。压缩任务不让出，调度代码没有执行机会。可增加用户态不能关闭且可被响应的定时中断并配置抢占策略。",
      "hint": "先找谁负责触发选择。",
      "explanation": "需说明失去执行机会的因果，并给出接管及重新调度条件。",
      "criterion": "需说明失去执行机会的因果，并给出接管及重新调度条件。"
    }
  ]
}
```

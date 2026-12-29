---
course: 调度实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: lesson
title: 短任务后来，谁先用处理器？
kind: lesson
layout: deck
concepts: [选择时刻与就绪队列]
mode: assessment
assessment_kind: first
first_step: 把处理器想成唯一一台打印机，先猜长任务排在最前会发生什么。
objectives:
  - 从到达时刻、执行长度与调度规则画出比例时间轴，说明第一个分歧点。
sources:
  - [OSTEP 第 7 章，调度与指标](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf) 。数据与同刻入队约定为自拟，非历年真题。
---
## 一台打印机，三份作业

想象只有一台打印机。A 需要 6 分钟，B 要 2 分钟，C 要 1 分钟。三人同时来，按 A、B、C 排好。打印时没人能插队。

```predict
{
  "prompt": "想让三个人平均少等一会儿，有必要改变顺序吗？",
  "options": [
    "没有，反正都要 9 分钟",
    "有，先做短作业能让更少的人陪着等"
  ],
  "answer": "B",
  "feedback": [
    "全部做完的时刻相同，但 B 要等 A 的 6 分钟，C 还要多等 B 的 2 分钟。",
    "先想想把 A 挪到最后，B 和 C 各自能省下多少等待。"
  ]
}
```
## 从打印机到处理器

现在把打印机换成一个处理器核心，任务用完所需的 CPU 时间就结束。**调度器**负责从已经到达、还没完成、能运行的任务里选一个。排队等着的任务放在就绪队列。本课忽略切换开销，不考虑中途等待设备。

完成时刻减到达时刻叫周转时间。扣掉真正占用处理器的时间，余下的是等待时间。第一次开始减到达是首次响应时间，若中途被打断，它就可能小于总等待时间。

图中横条越长，占用时间越久。对照 A、B、C 同时到达的两种排法。

```gantt
{
  "title": "先来先服务 FCFS · 同时到达按给定顺序",
  "segments": [
    {
      "label": "A",
      "duration": 6
    },
    {
      "label": "B",
      "duration": 2
    },
    {
      "label": "C",
      "duration": 1
    }
  ]
}
```
A、B、C 各等 0、6、8，平均为 14/3。长任务挡住许多短任务，使它们一起长时间等待，这是护航效应的一个简化例子。

```gantt
{
  "title": "非抢占短作业优先 SJF · 每次空出来才选",
  "segments": [
    {
      "label": "C",
      "duration": 1
    },
    {
      "label": "B",
      "duration": 2
    },
    {
      "label": "A",
      "duration": 6
    }
  ]
}
```
按 A、B、C 的顺序分别等 3、1、0，平均为 4/3。C 先完成，A 反而更晚开始。优化平均值不保证每人都更快。

## 为什么要说“同时到达”？

若两件相邻作业耗时分别是 6 和 2，而且都在等，先短后长就把第二件额外的等待从 6 减为 2。后面的作业仍从相同的时刻开始。不断交换相邻的逆序对，直到按耗时从小到大排列。

所以在单核、全部同时可用、执行长度已知、无切换成本和阻塞的模型里，非抢占 SJF 可使平均等待时间最短。若短任务尚未到达，交换后让它立刻执行就不合法。

## 正在运行的任务会被打断吗？

改成 A 在 0 到达，B 在 1 到达，C 在 3 到达，耗时仍是 6、2、1。非抢占意味着一旦开工就做到结束。SRTF 则在新任务到达时也比较**剩余**耗时。先猜两条时间轴在哪一刻分开。

```experiment
{
  "title": "切换调度规则",
  "cases": [
    {
      "label": "非抢占 SJF",
      "result": "B 要等到 t = 7 才开始。",
      "why": "t = 0 只能选 A。到 t = 6，C 比 B 短，先做 C。",
      "segments": [
        {
          "label": "A",
          "duration": 6
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "B",
          "duration": 2
        }
      ]
    },
    {
      "label": "抢占式 SRTF",
      "result": "第一次分歧在 t = 1。",
      "why": "A 剩 5，B 只需 2，于是换 B。t = 3 时 B 完成，C 到达，C 比 A 剩下的 5 更短。",
      "segments": [
        {
          "label": "A",
          "duration": 1
        },
        {
          "label": "B",
          "duration": 2
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 5
        }
      ]
    }
  ]
}
```
## 如果每人轮流用一会儿呢？

轮转 RR 每次给队首最多 q 个单位的时间，q 叫时间片。时间用完还没结束，就回到队尾。本课约定同刻新到达者先入队，未完成者再回队尾。沿用 A、B、C 在 0、1、3 到达的题设。

把 q 拖到 2，先在纸上写出 t = 4 的队首。再改成 3，观察 C 和 A 谁先进入队尾。

```experiment
{
  "title": "时间片 q · 每格分界代表一次分配",
  "cases": [
    {
      "label": "q = 1",
      "result": "A、B、C 分别等待 3、1、1。平均等待 5/3。",
      "why": "t = 1 时 B 先入队，A 排到 B 后面。最后只剩 A，多次连续获得时间片。",
      "segments": [
        {
          "label": "A",
          "duration": 1
        },
        {
          "label": "B",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 1
        },
        {
          "label": "B",
          "duration": 1
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 1
        }
      ]
    },
    {
      "label": "q = 2",
      "result": "A、B、C 分别等待 3、1、3。平均等待 7/3。",
      "why": "t = 2 时 B 已经在等。到 t = 4 时，A 排在 C 前面，因为 A 在 t = 2 就已重新入队。",
      "segments": [
        {
          "label": "A",
          "duration": 2
        },
        {
          "label": "B",
          "duration": 2
        },
        {
          "label": "A",
          "duration": 2
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 2
        }
      ]
    },
    {
      "label": "q = 3",
      "result": "A、B、C 分别等待 3、2、2。平均等待 7/3。",
      "why": "t = 3 时队里已有 B。先放入刚到的 C，再把 A 放回队尾。",
      "segments": [
        {
          "label": "A",
          "duration": 3
        },
        {
          "label": "B",
          "duration": 2
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 3
        }
      ]
    },
    {
      "label": "q = 4",
      "result": "A、B、C 分别等待 3、3、3。平均等待 9/3。",
      "why": "B 和 C 在 A 第一个时间片内都已到达，要按各自的到达顺序排队。",
      "segments": [
        {
          "label": "A",
          "duration": 4
        },
        {
          "label": "B",
          "duration": 2
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 2
        }
      ]
    },
    {
      "label": "q = 5",
      "result": "A、B、C 分别等待 3、4、4。平均等待 11/3。",
      "why": "A 剩 1 个时间单位时让出 CPU。C 只需要 1，也得先等 B 完成。",
      "segments": [
        {
          "label": "A",
          "duration": 5
        },
        {
          "label": "B",
          "duration": 2
        },
        {
          "label": "C",
          "duration": 1
        },
        {
          "label": "A",
          "duration": 1
        }
      ]
    },
    {
      "label": "q = 6",
      "result": "A、B、C 分别等待 0、5、5。平均等待 10/3。",
      "why": "A 首轮就做完，随后按到达顺序执行 B 和 C。这组数据中的顺序与先来先服务相同。",
      "segments": [
        {
          "label": "A",
          "duration": 6
        },
        {
          "label": "B",
          "duration": 2
        },
        {
          "label": "C",
          "duration": 1
        }
      ]
    }
  ]
}
```
时间片到期不保证切换到别人。例如只有 X 需要 5 个单位，q = 2。在 t = 2 和 4，队里没有别的任务，X 仍会继续运行。它连续用了三个时间片，等待时间仍是 0。

当每个任务都能在一个时间片内完成，按到达顺序入队的 RR 就会得到先来先服务的顺序。现实中频繁切换可能有成本，不能从这里推出 q 越小越好。

## 换你来做

```quiz
{
  "questions": [
    {
      "prompt": "全新数据。单核，X 在 0 到达、需 5，Y 在 2 到达、需 2，Z 在 4 到达、需 1。同刻新到达先入队。沿用本课其余约定。",
      "parts": [
        {
          "prompt": "非抢占 SJF 按什么顺序执行？写出区间。",
          "answer": "X 0–5，Z 5–6，Y 6–8。",
          "hint": "第一次可以重新选择是什么时候？",
          "criterion": "必须等 X 结束，之后两者均可用，Z 更短。",
          "explanation": "必须等 X 结束，之后两者均可用，Z 更短。",
          "part_id": "p1"
        },
        {
          "prompt": "SRTF 与上一问第一次在哪一刻分歧？为什么？",
          "answer": "t = 2。X 剩 3，Y 只需 2，Y 抢占。",
          "hint": "比较剩余时间。",
          "criterion": "指出首个分歧时刻和对应的两个剩余量。",
          "explanation": "指出首个分歧时刻和对应的两个剩余量。",
          "part_id": "p2"
        },
        {
          "prompt": "RR 取 q = 2，按时间片写出完整区间。",
          "answer": "X 0–2，Y 2–4，X 4–6，Z 6–7，X 7–8。",
          "hint": "t = 4 前队列里已经有谁？",
          "criterion": "同时到达按题设入队。t = 4 时 X 已在等，Z 排其后。",
          "explanation": "同时到达按题设入队。t = 4 时 X 已在等，Z 排其后。",
          "part_id": "p3"
        },
        {
          "prompt": "上一问中 X 等了多久？用两种方式核验。",
          "answer": "8 − 0 − 5 = 3。另算 2–4 和 6–7 共等 3。",
          "hint": "把 X 不在处理器上的间隔圈起来。",
          "criterion": "能从周转时间和等待区间各算一次。",
          "explanation": "能从周转时间和等待区间各算一次。",
          "part_id": "p4"
        },
        {
          "prompt": "若只留下 X，q 不变，t = 2 后是谁运行？",
          "answer": "仍是 X。它是此刻唯一可运行的任务。",
          "hint": "列出可运行的其他任务。",
          "criterion": "区分时间片用完和切换到另一个任务。",
          "explanation": "区分时间片用完和切换到另一个任务。",
          "part_id": "p5"
        }
      ],
      "id": "Q1"
    }
  ]
}
```

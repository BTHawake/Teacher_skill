---
course: 内存实验室
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: first
title: 独立重测 · 缓存日志
kind: practice
layout: article
concepts: [页面置换与缺页]
mode: assessment
assessment_kind: first
objectives:
  - 给定页框数与访问串，能定位四种策略第一次分歧，核算缺页并判断增加页框的影响。
sources:
  - 本课为自拟示范与练习，未对照指定教材版本或历年真题。
---
## 请用新日志解释选择

```quiz
{
  "questions": [
    {
      "id": "Q1",
      "prompt": "两个空框依次收到请求 K、L、K、M、L。再用三个空框处理相同请求。",
      "parts": [
        {
          "part_id": "1",
          "prompt": "两框下，请求 M 时 FIFO、LRU、OPT 分别换出谁？最后一次 L 在各策略下是否命中？",
          "answer": "FIFO 换 K，LRU 换 L，OPT 换 K。最后仅 LRU 缺页。",
          "hint": "分别标出装入时刻、上次访问与后续访问。",
          "criterion": "逐一给出装入、最近使用、未来访问三条依据。",
          "explanation": "逐一给出装入、最近使用、未来访问三条依据。"
        },
        {
          "part_id": "2",
          "prompt": "两框按本课 Clock 规则，请求 M 后框内容、访问位、指针是什么？",
          "answer": "刚装完 L 时指向第一框，命中 K 不移动指针。两位都为 1，依次清零后换掉 K。框为 M、L，位为 1、0，指向第二框。",
          "hint": "注意命中是否推进指针。",
          "criterion": "写出扫描、清零及下一位置。",
          "explanation": "写出扫描、清零及下一位置。"
        },
        {
          "part_id": "3",
          "prompt": "这串请求下 FIFO 两框和三框各缺几次？有人说多给一框总会更好，如何评价？",
          "answer": "两框和三框都只在 K、L、M 首次出现时缺页，共三次。此例持平，不能保证严格减少。FIFO 还可能因命中不刷新队列而破坏驻留集包含关系，整串缺页数甚至增加。",
          "hint": "把命中与缺页标在每个请求旁，比较两行。",
          "criterion": "先核算整串，再区分持平、减少与可能的异常。",
          "explanation": "先核算整串，再区分持平、减少与可能的异常。"
        }
      ]
    }
  ]
}
```

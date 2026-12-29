---
course: 英语沟通
unit: 1
unit_id: U1
lesson_id: U1-L01
artifact_id: lesson
title: 让对方一看就知道该怎么回复
kind: lesson
layout: deck
concepts: [请求的语境]
mode: assessment
assessment_kind: first
first_step: 先读两条消息，想一想收件人下一步能做什么。
objectives:
  - 写出对象、动作、期限清楚，语气与场合匹配的短请求。
sources:
  - 情境、材料、示范和练习均为本课自拟。
---
## 收到这条消息，你能马上动手吗？

你要在下午三点开会，希望同伴在一点前核对报告第 2 页的日期。下面两句都能表示请求。

```predict
{
  "prompt": "只收到这一句时，哪一句需要的追问更少？",
  "options": [
    "Could you check it soon?",
    "Could you check the dates on page 2 of the report by 1 p.m. today?"
  ],
  "answer": "B",
  "feedback": [
    "it 指什么？soon 到底有多早？礼貌并没有填上信息缺口。",
    "check 指动作，dates 和 page 2 缩小范围，by 给出最迟时间。"
  ]
}
```
## 只换一个词，时间关系变了

把 by 读成“最迟到”。把 at 读成“在这个时间点”。两句都可能自然，区别在于你需要哪一种承诺。

```experiment
{
  "title": "切换时间介词",
  "cases": [
    {
      "label": "by",
      "result": "Could you call me by 2 p.m.?",
      "why": "一点半打来也可以。你关心最迟什么时候接到电话。"
    },
    {
      "label": "at",
      "result": "Could you call me at 2 p.m.?",
      "why": "你约的是两点这个时间点。一点半对方可能还没空。"
    }
  ]
}
```
## 同一句请求，换个关系

同伴已答应帮忙，可以说 “Can you check the dates on page 2 by 1 today?” 当上下文已说明下午，这里可以省掉 p.m.。

给不熟悉的同事写信，可以加一句缘由并留出协商空间。“Could you check the dates on page 2 by 1 p.m. today? We meet at 3. Please let me know if that’s too soon.”

只把 Can 换成 Could 通常让语气更委婉，但没有解决期限太紧的问题。决定补什么，先看收件人已经知道什么。

## 先改半句

朋友说 “I can send the map at six or earlier.” 你只想确认最迟六点拿到，试着用一个介词复述。

::: hint 对照
“Great, so I’ll have the map by six.” 这里不需要对方恰好六点按发送键。
:::

## 换你来做

```quiz
{
  "questions": [
    {
      "prompt": "给合作过但不熟悉的同事写一到两句英文，请他最迟在本周五中午前发来最新版预算表。补一句期限不合适时他能怎么回复。",
      "answer": "Could you send me the latest budget spreadsheet by noon this Friday? If that’s too soon, please suggest another time.",
      "hint": "先列出文件版本、动作、最迟时间、协商方式。",
      "criterion": "四项信息完整，语气与关系相称。可用其他清楚自然的表达，不要求固定句型。",
      "explanation": "四项信息完整，语气与关系相称。可用其他清楚自然的表达，不要求固定句型。",
      "id": "Q1"
    }
  ]
}
```

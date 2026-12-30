#!/usr/bin/env python3
"""Lint lesson Markdown. Structural checks only. No model calls, no writes."""
import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

if __package__:
    from . import lesson_html as lesson
else:
    import lesson_html as lesson


def missing(value: Any) -> bool:
    return value is None or not str(value).strip()


def check_questions(quiz: Dict[str, Any], errors: List[str], notes: List[str]) -> None:
    seen = set()
    prompts = set()
    for pos, q in enumerate(quiz.get("questions", []), 1):
        label = "第 %d 题" % pos
        if not isinstance(q, dict):
            errors.append(label + "需要一个题目对象")
            continue
        qid = str(q.get("id") or "Q%d" % pos)
        if qid in seen:
            errors.append(label + "的 id 重复：" + qid)
        seen.add(qid)
        for key in ("prompt", "answer", "explanation"):
            if missing(q.get(key)):
                errors.append(label + "缺少 " + key)
        prompt = str(q.get("prompt", "")).strip()
        if prompt in prompts:
            notes.append(label + "和前面的题同题干，请检查是否重复")
        prompts.add(prompt)
        if missing(q.get("hint")):
            notes.append(label + "可增加一条不泄露结果的 hint")
        kind = q.get("type", "text")
        if kind not in ("choice", "text"):
            errors.append(label + "只支持 choice 或 text")
        if kind != "choice":
            continue
        options = q.get("options")
        if not isinstance(options, list) or not 2 <= len(options) <= 26:
            errors.append(label + "需要 2–26 个选项")
            continue
        values = set()
        for j, item in enumerate(options):
            default = chr(65 + j)
            value = str(item.get("value") or default) if isinstance(item, dict) else default
            if missing(item) or value in values:
                errors.append(label + "存在空选项或提交值重复")
            values.add(value)
        if str(q.get("answer")) not in values:
            errors.append(label + "答案和选项提交值不匹配")


def inspect_lesson(raw: str):
    errors: List[str] = []
    notes: List[str] = []
    meta, body = lesson.parse_frontmatter(raw)
    for key in ("title", "course", "unit"):
        if missing(meta.get(key)):
            errors.append("缺少 " + key)
    if 'first_step' in meta and (not isinstance(meta['first_step'], str) or missing(meta['first_step'])):
        errors.append('first_step 需要一句给学生的导览')
    renderer = lesson.MarkdownRenderer()
    try:
        content, headings = renderer.render(lesson.strip_leading_h1(body))
    except ValueError as exc:
        return errors + [str(exc)], notes, meta, "", [], None
    if renderer.quiz_error:
        errors.append("quiz 解析失败：" + renderer.quiz_error)
    if 'class="quiz-error"' in content and not renderer.quiz_error:
        errors.append("随堂组件解析失败，见上方警告")
    quiz = renderer.quiz or {}
    try:
        parts = lesson.assessment.flatten(quiz.get('questions', []))
        check_questions({'questions':parts}, errors, notes)
        for q in quiz.get('questions', []):
            if 'parts' in q and missing(q.get('prompt')):
                errors.append('分问题缺少总题干')
    except (ValueError, AttributeError, TypeError) as exc:
        errors.append('题卡无效 ' + str(exc))
        if all(isinstance(q, dict) and 'parts' not in q for q in quiz.get('questions', [])):
            check_questions(quiz, errors, notes)
    count = len(quiz.get("questions", []))
    kind = meta.get("kind", "lesson")
    if not count:
        errors.append("没有有效 quiz，学生无法交卷")
    if kind == "lesson" and meta.get("layout", "deck") == "deck":
        if not lesson.as_list(meta.get("objectives")):
            notes.append("补一个可以用新题核验的学习目标")
        if not any(h["level"] == 2 for h in headings):
            errors.append("分步课件需要 ## 标题")
        if 'class="predict"' not in content and not meta.get("first_step"):
            notes.append("检查开场是否有可尝试的任务，可在 first_step 写出具体动作")
        if not lesson.as_list(meta.get("sources")):
            notes.append("使用外部材料时注明出处，自拟内容标明为自拟")
    depth = meta.get('depth')
    if depth in ('trace','derive','compare'):
        if depth in ('trace','derive') and not any(x in content for x in
                ('class="walk"', 'class="experiment paging"')):
            errors.append("本课已声明逐步推演，需提供 walkthrough 或 paging")
        if depth == 'compare' and not any(x in content for x in ('<table', 'class="experiment')):
            errors.append("对照课需提供可比较的材料表或情境实验")
        if not lesson.as_list(meta.get("objectives")) or not lesson.as_list(meta.get("sources")):
            errors.append("请写明本课目标及材料范围")
        if 'class="predict"' not in content and missing(meta.get('first_step')):
            errors.append("请给读者一次明确的预测或试做")
        for parent in quiz.get("questions", []):
            items = parent.get('parts',[parent]) if isinstance(parent,dict) else []
            if not isinstance(items,list) or any(not isinstance(p,dict) or missing(p.get("criterion")) for p in items):
                errors.append("逐问明确独立任务的判据")
                break
    elif depth is not None and depth not in ('standard', 'free'):
        notes.append('未识别的 depth，沿用基础检查')
    return errors, notes, meta, content, headings, renderer.quiz


def check(raw: str) -> Tuple[List[str], List[str]]:
    return inspect_lesson(raw)[:2]


def main() -> int:
    parser = argparse.ArgumentParser(description="检查课件结构和可答题性")
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        errors, notes = check(args.source.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    for error in errors:
        print("错误 | " + error)
    for note in notes:
        print("提示 | " + note)
    print("结构检查 %d 个错误，%d 个提示。请另行核对推理、反馈和迁移题。" % (len(errors), len(notes)))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())

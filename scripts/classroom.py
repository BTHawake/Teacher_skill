"""Small, data-only lesson interactions. Generated pages need no runtime files."""
import html
import json
from pathlib import Path
from typing import Any, Dict, List

UI = Path(__file__).with_name("ui")
CSS = (UI / "classroom.css").read_text(encoding="utf-8")
JS = (UI / "classroom.js").read_text(encoding="utf-8")


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("%s 需要非空文本" % name)
    return html.escape(value.strip())


def _items(data: Dict[str, Any], key: str, minimum: int = 2) -> List[Any]:
    value = data.get(key)
    if not isinstance(value, list) or len(value) < minimum:
        raise ValueError("%s 至少需要 %d 项" % (key, minimum))
    return value


def _predict(data: Dict[str, Any]) -> str:
    prompt = _text(data.get("prompt"), "prompt")
    options = _items(data, "options")
    feedback = _items(data, "feedback")
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(options)]
    answer = data.get("answer")
    if len(options) > 26 or answer not in list(letters) or len(feedback) != len(options):
        raise ValueError("每个选项需配一条反馈，answer 应是对应的大写字母")
    parts = []
    for i, letter in enumerate(letters):
        parts.append(
            '<button type="button" class="pick" aria-pressed="false" '
            'data-right="%d" data-note="%s"><b>%s</b><span>%s</span></button>'
            % (letter == answer, _text(feedback[i], "feedback"), letter, _text(options[i], "option"))
        )
    return (
        '<div class="predict"><div class="lab-label">先猜一猜</div>'
        '<p class="challenge">%s</p><div class="picks">%s</div>'
        '<div class="pick-result" role="status" aria-live="polite"></div></div>'
        % (prompt, "".join(parts))
    )


def _walk(data: Dict[str, Any]) -> str:
    title = _text(data.get("title"), "title")
    steps = _items(data, "steps")
    columns = data.get("columns", [])
    if not isinstance(columns, list):
        raise ValueError("columns 应为数组")
    panels = []
    for i, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            raise ValueError("steps 中的每一步应为对象")
        values = step.get("values", [])
        if not isinstance(values, list) or len(values) != len(columns):
            raise ValueError("第 %d 步的 values 与 columns 数量不符" % i)
        focus = step.get("focus", 0)
        if type(focus) is not int or not 0 <= focus <= len(columns):
            raise ValueError("focus 从 1 开始，0 表示不突出任何一列")
        cells = []
        for j, (label, val) in enumerate(zip(columns, values), 1):
            cells.append(
                '<div class="tile%s"><small>%s</small><strong>%s</strong></div>'
                % (" focus" if j == focus else "", _text(label, "column"), _text(val, "value"))
            )
        panels.append(
            '<section class="walk-panel"><div class="calc">%s</div>%s<p>%s</p></section>'
            % (_text(step.get("line"), "line"),
               '<div class="tiles">%s</div>' % "".join(cells) if cells else "",
               _text(step.get("why"), "why"))
        )
    return (
        '<div class="walk"><div class="lab-label">%s</div>'
        '<div class="walk-live" aria-live="polite" aria-atomic="true">%s</div>'
        '<div class="walk-nav"><button type="button" class="btn walk-back">上一步推演</button>'
        '<span class="walk-position"></span><button type="button" class="btn walk-more">继续推演</button></div></div>'
        % (title, "".join(panels))
    )


def render_block(kind: str, raw: str) -> str:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("需要一个 JSON 对象")
    return {"predict": _predict, "walkthrough": _walk}[kind](data)


ASK = """
<dialog id="ask-box" aria-labelledby="ask-title">
  <form method="dialog"><button class="btn" aria-label="关闭">关闭</button></form>
  <h2 id="ask-title">问老师</h2>
  <p>已带上当前步骤。补上你的想法，复制到原对话里提问。</p>
  <textarea rows="6" aria-label="发给老师的问题"></textarea>
  <button type="button" class="btn btn-primary" id="ask-copy">复制问题</button>
  <span role="status"></span>
</dialog>
"""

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


def _gantt(data, palette=None):
    """Use fractional grid tracks, so only the complete axis scales on narrow screens."""
    title = _text(data.get('title'), 'title')
    start = data.get('start', 0)
    steps = _items(data, 'segments', 1)
    if len(steps) > 64 or type(start) is not int or abs(start) > 100000:
        raise ValueError('时间轴支持 1–64 段，start 须为绝对值不超过 100000 的整数')
    clock = start
    palette = {} if palette is None else palette
    tracks, cells, legend = [], [], []
    for step in steps:
        if not isinstance(step, dict):
            raise ValueError('segments 每一段须为对象')
        label = _text(step.get('label'), 'label')
        duration = step.get('duration')
        if type(duration) is not int or not 1 <= duration <= 10000:
            raise ValueError('duration 需要 1–10000 的整数')
        tone = palette.setdefault(label, (ord(label)-65) % 6 if len(label)==1 and 'A'<=label<='Z' else len(palette) % 6)
        end = clock + duration
        tracks.append(duration)
        cells.append(f'<span class="band tone-{tone}"><i>{clock}</i><b>{label}</b></span>')
        legend.append(f'<li><span class="dot tone-{tone}"></span>{label}　{clock}–{end}</li>')
        clock = end
    width = max(140, (clock-start)*52//min(tracks))
    sizes = ' '.join(f'{x}fr' for x in tracks)
    return (f'<figure class="gantt"><figcaption>{title}</figcaption>'
            f'<div class="time-scroll" tabindex="0" role="region" aria-label="{title}，可左右滚动">'
            f'<div class="time-track" aria-hidden="true" style="min-width:{width}px;grid-template-columns:{sizes}">'
            + ''.join(cells) + f'<i class="end-tick">{clock}</i></div></div>'
            + '<ul class="time-key">' + ''.join(legend) + '</ul></figure>')


def _grid(pair):
    if (not isinstance(pair, list) or len(pair) != 2
            or any(type(n) is not int or not 1 <= n <= 12 for n in pair)):
        raise ValueError('grid 需要两个 1–12 的整数，依次表示列数与行数')
    x, y = pair
    return (f'<div class="area-grid" role="img" aria-label="{x} 列 {y} 行，共 {x*y} 格" '
            f'style="width:min(100%,{x*28}px);grid-template-columns:repeat({x},1fr)">'
            + '<i></i>'*(x*y) + '</div>')


def _experiment(data):
    title = _text(data.get('title'), 'title')
    cases = _items(data, 'cases')
    if len(cases) > 24:
        raise ValueError('cases 最多支持 24 组')
    panels, seen, palette = [], set(), {}
    for item in cases:
        if not isinstance(item, dict):
            raise ValueError('cases 每一项须为对象')
        label = _text(item.get('label'), 'label')
        if label in seen:
            raise ValueError('请为每组条件设置不同的 label')
        seen.add(label)
        visual = _grid(item['grid']) if 'grid' in item else ''
        if 'segments' in item:
            visual += _gantt(dict(item, title=item.get('axis','时间')), palette)
        result = _text(item.get('result'), 'result')
        why = _text(item.get('why'), 'why')
        panels.append(f'<div class="case-panel" data-label="{label}"><strong>{label}</strong>{visual}'
                      f'<p class="case-result">{result}</p><p>{why}</p></div>')
    return (f'<div class="experiment"><div class="lab-label">{title}</div>'
            '<div class="case-tools" hidden><button class="btn case-prev" type="button" aria-label="上一组">←</button>'
            f'<input aria-label="{title}" min="0" max="{len(panels)-1}" value="0" step="1" type="range">'
            '<button class="btn case-next" type="button" aria-label="下一组">→</button></div>'
            '<div aria-live="polite" aria-atomic="true">' + ''.join(panels) + '</div></div>')


BLOCKS = {'predict': _predict, 'walkthrough': _walk, 'experiment': _experiment, 'gantt': _gantt}


def render_block(kind: str, raw: str) -> str:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("需要一个 JSON 对象")
    return BLOCKS[kind](data)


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

"""Exact offline traces for the four page-replacement policies in the 408 example."""
import math

POLICIES = ("FIFO", "LRU", "OPT", "Clock")


def trace(refs, frames, policy):
    if (type(frames) is not int or not 2 <= frames <= 6 or policy not in POLICIES or
            not isinstance(refs, list) or not 2 <= len(refs) <= 32 or
            any(type(v) is not int or not 0 <= v <= 99 for v in refs)):
        raise ValueError("paging 需要 2–6 个页框、2–32 个 0–99 的页号和有效策略")
    slots = [None]*frames
    bits = [0]*frames
    hand = misses = 0
    inserted, last = {}, {}
    rows = []
    for i, page in enumerate(refs):
        before = slots.copy()
        scanned = []
        hit = page in slots
        if hit:
            idx = slots.index(page)
            reason = dict(FIFO="入队次序不变", LRU="刷新最近访问时刻",
                          OPT="保留全部驻留页", Clock="访问位设为 1，指针不动")[policy]
        else:
            misses += 1
            if None in slots:
                idx = slots.index(None)
                reason = "有空框，直接装入"
            elif policy == "FIFO":
                idx = min(range(frames), key=lambda k:inserted[slots[k]])
                reason = f"页 {slots[idx]} 最早装入（第 {inserted[slots[idx]]+1} 步）"
            elif policy == "LRU":
                idx = min(range(frames), key=lambda k:last[slots[k]])
                reason = f"页 {slots[idx]} 最久未用（上次在第 {last[slots[idx]]+1} 步）"
            elif policy == "OPT":
                def future(v):
                    return refs.index(v,i+1) if v in refs[i+1:] else len(refs)
                idx = max(range(frames), key=lambda k:future(slots[k]))
                reason = "再用时刻 " + "、".join(f"{v}→{future(v)+1}" if future(v)<len(refs)
                                            else f"{v}→无" for v in slots)
            else:
                while bits[hand]:
                    scanned.append(slots[hand])
                    bits[hand] = 0
                    hand = (hand+1)%frames
                idx = hand
                reason = ("先清零页 " + "、".join(map(str,scanned)) + "；" if scanned else "") + "在访问位 0 处替换"
            slots[idx] = page
            inserted[page] = i
            hand = (idx+1)%frames
        bits[idx] = 1
        last[page] = i
        rows.append(dict(before=before, after=slots.copy(), bits=bits.copy(), index=idx,
                         hit=hit, hand=hand, reason=reason, misses=misses, scanned=scanned))
    return rows


def ring(row):
    # Numbered frames run clockwise, starting at twelve o'clock.
    count = len(row["after"])
    parts = ['<svg class="clock-ring" viewBox="0 0 144 144" aria-hidden="true">',
             '<circle cx="72" cy="72" r="49" fill="none" stroke="currentColor" stroke-dasharray="3 5"/>']
    for pos, page in enumerate(row["after"]):
        angle = math.tau * pos / count
        x, y = 72 + 49*math.sin(angle), 72 - 49*math.cos(angle)
        tone = "var(--warm)" if pos == row["hand"] else "var(--accent)"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="20" fill="var(--card)" stroke="{tone}" stroke-width="2"/>'
                     f'<text x="{x:.1f}" y="{y+4:.1f}" text-anchor="middle" fill="{tone}" font-size="12">'
                     f'{page if page is not None else "–"}/{row["bits"][pos]}</text>')
    parts.append(f'<path d="M72 72V52 M66 58L72 50L78 58" fill="none" stroke="var(--warm)" stroke-width="3" '
                 f'transform="rotate({row["hand"]*360/count} 72 72)"/></svg>')
    return "".join(parts)


def render(data):
    refs, frames = data.get("refs"), data.get("frames")
    runs = {p:trace(refs,frames,p) for p in POLICIES}
    panels = []
    for i,page in enumerate(refs):
        cells = []
        for policy, rows in runs.items():
            row = rows[i]
            old = row["before"][row["index"]]
            effect = "命中" if row["hit"] else ("缺页，装入空框" if old is None else f"缺页，换出 {old}")
            before = " · ".join("–" if v is None else str(v) for v in row["before"])
            after = "".join(f'<b class="{"chosen" if j==row["index"] else ""}">{v if v is not None else "–"}</b>'
                            for j,v in enumerate(row["after"]))
            extra = ""
            if policy == "Clock":
                extra = ring(row)+f'<small>访问位 {" ".join(map(str,row["bits"]))} · 下次从框 {row["hand"]+1} 扫描</small>'
            cells.append(f'<div class="policy"><header><strong>{policy}</strong><span>累计缺页 {row["misses"]}</span></header>'
                         f'<small>之前　{before}</small><div class="frames">{after}</div>'
                         f'<b>{effect}</b><p>{row["reason"]}</p>{extra}</div>')
        panels.append(f'<div class="case-panel" data-label="第 {i+1} 次访问，页 {page}">'
                      f'<p class="case-result">第 {i+1} / {len(refs)} 步　访问页 {page}</p>'
                      '<div class="ref-stream">'+"".join(f'<span class="{"chosen" if k==i else ""}">{v}</span>'
                                                        for k,v in enumerate(refs))+'</div>'
                      '<div class="policies">'+"".join(cells)+'</div></div>')
    return (f'<div class="experiment paging"><div class="lab-label">{frames} 个页框 · 四种策略同步推演</div>'
            '<small>橙色标出当前请求与访问后的目标框。环内为页号 / 访问位，从正上方顺时针编号。</small>'
            '<div class="case-tools" hidden><button class="btn case-prev" type="button" aria-label="上一步">←</button>'
            f'<input aria-label="访问步数" min="0" max="{len(refs)-1}" value="0" step="1" type="range">'
            '<button class="btn case-next" type="button" aria-label="下一步">→</button></div>'
            '<div aria-live="polite" aria-atomic="true">' + "".join(panels) + '</div></div>')

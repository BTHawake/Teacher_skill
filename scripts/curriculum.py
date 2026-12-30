"""Route, evidence boundaries, next action and course home."""
from __future__ import annotations

import copy
import html
from datetime import date
from pathlib import Path

if __package__:
    from . import followup
    from .state_store import digest, ident, normalize_state, SCHEMA
else:
    import followup
    from state_store import digest, ident, normalize_state, SCHEMA


def unit_id(value):
    s = str(value).strip()
    return ident('U' + str(int(s)) if s.isdigit() else s)


def route_units(route):
    rows = {}
    for pos, unit in enumerate(route.get('units', []), 1):
        row = dict(unit) if isinstance(unit, dict) else {'title': str(unit)}
        uid = unit_id(row.get('unit_id') or row.get('id') or pos)
        if uid in rows:
            raise ValueError('单元编号重复 ' + uid)
        row['title'] = row.get('title') or row.get('name') or uid
        rows[uid] = row
    total = route.get('total_units') or len(rows)
    if type(total) is not int or not len(rows) <= total <= 10000:
        raise ValueError('请核对路线计划数')
    for pos in range(1, total+1):
        if len(rows) == total:
            break
        uid = 'U%d' % pos
        rows.setdefault(uid, {'title':uid})
    return rows


def initialize(course, state, route=None):
    old = copy.deepcopy(state)
    state = normalize_state(state)
    reserved = {'workspace_id','course_id','sheets','grades','initial_concepts','requirements',
                'artifacts','materials','skipped','schema','legacy','reserves'}
    conflict = reserved.intersection(state)
    if conflict:
        raise ValueError('旧字段冲突，已停止 ' + ','.join(sorted(conflict)))
    if route is not None:
        if not isinstance(route, dict):
            raise ValueError('路线应为 JSON 对象')
        state['route'].update(route)
    units = route_units(state['route'])
    requirements = {}
    all_ids = set()
    for uid, u in units.items():
        req = u.get('required_concepts', [])
        if not isinstance(req, list):
            raise ValueError('required_concepts 应为列表')
        for cid in req:
            if ident(cid) in all_ids:
                raise ValueError('知识点标识需在课程中唯一 ' + cid)
            all_ids.add(cid)
        requirements[uid] = req.copy()
    if not units:
        for concept in state['mastery']['concepts'].values():
            if not isinstance(concept,dict):
                raise ValueError('旧概念损坏')
            if concept.get('unit'):
                uid = unit_id(concept['unit'])
                units[uid] = {'id':uid}
                requirements.setdefault(uid, [])
        state['route']['units'] = list(units.values())
    for cid, concept in state['mastery']['concepts'].items():
        if isinstance(concept,dict) and concept.get('unit') and cid not in all_ids:
            uid = unit_id(concept['unit'])
            if uid in requirements and not units[uid].get('required_concepts'):
                requirements[uid].append(cid)
    state['route']['total_units'] = len(units)
    state['meta']['name'] = course.name
    state.update(schema=SCHEMA, workspace_id=course.workspace_id,
                 course_id='course-' + digest([course.workspace_id,course.name])[:20],
                 sheets={}, grades={}, artifacts={}, requirements=requirements, materials={}, skipped=[])
    state['legacy'] = {k: old[k] for k in ('meta', 'mastery', 'progress') if k in old}
    for c in state['mastery']['concepts'].values():
        if not isinstance(c, dict):
            raise ValueError('旧概念格式无效')
        c.update(advance_ready=False, variant_passed=False, first_pass_at='', needs_evidence=True)
    state['initial_concepts'] = copy.deepcopy(state['mastery']['concepts'])
    return state


def material(record, root):
    """Keep source files in place. An explicit revision change invalidates prior reading."""
    item = dict(record)
    ident(item['id'])
    if not item.get('edition') or not isinstance(item.get('pages'), list):
        raise ValueError('资料需注明 edition 和 pages')
    if item.get('file'):
        path = (root / item['file']).resolve(strict=True)
        item['file'] = str(path.relative_to(root))
        import hashlib
        h = hashlib.sha256()
        with path.open('rb') as f:
            for block in iter(lambda:f.read(1048576), b''):
                h.update(block)
        item.update(fingerprint=h.hexdigest(), size=path.stat().st_size, modified=path.stat().st_mtime_ns)
    else:
        item['fingerprint'] = digest([item['edition'], item.get('locator'), item.get('toc')])
    for page in item['pages']:
        unit_id(page['unit'])
        if page.get('type') == 'exam' and not (page.get('year') and page.get('number')):
            raise ValueError('真题须有年份和题号')
        if not page.get('chapter') or not page.get('locator'):
            raise ValueError('缺少章节或页码定位')
        for k in ('rendered','read','verified','summary_only','conflict'):
            if type(page.setdefault(k, False)) is not bool:
                raise ValueError('资料证据标记必须是布尔值')
        if page['verified'] and (not page['read'] or page['summary_only'] or page['conflict']):
            raise ValueError('摘要、未读资料或版本冲突不能标为已核验')
    return item


def sources(course, state, uid):
    result = []
    for rec in state['materials'].values():
        stale = False
        if rec.get('file'):
            path = course.root / rec['file']
            stale = not path.is_file() or (path.stat().st_mtime_ns, path.stat().st_size) != (
                rec['modified'], rec['size'])
        for p in rec['pages']:
            if unit_id(p['unit']) != uid:
                continue
            scope = ('文件变化或缺失，需重读' if stale else '版本冲突' if p['conflict'] else
                     '仅摘要' if p['summary_only'] else '已核验' if p['verified'] else
                     '已阅读，未核验' if p['read'] else '已渲染，未阅读' if p['rendered'] else '未阅读')
            result.append(dict(id=rec['id'], edition=rec['edition'], chapter=p['chapter'],
                               locator=p['locator'], scope=scope, year=p.get('year'), number=p.get('number')))
    return result


def goal(state, uid, unit):
    explicit = str(unit.get("goal") or "").strip()
    if explicit and explicit != unit.get("title"):
        return explicit
    targets = state["requirements"].get(uid, [])
    if targets:
        return "用新任务独立验证" + "、".join(targets)
    return state["user"].get("learning_goal") or "备课时明确本单元的独立任务"


def completed(state):
    concepts = state['mastery']['concepts']
    return [u for u, req in state['requirements'].items() if req and
            all(concepts.get(c, {}).get('advance_ready') for c in req)]


def decision(state, today=None):
    records = state['mastery']['concepts']
    artifacts = list(state['artifacts'].values())
    done = completed(state)
    today = today or date.today().isoformat()
    rows = route_units(state['route'])

    def action(kind, uid='', targets=(), count=0, why='', missing=None, parent='', window=None):
        eligible = [a for a in artifacts if a['unit_id'] == uid
                    and set(targets).issubset(a['concepts'])]
        original = next((a for a in eligible if a['kind'] == 'lesson'), None)
        error = records.get(targets[0], {}).get('error_type') if targets else None
        matches = [a for a in eligible if a['purpose'] == kind and a.get('window') == window
                   and (not a.get('error_filter') or a['error_filter'] == error)
                   and (not count or a['count'] == count)
                   and (kind == 'lesson' or (
                       a['sheet'] not in state.get('used_sheets', [])
                       and (a.get('grade_context') == digest(state['grades']) or
                            (a.get('reserved') or a.get('prepared') and a['purpose'] in ('variant','practice','review','reteach')))))]
        match = matches[-1] if matches else None
        if match:
            count = match['count']
        fingerprint = [state['course_id'], kind, uid, targets, count, parent, state['grades'], missing, window, state.get('plan_revision',1)]
        return dict(action_id='a-' + digest(fingerprint)[:16], kind=kind, unit_id=uid,
                    target_concept_ids=list(targets), expected_count=count,
                    artifact_id=match['artifact_id'] if match else None,
                    href=match['filename'] if match else None,
                    original=original['filename'] if original else None,
                    source_revision=state['revision'], reason=why, missing=missing or [],
                    submission_id=parent or None, window=window)

    active = [(u, c, records.get(c, {})) for u in rows
              if u not in state['skipped'] for c in state['requirements'][u]]
    for u, c, r in active:
        if r.get('last_result') == 'missing':
            return action('missing', u, [c], len(r['missing']), '只补未答的小问', r['missing'], r['last_submission'])
        if r.get('last_result') == 'fail':
            if r.get('fail_count', 0) >= 3:
                return action('prerequisite', u, [c], 1, '连续三次同类错误，换表征并回查先修')
            return action('reteach', u, [c], 1, '换一个例子说明第一处分歧，再测先修')
        if r.get('last_result') == 'partial':
            return action('practice', u, [c], 2, '用两道短题分别检查依据和适用条件')
        if r.get('last_result') == 'assisted' and not r.get('advance_ready'):
            return action('variant' if r.get('first_pass_at') else 'first', u, [c], 1, '换新题无提示重测')
    slots = followup.opportunities(state)
    for slot in slots:
        if slot['status']=='到期' and slot['unit'] not in state['skipped']:
            window = slot['window']
            return action('review', slot['unit'], [slot['target']], 1,
                          followup.NAMES[window]+'，用新材料独立作答', window=window)
    # A calendar date can roll over minutes after a pass. Do not pre-empt a
    # reserved first-day independent check with an ordinary review of the same skill.
    waiting = {s['target'] for s in slots if s['window']=='day1' and s['status']=='未到期'}
    for u, c, r in active:
        if c not in waiting and r.get('advance_ready') and r.get('next_review_at') and r['next_review_at'] <= today:
            return action('review', u, [c], 1, '间隔复习，先独立判断')
    first_open = next((u for u in rows if u not in done and u not in state['skipped']),None)
    if first_open and not state['requirements'][first_open]:
        return action('lesson',first_open,[],0,rows[first_open]['title'])
    for u, c, r in active:
        if r.get('advance_ready'):
            continue
        if r.get('first_pass_at'):
            return action('variant', u, [c], 1, '独立判断条件改变后的结果')
        if r.get('attempts') or r.get('needs_evidence'):
            return action('first', u, [c], 1, '补充独立首轮证据')
        return action('lesson', u, [c], 0, '先试做开头的任务，再看示范')
    for uid in rows:
        if uid not in done and uid not in state['skipped']:
            return action('lesson', uid, [], 0, rows[uid]['title'])
    return action('finish' if rows else 'lesson', why='等待下次复习' if rows else '准备第一课')


def refresh(state):
    names = route_units(state['route'])
    done = completed(state)
    progress = state['progress']
    progress['completed_units'] = [dict(id=u, name=names.get(u, {}).get('title', u), result='pass') for u in done]
    progress['overall_percent'] = round(len(done)*100/max(len(names),1))
    a = decision(state)
    a['source_revision'] += 1
    state['mastery']['next_action'] = a
    progress['current_unit_index'] = list(names).index(a['unit_id']) if a['unit_id'] in names else len(done)
    progress['status'] = 'completed' if names and len(done)==len(names) else 'in_progress'
    return a


def action_box(a):
    esc = html.escape
    labels = dict(lesson='进入课堂', first='独立首测', practice='继续练习', variant='变式验证',
                  review='到期复习', reteach='补讲', prerequisite='回查先修', missing='补答', finish='本轮结束')
    label = labels[a['kind']]
    if a['expected_count']:
        label += ' · %d %s' % (a['expected_count'], '问' if a['kind']=='missing' else '题')
    if a['href']:
        button = '<a class="btn btn-primary primary-next" href="%s">%s →</a>' % (esc(a['href']), label)
    elif a['kind'] == 'finish':
        button = '<strong>本轮结束</strong>'
    else:
        button = '<button class="btn" disabled>%s · 等待生成</button>' % label
    if a['original'] and a['original'] != a['href']:
        button += ' <a class="btn" href="%s">回顾原课</a>' % esc(a['original'])
    detail = ' · '.join(filter(None, [a['unit_id'], *a['target_concept_ids'], a['reason']]))
    return ('<section class="next-box" data-action="%s"><h2>下一步</h2><p>%s</p>%s</section>'
            % (esc(a['action_id']), esc(detail), button))

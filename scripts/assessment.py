"""Versioned sheets, immutable receipts and criterion-based grading. No semantic guessing."""
from __future__ import annotations

import copy
import re
import uuid
from collections import defaultdict
from datetime import date, timedelta

if __package__:
    from .state_store import ident, read, now, digest, dumps
else:
    from state_store import ident, read, now, digest, dumps

ANSWERS = 'teacher.skill/answers/v2'
BINDINGS = ('workspace_id', 'course_id', 'unit_id', 'lesson_id', 'sheet_id',
            'sheet_revision', 'mode', 'kind')
FLAGS = ('hint_used_before_submit', 'solution_seen_before_submit')
INTERVALS = (1, 3, 7, 14, 30)


def flatten(questions, default_concept=''):
    """One stored criterion and input per part. Keep parent question counts separate."""
    parts, seen = [], set()
    for n, q in enumerate(questions, 1):
        qid = ident(str(q.get('id') or 'Q%d' % n))
        if qid in seen:
            raise ValueError('题目 id 重复 ' + qid)
        seen.add(qid)
        children = q.get('parts', [q])
        if not isinstance(children, list) or not children:
            raise ValueError(qid + ' 的 parts 不能为空')
        used = set()
        for i, child in enumerate(children, 1):
            if not isinstance(child, dict):
                raise ValueError(qid + ' 小问应为对象')
            pid = ident(str(child.get('part_id') or ('main' if q is child else child.get('id', i))))
            if pid in used:
                raise ValueError(qid + ' 小问 id 重复')
            used.add(pid)
            key = qid + '/' + pid
            concept = child.get('concept_id') or q.get('concept_id') or default_concept
            part = dict(child, id=key, question_id=qid, part_id=pid, number=n,
                        concept_id=ident(concept) if concept else '',
                        criterion=child.get('criterion') or child.get('explanation', ''),
                        context=q.get('prompt', '') if child is not q else '')
            parts.append(part)
    return parts


def make_sheet(state, meta, quiz, artifact, revision):
    parts = flatten(quiz['questions'], artifact['concepts'][0])
    if not 1 <= len(parts) <= 100:
        raise ValueError('每份题卡需有 1 到 100 个小问')
    if {p['concept_id'] for p in parts} != set(artifact['concepts']):
        raise ValueError('题卡检测的知识点与讲稿 concepts 不一致')
    mode = str(meta.get('mode', 'assessment' if artifact['kind'] == 'lesson' else 'learning'))
    kind = str(meta.get('assessment_kind', {'lesson':'first', 'review':'review'}.get(artifact['kind'], 'practice')))
    if mode not in ('assessment', 'learning') or kind not in ('first', 'practice', 'variant', 'review'):
        raise ValueError('mode 或 assessment_kind 无效')
    if kind == 'variant' and not str(meta.get('changed_condition', '')).strip():
        raise ValueError('变式须标明 changed_condition，解释哪项条件发生变化')
    return dict(workspace_id=state['workspace_id'], course_id=state['course_id'],
                unit_id=artifact['unit_id'], lesson_id=artifact['lesson_id'],
                sheet_id=ident(str(meta.get('sheet_id') or artifact['artifact_id'])),
                sheet_revision=revision, mode=mode, kind=kind, parts=parts,
                changed_condition=meta.get('changed_condition', ''), artifact_id=artifact['artifact_id'])


def key_for(obj):
    rev = obj.get('sheet_revision')
    if type(rev) is not int or rev < 1:
        raise ValueError('题卡版本无效')
    return ident(obj.get('sheet_id')) + '@' + str(rev)


def sheet_for(course, state, data):
    key = key_for(data)
    if key not in state['sheets']:
        raise ValueError('未知题卡或版本 ' + key)
    sheet = read(course.check(course.private / 'sheets' / (key + '.json')))
    if digest(sheet) != state['sheets'][key] or any(sheet[k] != data.get(k) for k in BINDINGS):
        raise ValueError('工作区、课程、题卡或版本不匹配')
    return sheet


def normalize_answers(data, sheet):
    items = data.get('answers')
    if not isinstance(items, list) or len(items) > len(sheet['parts']):
        raise ValueError('小问数量不符')
    parts = {p['id']: p for p in sheet['parts']}
    mapped = {}
    for a in items:
        if not isinstance(a, dict):
            raise ValueError('答案应为对象')
        key = ident(a.get('question_id')) + '/' + ident(a.get('part_id'))
        if key in mapped or key not in parts:
            raise ValueError('重复或未知小问 ' + key)
        if (not isinstance(a.get('value'), str) or len(a['value']) > 5000
                or type(a.get('attempt')) is not int or a['attempt'] < 1
                or any(type(a.get(k)) is not bool for k in FLAGS)):
            raise ValueError('答案、尝试次数或帮助记录无效 ' + key)
        part = parts[key]
        if part.get('type') == 'choice' and a['value']:
            values = [str(o.get('value') or chr(65+i)) if isinstance(o, dict) else chr(65+i)
                      for i, o in enumerate(part['options'])]
            if a['value'] not in values:
                raise ValueError('选项无效 ' + key)
        mapped[key] = {k: a[k] for k in ('question_id', 'part_id', 'value', 'attempt', *FLAGS)}
    if not any(a['value'].strip() for a in mapped.values()):
        raise ValueError('至少作答一个小问')
    return [mapped.get(k, dict(question_id=p['question_id'], part_id=p['part_id'],
                                value='', attempt=1, **dict.fromkeys(FLAGS, False)))
            for k, p in parts.items()]


def receipt(course, sid):
    path = course.check(course.private / 'submissions' / (ident(sid) + '.json'))
    data = read(path)
    if data['submission_id'] != sid:
        raise ValueError('回执编号冲突')
    return data


def receive(course, data, owner=None):
    """Retry-safe POST and offline import share this path, including duplicate content."""
    if data.get('schema') != ANSWERS:
        raise ValueError('需要 v2 答卷')
    sid = ident(data.get('submission_id'))
    with course.writing():
        state = course.get()
        sheet = sheet_for(course, state, data)
        rows = normalize_answers(data, sheet)
        key = key_for(sheet)
        index = course.private / 'attempts' / (key + ('-' + owner if owner else '') + '.json')
        prior = read(index) if index.exists() else {}
        content = digest([a['value'].strip() for a in rows])
        path = course.check(course.private / 'submissions' / (sid + '.json'))
        request = digest([key, rows])
        if path.exists():
            old = receipt(course, sid)
            if request != old['request_digest'] or owner != old.get('owner'):
                raise ValueError('同一提交编号对应不同答案')
            return dict(submission_id=sid, duplicate=True)
        if content in prior:
            return dict(submission_id=prior[content], duplicate=True)
        record = {k: sheet[k] for k in BINDINGS}
        record.update(schema=ANSWERS, submission_id=sid, answers=rows, owner=owner,
                      received_at=now(), request_digest=request, sequence=len(prior)+1,
                      submitted_at=str(data.get('submitted_at', ''))[:50])
        prior[content] = sid
        # Private receipt is authoritative. The local compatibility copy is never statically served.
        files = {path: dumps(record), index: dumps(prior),
                 course.private / 'latest.json': dumps({'submission_id': sid})}
        if not owner and not state.get('private_only'):
            files[course.public / 'answers' / 'latest.json'] = dumps(record)
        course.commit(files)
        return dict(submission_id=sid, duplicate=False, count=len(rows))


def labels_for(parts):
    """Display names are stable across the sheet, regrades and earlier v2 records."""
    totals, positions = defaultdict(int), defaultdict(int)
    for p in parts:
        totals[p['number']] += 1
    labels = {}
    for p in parts:
        number = p['number']
        positions[number] += 1
        label = f'第 {number} 题'
        if totals[number] > 1:
            label += f" · 第 {positions[number]} 问"
        labels[p['id']] = label
    return labels


def active_grade(course, state, sid, sheet):
    gid = state['grades'].get(sid)
    if not gid:
        return None
    event = read(course.check(course.private/'grades'/(ident(gid)+'.json')))
    if (event['submission_id'] != sid or event['grade_id'] != gid or event['sheet'] != key_for(sheet)
            or set(event['results']) != {p['id'] for p in sheet['parts']}):
        raise ValueError('评分与答卷不匹配，请核对原记录')
    return event


def pending(course, state, sid=None, sheet_id=None):
    if sid:
        rows = [receipt(course, sid)]
    else:
        rows = []
        for path in sorted((course.private / 'submissions').glob('*.json'),
                           key=lambda p: p.stat().st_mtime_ns, reverse=True):
            if path.stem in state['grades']:
                continue
            obj = receipt(course, path.stem)
            if not sheet_id or obj['sheet_id'] == sheet_id:
                rows.append(obj)
            if len(rows) == 10:
                break
    out = []
    for obj in rows:
        sheet = sheet_for(course, state, obj)
        older = state['artifacts'][sheet['artifact_id']]['revision'] != sheet['sheet_revision']
        event = active_grade(course, state, obj['submission_id'], sheet)
        labels = labels_for(sheet['parts'])
        parts = []
        for p, a in zip(sheet['parts'], obj['answers']):
            mark = event['results'][p['id']] if event else {}
            blank = not a['value'].strip()
            parts.append(dict(id=p['id'], label=labels[p['id']], prompt=(p['context']+' '+p['prompt']).strip(),
                              criterion=p['criterion'], answer=p['answer'], value=a['value'],
                              assisted=any(a[k] for k in FLAGS) or bool(mark.get('assisted')), attempt=a['attempt'],
                              submission_status='missing' if blank else 'answered',
                              grading_status='graded' if event else 'pending',
                              status='graded' if event else ('missing' if blank else 'pending'),
                              result=mark.get('result'), reason=mark.get('reason'),
                              evidence=mark.get('evidence'), independent=mark.get('independent'),
                              **{k:a[k] for k in FLAGS}))
        out.append(dict(submission_id=obj['submission_id'], sheet=key_for(sheet), archived=older,
                        graded=state['grades'].get(obj['submission_id']), parts=parts,
                        mode=sheet['mode'], kind=sheet['kind'], sequence=obj['sequence']))
    return out


def criterion_results(sheet, submission, marks):
    if not isinstance(marks, dict):
        raise ValueError('评分项应为对象')
    results = {}
    for part, ans in zip(sheet['parts'], submission['answers']):
        pid = part['id']
        mark = marks.get(pid, {})
        if not isinstance(mark, dict):
            raise ValueError('无效评分项 ' + pid)
        if not ans['value'].strip():
            result, reason = 'missing', '未作答，请补充本问'
        elif part.get('type') == 'choice':
            result = 'pass' if ans['value'] == str(part['answer']) else 'fail'
            reason = str(mark.get('reason') or part['explanation'])
        else:
            result, reason = mark.get('result'), mark.get('reason')
            if result not in ('pass', 'partial', 'fail', 'missing') or not isinstance(reason, str) or not reason.strip():
                raise ValueError('请按原评分项提供结果和具体依据 ' + pid)
        evidence = mark.get('evidence', 'observed')
        if evidence not in ('observed','assisted','unknown'):
            raise ValueError('evidence 需要 observed、assisted 或 unknown')
        assisted = any(ans[k] for k in FLAGS) or evidence == 'assisted'
        independent = (sheet['mode'] == 'assessment' and not assisted and evidence == 'observed'
                       and submission['sequence'] == 1 and ans['attempt'] == 1)
        results[pid] = dict(result=result, reason=reason, concept_id=part['concept_id'],
                            criterion=part['criterion'], independent=independent, assisted=assisted,
                            error_type=str(mark.get('error_type') or 'concept')[:80])
        if evidence != 'observed':
            results[pid]['evidence'] = evidence
    if marks.keys() - results.keys():
        raise ValueError('含未知评分项')
    return results


def apply_event(concepts, event):
    """Aggregate once per concept. Missing evidence does not erase established skills."""
    groups = defaultdict(list)
    for pid, grade in event['results'].items():
        groups[grade['concept_id']].append((pid, grade))
    for cid, items in groups.items():
        c = concepts.setdefault(cid, dict(name=cid, level=0, attempts=0, history=[]))
        c['unit'] = event['unit_id']
        missing = [pid for pid, m in items if m['result'] == 'missing']
        failed = [m for _, m in items if m['result'] == 'fail']
        assisted = any(not m['independent'] for _, m in items)
        kind = event['kind']
        result = ('fail' if failed else 'missing' if missing else
                  'partial' if any(m['result'] == 'partial' for _, m in items) else
                  'assisted' if assisted else 'pass')
        c.update(last_result=result, missing=missing, last_sheet=event['sheet'],
                 last_submission=event['submission_id'], last_kind=kind)
        c.setdefault('history', []).append(dict(at=event['at'], result=result,
                                                grade_id=event['grade_id'], kind=kind))
        if result == 'missing':
            continue
        c['attempts'] = c.get('attempts', 0) + 1
        if failed:
            code = failed[0]['error_type']
            count = c.get('fail_count', 0) + 1 if c.get('error_type') == code else 1
            c.update(fail_count=count, error_type=code, last_error=failed[0]['reason'],
                     advance_ready=False, first_pass_at='', variant_passed=False, level=1,
                     correct_streak=0, review_count=0, next_review_at='', recheck=kind == 'review')
            continue
        if result == 'partial':
            c['error_type'] = next(m['error_type'] for _, m in items if m['result'] == 'partial')
            c['level'] = max(1,c.get('level',0))
            c['fail_count'] = 0
            c['last_error'] = next(m['reason'] for _, m in items if m['result'] == 'partial')
            c['correct_streak'] = 0
            if kind == 'review':
                c.update(advance_ready=False, recheck=True, level=2, variant_passed=False, next_review_at='')
            continue
        if assisted or kind == 'practice':
            if kind == 'practice':
                c['fail_count'] = 0
            continue
        if kind == 'first' and not c.get('advance_ready'):
            c.setdefault('baseline_at',event.get('original_grade_time',event['at']))
            c.update(first_pass_at=event.get('original_grade_time',event['at']), first_sheet=event['sheet'],
                     first_prompts=event['prompts'], level=2, advance_ready=False, variant_passed=False)
        elif kind == 'variant' and (not c.get('advance_ready') and c.get('first_pass_at') and event['received_at'] > c['first_pass_at']
                and event['sheet'] != c['first_sheet'] and event['transfer_checked']
                and not set(c['first_prompts']).intersection(event['prompts'])):
            c.update(variant_passed=True, variant_pass_at=event['at'], level=3, advance_ready=True, recheck=False)
        elif kind != 'review' or not c.get('advance_ready'):
            continue
        c['correct_streak'] = c.get('correct_streak', 0) + 1
        c.update(fail_count=0, last_error='')
        if c.get('advance_ready') and kind in ('review', 'variant'):
            count = c.get('review_count', 0) if kind == 'review' else 0
            interval = INTERVALS[min(count, len(INTERVALS)-1)]
            c.update(review_count=count+1, next_review_at=(
                date.fromisoformat(event['at'][:10]) + timedelta(days=interval)).isoformat())


def grade(course, state, sid, marks, expected, *, replaces=None, reason='', transfer_checked=False):
    obj = receipt(course, sid)
    sheet = sheet_for(course, state, obj)
    if digest([key_for(sheet), obj['answers']]) != obj['request_digest']:
        raise ValueError('答卷内容已变化')
    if not isinstance(reason,str):
        raise ValueError('改判原因须为文本')
    if type(transfer_checked) is not bool:
        raise ValueError('transfer_checked 应为布尔值')
    results = criterion_results(sheet, obj, marks)
    signature = digest([results, replaces, reason, transfer_checked])
    old = state['grades'].get(sid)
    if old:
        previous = read(course.private / 'grades' / (ident(old) + '.json'))
        if signature == previous['signature']:
            return previous, True
    if replaces != old or (old and not reason.strip()):
        raise ValueError('重复批改须指定 replaces 和修订原因')
    if type(expected) is not int or expected != state['revision']:
        raise ValueError('状态修订号冲突，请重新读取 answers')
    gid = uuid.uuid4().hex
    prompts = [digest(re.sub(r'[\d\s]+', '', p['context'] + p['prompt'])) for p in sheet['parts']]
    event = dict(grade_id=gid, submission_id=sid, sheet=key_for(sheet), kind=sheet['kind'],
                 unit_id=sheet['unit_id'], at=now(), received_at=obj['received_at'],
                 results=results, replaces=old, reason=reason, signature=signature,
                 prompts=prompts, transfer_checked=transfer_checked)
    if old:
        event['original_grade_time'] = previous.get('original_grade_time',previous['at'])
    state['grades'][sid] = gid
    used = state.setdefault('used_sheets', [])
    if event['sheet'] not in used:
        used.append(event['sheet'])
    if old or state.get('last_graded_at', '') > obj['received_at']:
        # Out-of-order grading and corrections replay immutable events by receipt time.
        state['mastery']['concepts'] = copy.deepcopy(state['initial_concepts'])
        records = [event if i == gid else read(course.private / 'grades' / (ident(i)+'.json'))
                   for i in state['grades'].values()]
        for r in sorted(records, key=lambda x: x['received_at']):
            apply_event(state['mastery']['concepts'], r)
    else:
        apply_event(state['mastery']['concepts'], event)
    state['last_graded_at'] = max(state.get('last_graded_at',''),obj['received_at'])
    return event, False


def feedback(course, data):
    state = course.get()
    if any(state[k] != data.get(k) for k in ('course_id','workspace_id')):
        raise ValueError('课程不匹配')
    sid = ident(data.get('submission_id'))
    sheet = sheet_for(course, state, receipt(course, sid))
    event = active_grade(course, state, sid, sheet)
    if not event:
        return {'status':'pending'}
    names = labels_for(sheet['parts'])
    labels = {'missing':'待补','pass':'正确','partial':'部分正确','fail':'需纠正'}
    lines = []
    for pid, name in names.items():
        mark = event['results'][pid]
        lines.append(f"{name} · {labels[mark['result']]}。{mark['reason']}")
    return {'status':'graded', 'feedback':'\n'.join(lines), 'next':state['mastery']['next_action']}

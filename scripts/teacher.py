#!/usr/bin/env python3
"""Teacher Skill command line. One JSON object per operation."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

if __package__:
    from . import assessment, curriculum, publication, teaching
    from .state_store import Course, SCHEMA, VERSION, default_state, digest, dumps, ident, read, now
else:
    import assessment, curriculum, publication, teaching
    from state_store import Course, SCHEMA, VERSION, default_state, digest, dumps, ident, read, now


def init(course, args):
    with course.writing():
        if course.state.exists():
            state = course.get()
            reused = True
        else:
            if (course.public/'index.html').exists():
                raise ValueError('已存在课程首页，先使用 migrate 预演')
            route = read(args.route) if args.route else {}
            if not isinstance(route,dict):
                raise ValueError('路线应为 JSON 对象')
            default_args = argparse.Namespace()
            teaching.brief(course.name, route, {}, default_args)
            if teaching.options(args):
                route.setdefault('teaching', {}).update(teaching.options(args))
            for unit in curriculum.route_units(route).values():
                teaching.brief(course.name, route, unit, default_args)
            state = curriculum.initialize(course,default_state(course.name),route)
            state['fixed_route'] = bool(state['requirements'])
            state['fixed_concepts'] = {k:bool(v) for k,v in state['requirements'].items()}
            if args.materials:
                update_materials(state,course,args.materials)
            publication.save(course,state,{})
            reused = False
    first = next(iter(curriculum.route_units(state['route']).values()), {})
    return dict(teaching=teaching.brief(course.name,state['route'],first,argparse.Namespace(),state['user']['level']),
                course_id=state['course_id'], workspace_id=state['workspace_id'],
                reused=reused, revision=state['revision'], state=str(course.state), directory=str(course.public))


def update_materials(state, course, file):
    for original in read(file):
        rec = curriculum.material(original,course.root)
        old = state['materials'].get(rec['id'])
        if old and old['fingerprint']!=rec['fingerprint']:
            for page in rec['pages']:
                page.update(verified=False, read=False, rendered=False)
        state['materials'][rec['id']] = rec


def legacy_answers(course):
    unique = {}
    for path in sorted((course.public/'answers').glob('*.json')):
        value = read(course.check(path))
        if not isinstance(value,dict) or not isinstance(value.get('answers'),list):
            raise ValueError('旧答卷格式错误 ' + path.name)
        if value.get('schema') == assessment.ANSWERS:
            continue
        if value.get('course') and value['course'] != course.name:
            raise ValueError('旧答卷课程不匹配 ' + path.name)
        key = digest(value)
        unique[key] = dict(id=key[:16], unit=value.get('unit'), title=value.get('title'),
                           answers=value['answers'], assistance='unknown', eligibility=False)
    return list(unique.values())


def migrate(course, args):
    if args.target_version != VERSION:
        raise ValueError('仅支持迁移到 ' + VERSION)
    old = read(course.state) if course.state.exists() else {'meta':{'name':course.name}}
    if old.get('schema') == SCHEMA:
        course.get()
        return dict(changes=[], applied=False, revision=old['revision'])
    if not course.state.exists() and not course.public.exists():
        raise ValueError('未找到旧课，请使用 init')
    backup = course.check(course.private/'backups'/('pre-v5-'+digest(old)[:16]))
    if backup.exists():
        raise ValueError('备份位置冲突，保留原件')
    if old.get('meta',{}).get('name') not in (None,course.name,'default'):
        raise ValueError('旧状态的课程名称不匹配')
    prior = digest(old)
    records = legacy_answers(course)
    state = curriculum.initialize(course,old,read(args.route) if args.route else None)
    state['legacy_pages'] = [f.name for f in sorted(course.public.glob('*.html')) if f.name!='index.html']
    state['legacy']['backup'] = backup.name
    result = dict(changes=['添加稳定标识和修订号','保留历史等级与错因','旧凭据标记为待复测','保留旧页面链接'],
                  applied=False, backup=str(backup), legacy_answers=len(records),
                  needs_evidence=list(state['initial_concepts']), target_version=VERSION)
    if not args.apply:
        return result
    with course.writing():
        if course.state.exists() and digest(read(course.state)) != prior:
            raise ValueError('迁移期间旧状态已变化')
        if any(p.is_symlink() for p in course.public.rglob('*')):
            raise ValueError('请先检查旧课中的符号链接')
        backup.mkdir(parents=True,exist_ok=False)
        if course.state.exists():
            shutil.copy2(course.state,backup/'learning-state.json')
        if course.public.exists():
            shutil.copytree(course.public,backup/'course')
        for copied in backup.rglob('*'):
            if copied.is_file():
                source = course.state if copied.parent == backup else course.public / copied.relative_to(backup/'course')
                if source.read_bytes()!=copied.read_bytes():
                    raise ValueError('备份校验失败，请核对原件')
        publication.save(course,state,{course.private/'legacy-answers.json':dumps(records)})
        result['applied'] = True
    return result


def export_records(course, state):
    directory = course.private/'exports'
    directory.mkdir(exist_ok=True)
    target = directory/('records-'+str(time.time_ns())+'.zip')
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in [course.state, course.private/'legacy-answers.json', *(
            f for part in ('submissions','grades','sheets') for f in (course.private/part).glob('*.json'))]:
            if p.is_file():
                z.write(course.check(p),str(p.relative_to(course.private)))
    return {'export':str(target),'revision':state['revision']}


def execute(args):
    if args.command == 'plan' and not getattr(args, 'course', None):
        if args.file:
            raise ValueError('计划写入必须指定 --course')
        return dict(teaching=teaching.brief('', {}, {}, args))
    if args.command == 'plan' and bool(args.file) != (args.expected_revision is not None):
        raise ValueError('计划写入必须同时提供 --file 与 --expected-revision')
    course = Course(args.workspace_root,args.course)
    if args.command == 'plan':
        with course.writing():
            state = course.get()
            if args.file:
                if args.expected_revision != state['revision']:
                    raise ValueError('计划已被其他操作更新，请重新读取后再提交')
                proposed = read(args.file)
                if not isinstance(proposed, dict) or not isinstance(proposed.get('units'), list):
                    raise ValueError('计划文件必须包含 units 数组')
                old_units = curriculum.route_units(state['route'])
                new_units = curriculum.route_units(proposed)
                missing = set(old_units) - set(new_units)
                if missing:
                    raise ValueError('不能删除已有单元标识：' + ','.join(sorted(missing)))
                for uid, old in old_units.items():
                    new = new_units[uid]
                    old_req = state['requirements'].get(uid, [])
                    if new.get('required_concepts', old_req) != old_req:
                        raise ValueError('本次计划调整不允许重写既有必修目标；请新增单元承载新目标')
                previous = {'revision': state['revision'], 'at': now(),
                            'unit_order': list(old_units), 'reason': str(proposed.get('change_reason') or 'AI 根据当前学情调整')}
                state.setdefault('plan_history', []).append(previous)
                if len(state['plan_history']) > 50:
                    state['plan_history'] = state['plan_history'][-50:]
                state['route'].update({k:v for k,v in proposed.items() if k in ('units','total_units','title','description')})
                state['route']['total_units'] = len(new_units)
                state['plan_revision'] = int(state.get('plan_revision', 1)) + 1
                state['plan_updated_at'] = now()
                state['plan_change_reason'] = previous['reason']
                publication.save(course,state,{})
            units = curriculum.route_units(state['route'])
            completed = curriculum.completed(state)
            return {'plan_revision': state.get('plan_revision',1),
                    'revision': state['revision'], 'updated_at': state.get('plan_updated_at',''),
                    'change_reason': state.get('plan_change_reason','初始学习路线'),
                    'units': [{'id':uid,'title':u.get('title',uid),'goal':u.get('goal',''),
                               'status':'已完成' if uid in completed else '已跳过' if uid in state.get('skipped',[]) else '进行中' if uid == curriculum.decision(state).get('unit_id') else '待学',
                               'required_concepts':state['requirements'].get(uid,[])}
                              for uid,u in units.items()]}

    cmd = args.command
    if cmd=='doctor':
        report = publication.doctor(course,args)
        report.pop('key',None)
        report.update(directory=str(course.public), missing=[c for c in ('answers-v2','events','results')
                                                            if c not in report['capabilities']])
        return report
    if cmd=='init':
        return init(course,args)
    if cmd=='recover':
        with course.writing():
            return {'revision':course.get()['revision']}
    if cmd=='preview':
        return publication.preview(course,args)
    if cmd=='publish':
        return publication.publish(course,args)
    if cmd=='migrate':
        return migrate(course,args)
    if cmd=='submit':
        return assessment.receive(course,read(args.file))
    if cmd=='answers' and args.legacy:
        return {'legacy':legacy_answers(course)[-10:], 'assistance':'unknown'}
    if cmd in ('grade','skip','resume','materials','sync','export'):
        with course.writing():
            state = course.get()
            files = {}
            if cmd=='export':
                return export_records(course,state)
            if cmd=='grade':
                spec = read(args.file)
                event, replay = assessment.grade(course,state,args.submission_id,spec.get('marks',{}),
                    args.expected_revision, replaces=spec.get('replaces'),reason=spec.get('reason',''),
                    transfer_checked=spec.get('transfer_checked',False))
                if not replay:
                    files[course.private/'grades'/(event['grade_id']+'.json')] = dumps(event)
                    publication.save(course,state,files)
                return dict(grade_id=event['grade_id'], duplicate=replay, revision=state['revision'],
                            results={k:r['result'] for k,r in event['results'].items()},
                            next=curriculum.decision(state),completed=curriculum.completed(state))
            if cmd=='materials':
                update_materials(state,course,args.file)
            elif cmd in ('skip','resume'):
                uid = curriculum.unit_id(args.unit)
                if uid not in state['requirements']:
                    raise ValueError('未知单元')
                skipped = state['skipped']
                if cmd=='skip' and uid not in skipped:
                    skipped.append(uid)
                if cmd=='resume' and uid in skipped:
                    skipped.remove(uid)
            return publication.save(course,state,files)
    state = course.get()
    action = curriculum.decision(state)
    if cmd=='next':
        return action
    if cmd=='answers':
        return dict(revision=state['revision'],pending=assessment.pending(
            course,state,args.submission_id,args.sheet_id))
    if cmd=='prepare':
        uid = curriculum.unit_id(args.unit or action['unit_id'] or 'U1')
        info = curriculum.route_units(state['route']).get(uid,{})
        req = state['requirements'].get(uid,[])
        concepts = state['mastery']['concepts']
        return dict(teaching=teaching.brief(course.name,state['route'],info,args,state['user']['level']),
                    unit_id=uid,goal=info.get('goal') or info.get('title') or state['user']['learning_goal'],
                    prerequisites=info.get('prerequisites',[]),level=state['user']['level'],
                    concepts=req, errors={c:concepts[c]['last_error'] for c in req if concepts.get(c,{}).get('last_error')},
                    sources=curriculum.sources(course,state,uid),template=publication.template_id(),
                    directory=str(course.public),next=action)
    raise ValueError('未知命令')


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument('--version',action='version',version=VERSION)
    commands = root.add_subparsers(dest='command',required=True)
    for name in ('plan','doctor','init','prepare','preview','publish','answers','submit','grade','next','migrate',
                 'skip','resume','materials','recover','sync','export'):
        p = commands.add_parser(name)
        if name in ('plan','init','prepare'):
            p.add_argument('--subject')
            p.add_argument('--task',choices=['auto', *teaching.PROFILES])
            p.add_argument('--level',choices=teaching.LEVELS)
            p.add_argument('--exam',action=argparse.BooleanOptionalAction, default=None)
        if name=='plan':
            p.add_argument('--course')
            p.add_argument('--workspace-root',type=Path,default=Path.cwd())
            p.add_argument('--file',type=Path,help='经确认的计划 JSON；按修订号安全更新')
            p.add_argument('--expected-revision',type=int)
            continue
        p.add_argument('--course',required=True)
        p.add_argument('--workspace-root',type=Path,default=Path.cwd())
        if name in ('doctor','publish'):
            p.add_argument('--workspace',default='')
            p.add_argument('--public-base',default='')
            p.add_argument('--dsh-url',default='')
            p.add_argument('--auth-env',default='',help='承载临时 Bearer 的环境变量名，限制到显式宿主')
            p.add_argument('--remote',action='store_true')
        if name in ('init','migrate'):
            p.add_argument('--route',type=Path)
        if name=='init':
            p.add_argument('--materials',type=Path)
        if name in ('preview','publish','grade','materials','submit'):
            p.add_argument('--file',type=Path,required=True)
        if name in ('skip','resume','prepare'):
            p.add_argument('--unit',required=name!='prepare')
        if name=='publish':
            p.add_argument('--mode',choices=['offline','local','dsh','auto'],default='auto')
            p.add_argument('--action-id')
            p.add_argument('--copy-source',action='store_true')
        if name in ('answers','grade'):
            p.add_argument('--submission-id',required=name=='grade')
        if name=='answers':
            p.add_argument('--sheet-id')
            p.add_argument('--legacy',action='store_true')
        if name=='grade':
            p.add_argument('--expected-revision',type=int,required=True)
        if name=='migrate':
            p.add_argument('--target-version',default=VERSION)
            group = p.add_mutually_exclusive_group()
            group.add_argument('--apply',action='store_true')
            group.add_argument('--dry-run',action='store_true')
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = dict(ok=True, **execute(args))
    except (ValueError, KeyError, OSError, TypeError, AttributeError, RuntimeError) as e:
        result = dict(ok=False,code=type(e).__name__,error=str(e))
    print(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    return 0 if result['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())

"""Incremental, checked publishing and read-only host discovery."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path
import uuid
from urllib.parse import quote, unquote, urlparse
from urllib.request import urlopen

if __package__:
    from . import lesson_html as html, check_lesson, verify_page, dsh_host, dsh_register, curriculum, assessment, teaching, followup
    from .state_store import VERSION, ident, digest, read, dumps, atomic
    from .course_paths import course_key
else:
    import lesson_html as html, check_lesson, verify_page, dsh_host, dsh_register, curriculum, assessment, teaching, followup
    from state_store import VERSION, ident, digest, read, dumps, atomic
    from course_paths import course_key

SCRIPTS = Path(__file__).resolve().parent


def template_id():
    return digest([digest(f.read_bytes().replace(b'\r\n',b'\n')) for f in
                   [SCRIPTS/'lesson_html.py', SCRIPTS/'classroom.py', SCRIPTS/'paging.py', SCRIPTS/'state_store.py', SCRIPTS/'publication.py',
                    *sorted((SCRIPTS/'ui').glob('*.*'))]])[:16]


def doctor(course, args, use_cache=False):
    name = args.workspace or course.root.name
    if not dsh_register.safe_name(name):
        raise ValueError('工作区别名无效')
    public = args.public_base or os.getenv('DSH_PUBLIC_URL') or os.getenv('DSH_WEB_PUBLIC_URL','')
    if public:
        dsh_host.validate_url(public)
    key = digest([VERSION, course.workspace_id, name, public, args.remote, os.getenv('DSH_TEACHER_VERSION'), dsh_host._candidate_dsh_urls(args.dsh_url)])
    cache = course.check(course.private / 'host-cache.json')
    if use_cache and cache.exists() and time.time()-cache.stat().st_mtime < 300:
        try:
            saved = read(cache)
            if saved['key'] == key and saved['mode']=='dsh-plugin':
                dsh_register.binding_matches(dsh_register.load(dsh_register.registry_path()), name, course.root)
                return dict(saved, cached=True)
        except (KeyError, ValueError):
            pass
    token = get_token(args)
    detected = dsh_host.detect(course.name, name, args.dsh_url, '', public, course.root, token=token)
    mode = detected['mode']
    plugin = detected.get('plugin') or {}
    result = dict(key=key, mode=mode, workspace=name, version=VERSION,
                  capabilities=plugin.get('capabilities', []), plugin_version=plugin.get('version'),
                  recommended=detected.get('recommended'), cached=False,
                  host_status=detected.get('host_status',mode))
    if mode.startswith('dsh-plugin') and mode != 'dsh-plugin-missing':
        result['local_binding'] = dsh_register.binding_matches(
            dsh_register.load(dsh_register.registry_path()), name, course.root)
        result['base'] = detected.get('public_url','').rsplit('/',1)[0]
        if args.remote and urlparse(result['base']).hostname in ('localhost','127.0.0.1','::1'):
            result['base'] = ''
    return result


def get_token(args):
    if not args.auth_env:
        return ''
    if not args.dsh_url:
        raise ValueError('授权复查须指定 --dsh-url')
    parsed = urlparse(dsh_host.validate_url(args.dsh_url))
    if parsed.scheme != 'https' and parsed.hostname not in ('127.0.0.1','localhost','::1'):
        raise ValueError('授权复查请使用 HTTPS')
    return os.environ[args.auth_env]


def server(course):
    """Only reuse a loopback server with matching path, service and protocol version."""
    f = course.private / 'local-server.json'
    for port in ([read(f)['port']] if f.exists() else []) + [8765]:
        if type(port) is not int or not 0 < port < 65536:
            continue
        base = 'http://127.0.0.1:%d/' % port
        health = dsh_host._json_get(base+'api/health') or {}
        if (health.get('service') == 'teacher.skill' and health.get('version') == VERSION
                and health.get('course_key') == course_key(course.public)):
            return base
    proc = subprocess.Popen([sys.executable,'-u',str(SCRIPTS/'course_server.py'),
                             '--course',course.name,'--port','0'], cwd=course.root,
                            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                            encoding='utf-8',env=dict(os.environ,PYTHONIOENCODING='utf-8'),
                            start_new_session=True)
    try:
        proc.stdout.readline()
        match = re.search(r'http://127\.0\.0\.1:(\d+)/',proc.stdout.readline())
        if not match:
            raise ValueError('本机服务未启动')
        port = int(match[1])
        base = match[0]
        health = dsh_host._json_get(base+'api/health') or {}
        if health.get('course_key') != course_key(course.public):
            raise ValueError('本机服务目录不符')
        atomic(f,dumps({'port':port,'pid':proc.pid}))
        return base
    except Exception:
        proc.terminate()
        raise
    finally:
        proc.stdout.close()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag in ('a','img'):
            self.links.append(attrs.get('href') or attrs.get('src') or '')


def verify(course, name, page, known):
    with tempfile.TemporaryDirectory(dir=course.private) as tmp:
        f = Path(tmp) / name
        f.write_text(page,encoding='utf-8')
        result = verify_page.verify_file(f)
        if not result['ok']:
            raise ValueError(str(result['errors']))
    links = Links()
    links.feed(page)
    for raw in links.links:
        u = urlparse(raw)
        if u.scheme in ('http','https','mailto','data'):
            continue
        path = unquote(u.path)
        if u.netloc or u.scheme or '/' in path or '\\' in path or path in ('.','..'):
            raise ValueError('非课程内链接 ' + raw)
        if path and path not in known and not course.check(course.public/path).is_file():
            raise ValueError('缺少链接目标 ' + path)
        if not path and u.fragment and unquote(u.fragment) not in links.ids:
            raise ValueError('未找到步骤 ' + raw)


def index(course, state, files):
    done = curriculum.completed(state)
    entries = []
    for a in state['artifacts'].values():
        entry = html._entry_from_markdown(Path(a['filename']), dict(
            title=a['title'], unit=a['unit_id'], kind=a['kind'], tags=a['concepts'],
            description='%s · %d 题 · 第 %d 版' % (a['lesson_id'],a['count'],a['revision'])))
        if a['kind']=='lesson':
            entry['final_status'] = ('已完成' if a['unit_id'] in done else
                                     '已跳过' if a['unit_id'] in state['skipped'] else '进行中')
        else:
            entry['final_status'] = '可回看'
        entries.append(entry)
        for previous in a.get('versions',[]):
            item = dict(entry, html_name=previous['filename'],kind='archive',final_status='旧版',
                        title=previous['title'], description='历史版本 · 可回看')
            entries.append(item)
    for legacy in state.get('legacy_pages', []):
        if legacy not in {e['html_name'] for e in entries} and (course.public/legacy).is_file():
            entries.append(html._entry_from_markdown(Path(legacy),dict(title=legacy,kind='archive',status='旧版')))
    page = html.render_index_page(course.name, entries, state)
    verify(course,'index.html',page,{p.name for p in files} | {'index.html'})
    files[course.public/'index.html'] = page


def save(course, state, files, *, activate=False):
    if activate and state.get('reserves'):
        followup.release(course, state, files, curriculum.decision(state))
    action = curriculum.refresh(state)
    index(course,state,files)
    course.commit(files,state)
    return action


def preview(course, args):
    """Rebuild an old manuscript without touching the published page, index or learning state."""
    raw = args.file.read_text(encoding='utf-8-sig')
    meta, body = html.parse_frontmatter(raw)
    if any(k.startswith('_') for k in meta):
        raise ValueError('内部字段不能写入讲稿')
    meta.update(standalone=True)
    renderer = html.MarkdownRenderer()
    content, headings = renderer.render(html.strip_leading_h1(body))
    if renderer.quiz_error:
        raise ValueError(renderer.quiz_error)
    page = html.render_lesson_page(meta,content,headings,course.name,quiz=renderer.quiz)
    dest = course.check(course.private/'previews'/uuid.uuid4().hex/(ident(args.file.stem)+'.html'))
    atomic(dest,page)
    result = verify_page.verify_file(dest)
    if not result['ok']:
        raise ValueError(str(result['errors']))
    return dict(preview=str(dest), published=False, warnings=result['warnings'])


def publish(course, args):
    reserving = getattr(args,'command',None) == 'reserve'
    raw = args.file.read_text(encoding='utf-8-sig')
    errors, notes, meta, content, headings, quiz = check_lesson.inspect_lesson(raw)
    if errors:
        raise ValueError(' / '.join(errors))
    if meta['course'] != course.name:
        raise ValueError('讲稿 course 与目标课程不一致')
    if any(k.startswith('_') or k in ('api_token','api_path','server_url','workspace') for k in meta):
        raise ValueError('请从讲稿移除接口配置、内部字段或凭据')
    kind = meta.get('kind','lesson')
    if kind not in ('lesson','practice','review','reteach'):
        raise ValueError('kind 无效')
    uid = curriculum.unit_id(meta.get('unit_id') or meta.get('parent_unit') or meta['unit'])
    aid = ident(str(meta.get('artifact_id') or args.file.stem))
    if aid.lower() == 'index':
        raise ValueError('index 是保留文件名')
    lesson_id = ident(str(meta.get('lesson_id') or aid))
    filename = aid + '.html'
    target = course.public/filename
    host = {'mode':args.mode,'capabilities':[], 'workspace':args.workspace or course.root.name}
    if args.mode in ('auto','dsh'):
        host = doctor(course,args,True)
    dsh = host['mode'] == 'dsh-plugin' and bool(host.get('base'))
    if args.remote and args.mode=='local':
        raise ValueError('远程交付请使用 DSH 或离线文件')
    if args.mode in ('auto','dsh') and not dsh and host['mode']!='course-server':
        notes.append('DSH 未能确认发布条件，已保留离线文件。宿主状态 '+host['mode'])
    local = args.mode == 'local' or (args.mode=='auto' and not dsh and not args.remote and host['mode']=='course-server')
    delivery = 'dsh' if dsh else 'local' if local else 'offline'
    caps = host['capabilities']
    with course.writing():
        state = course.get()
        pool = state.get('reserves', {})
        if reserving and (uid not in state['requirements'] or aid in state['artifacts'] or kind=='lesson'):
            raise ValueError('预留材料须使用新编号和已登记单元，不能预留正课')
        if not reserving and any(k.lower()==aid.lower() and not v.get('released') for k,v in pool.items()):
            raise ValueError('编号已预留')
        if state.get('fixed_route') and uid not in state['requirements']:
            raise ValueError('单元不在教学路线内 ' + uid)
        units = state['route']['units']
        if uid not in state['requirements']:
            units.append(dict(id=uid,title=meta['title']))
            state['route']['total_units'] = len(units)
            state['requirements'][uid] = []
        req = state['requirements'][uid]
        if len(req)>1 and not meta.get('concepts'):
            raise ValueError('多概念单元请写明 concepts')
        concepts = [ident(x) for x in html.as_list(meta.get('concepts'))] or req[:1] or [uid+'-core']
        for c in concepts:
            if any(c in arr for unit, arr in state['requirements'].items() if unit != uid):
                raise ValueError('概念已绑定其他单元 ' + c)
            if c not in req:
                if kind != 'lesson' or (state.get('fixed_concepts',{}).get(uid)):
                    raise ValueError('未知检测目标 ' + c)
                req.append(c)
        art = state['artifacts']
        old = art.get(aid)
        if old and (old['unit_id'],old['lesson_id'],old['kind']) != (uid,lesson_id,kind):
            raise ValueError('产物已绑定其他单元、课次或类型')
        if not old and (target.exists() or aid.lower() in [k.lower() for k in art]):
            raise ValueError('同名文件已存在，请更换 artifact_id 或先发布到预览目录')
        source = curriculum.sources(course,state,uid)
        build = digest([raw,template_id(),source,course.workspace_id,delivery,caps,host['workspace']])[:24]
        cache_hit = bool(old and old['build']==build and target.exists() and
                         old['html_digest']==digest(target.read_bytes()))
        files = {}
        if old and target.exists() and old['html_digest']!=digest(target.read_bytes()):
            raise ValueError('现有 HTML 已在发布流程外修改，请先保留并核对原件')
        if cache_hit and args.copy_source:
            dest = course.public/(aid+'.md')
            if not dest.exists():
                files[dest] = raw
            elif dest.read_text(encoding='utf-8-sig') != raw:
                raise ValueError('请先核对课程中的同名讲稿')
        if cache_hit and args.action_id:
            action = curriculum.decision(state)
            if (action['action_id'] != args.action_id or old['purpose'] != action['kind']
                    or old['unit_id'] != action['unit_id']
                    or not set(action['target_concept_ids']).issubset(old['concepts'])
                    or (action['expected_count'] and old['count'] != action['expected_count'])):
                raise ValueError('下一步决策已变化或目标不匹配')
            if any((course.private/'attempts').glob(old['sheet']+'.json')) or any(
                    (course.private/'attempts').glob(old['sheet']+'-*.json')):
                raise ValueError('此题卡已使用，请换新题')
            old.update(generation=len(state['grades']),grade_context=digest(state['grades']))
            save(course,state,files)
        elif not cache_hit:
            rev = old['revision']+1 if old else 1
            versions = list(old['versions']) if old else []
            if old and target.exists():
                archive = aid+'-v'+str(rev-1)+'.html'
                if (course.public/archive).exists():
                    raise ValueError('旧版文件名冲突 ' + archive)
                files[course.public/archive] = target.read_text(encoding='utf-8')
                versions.append(dict(filename=archive,title=old['title']))
            count = len(quiz['questions'])
            obj = dict(artifact_id=aid, lesson_id=lesson_id, unit_id=uid, concepts=concepts,
                       title=meta['title'], filename=filename, revision=rev, build=build,
                       count=count, kind=kind, versions=versions, generation=len(state['grades']),
                       grade_context=digest(state['grades']))
            sheet = assessment.make_sheet(state,meta,quiz,obj,rev)
            purpose = meta.get('purpose') or (kind if kind in ('lesson','reteach') else sheet['kind'])
            if purpose not in ('lesson','reteach','review','practice','variant','first','prerequisite','missing'):
                raise ValueError('purpose 无效')
            if purpose in ('missing','prerequisite','reteach','practice') and sheet['kind']!='practice':
                raise ValueError('补答、先修、补讲与练习不能代替独立检测')
            if purpose in ('first','variant','review') and (sheet['kind'] != purpose or sheet['mode']!='assessment'):
                raise ValueError('独立检测的类型和模式不匹配')
            action = curriculum.decision(state)
            if args.action_id and (action['action_id']!=args.action_id or purpose!=action['kind']
                    or uid!=action['unit_id'] or not set(action['target_concept_ids']).issubset(concepts)):
                raise ValueError('下一步决策已变化或目标不匹配')
            if (not reserving and purpose == action['kind'] and action['unit_id']==uid and purpose!='lesson'
                    and set(action['target_concept_ids']).issubset(concepts) and action['expected_count']!=count):
                raise ValueError('实际题数与决策不符，期望 %d 题' % action['expected_count'])
            obj.update(purpose=purpose, prepared=meta.get('prepared') is True, sheet=assessment.key_for(sheet))
            if obj['sheet'] in state['sheets']:
                raise ValueError('重复使用题卡版本')
            if not reserving and any(v['sheet']==obj['sheet'] for v in pool.values()):
                raise ValueError('题卡版本已预留')
            if not reserving and pool:
                prompts = set(followup.fingerprints(sheet))
                if any(not v.get('released') and prompts.intersection(v['prompts']) for v in pool.values()):
                    raise ValueError('题干与私有预留材料重复，请换题')
            if not reserving:
                state['sheets'][obj['sheet']] = digest(sheet)
            files[course.private/'sheets'/(obj['sheet']+'.json')] = dumps(sheet)
            files[course.private/'sources'/(aid+'@'+str(rev)+'.md')] = raw
            if args.copy_source and args.file.resolve() != (course.public/(aid+'.md')).resolve():
                dest = course.public/(aid+'.md')
                if dest.exists() and dest.read_text(encoding='utf-8-sig') != raw:
                    if not old or digest(dest.read_text(encoding='utf-8-sig')) != old.get('source_digest'):
                        raise ValueError('请先核对课程中的同名讲稿')
                files[dest] = raw
            obj['source_digest'] = digest(raw)
            meta.update(_sheet=sheet, _cid=state['course_id'],_position=state['course_id']+'/'+aid,
                        _build=build, _transport='v1' if dsh and 'answers-v2' not in caps else 'v2',
                        _events='events' in caps, _questions='questions' in caps, _results=local or 'results' in caps,
                        standalone=delivery=='offline')
            meta['sources'] = html.as_list(meta.get('sources')) + [
                ' · '.join(str(s[k]) for k in ('edition','chapter','locator','scope')) for s in source]
            page = html.render_lesson_page(meta,content,headings,course.name,quiz=quiz,
                        api_path='/teacher/api/answers' if dsh else '/api/answers', workspace=host['workspace'])
            if delivery=='offline':
                page = page.replace('<span>'+html.html.escape(course.name)+'</span></div>',
                                    '<a href="index.html">'+html.html.escape(course.name)+'</a></div>',1)
            verify(course,filename,page,{'index.html',filename})
            obj['html_digest'] = digest(page.encode())
            if reserving:
                private = followup.reserve(course,state,obj,sheet,page,raw,args.window,args.error_type,delivery)
                if private:
                    save(course,state,private)
                return dict(reserved=aid, duplicate=not private, revision=state["revision"])
            art[aid] = obj
            files[target] = page
            if dsh:
                state['private_only'] = True
            save(course,state,files)
        elif files or not (course.public/'index.html').exists() or curriculum.decision(state) != state['mastery']['next_action']:
            save(course,state,files)
    link = None
    if dsh or local:
        base = host['base']+'/' if dsh else server(course)
        url = base + quote(filename)
        try:
            token = get_token(args) if dsh and base.startswith(args.dsh_url.rstrip('/')+'/') else ''
            with (dsh_host.authorized_get(url,token) if token else urlopen(url,timeout=4)) as response:
                fetched = response.read(verify_page.MAX_FILE_BYTES+1)
                if response.status==200 and response.url==url and digest(fetched)==art[aid]['html_digest']:
                    link = url
                else:
                    notes.append('访问到的页面版本不符，请检查工作区和公共前缀')
        except (OSError,ValueError):
            notes.append('地址未验证，请使用本地文件或复查登录')
        if dsh:
            cache = course.private/'host-cache.json'
            if not link:
                cache.unlink(missing_ok=True)
            elif not host['cached']:
                atomic(cache,dumps(host))
    return dict(guide=teaching.navigation(meta,headings,len(quiz['questions']),delivery,link),
                file=str(target), index=str(course.public/'index.html'), link=link,
                delivery=delivery, host=host['mode'], build=build, sheet=art[aid]['sheet'],
                cached=cache_hit, host_cached=host.get('cached',False), notes=notes, revision=state['revision'])

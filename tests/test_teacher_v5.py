"""Synthetic data only. CLI integration, failure recovery, material scope, HTTP binding."""
import copy
import json
import os
import sys
import tempfile
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import assessment as ev, curriculum, teacher, course_server, state_store as store, publication, dsh_host

EX = Path(__file__).resolve().parents[1]/'examples'/'408'
LESSON = 'unit-01-01'


class Session(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()/'Teacher_skill 试课'
        self.root.mkdir()
        self.c = store.Course(self.root,'操作系统')
        self.cli('init','--route',EX/'route.json')

    def cli(self, cmd, *args):
        return teacher.execute(teacher.parser().parse_args(
            [cmd,'--course','操作系统','--workspace-root',str(self.root),*map(str,args)]))

    def publish(self, name=LESSON, *args):
        path = name if isinstance(name,Path) else EX/(name+'.md')
        return self.cli('publish','--file',path,'--mode','offline',*args)

    def sheet(self, name=LESSON):
        key=self.c.get()['artifacts'][name]['sheet']
        return store.read(self.c.private/'sheets'/(key+'.json'))

    def payload(self,name=LESSON):
        sheet=self.sheet(name)
        data={k:sheet[k] for k in ev.BINDINGS}
        data.update(submission_id=uuid.uuid4().hex,schema=ev.ANSWERS,answers=[
            dict(question_id=p['question_id'],part_id=p['part_id'],attempt=1,value=p['answer'],
                 **dict.fromkeys(ev.FLAGS,False)) for p in sheet['parts']])
        return data

    def grade(self, data, result='pass', expected=None, **extra):
        marks={a['question_id']+'/'+a['part_id']:dict(result=result,reason='已核对测试条件')
               for a in data['answers']}
        f=self.root/'marks.json'
        f.write_text(store.dumps(dict(marks=marks,transfer_checked=extra.pop('transfer_checked',True),**extra)),encoding='utf-8')
        if expected is None:
            expected=self.c.get()['revision']
        return self.cli('grade','--file',f,'--submission-id',data['submission_id'],'--expected-revision',expected)

    def attempt(self,name=LESSON,result='pass'):
        self.publish(name)
        data=self.payload(name)
        ev.receive(self.c,data)
        return self.grade(data,result)

    def test_preview_does_not_replace_legacy_links(self):
        f=Path(self.publish()['file'])
        before={p:p.read_bytes() for p in (f,self.c.state,self.c.public/'index.html')}
        result=self.cli('preview','--file',EX/(LESSON+'.md'))
        self.assertTrue(Path(result['preview']).is_file())
        for p,raw in before.items():
            self.assertEqual(raw,p.read_bytes())

    def test_51_missing_regrade_and_archived_sheet(self):
        self.publish()
        data=self.payload()
        data['answers'][2]['value']=''
        sid=data['submission_id']
        ev.receive(self.c,data)
        def lookup():
            return self.cli('answers','--submission-id',sid)['pending'][0]
        self.assertEqual(lookup()['parts'][2]['status'],'missing')
        self.assertEqual(lookup()['parts'][1]['grading_status'],'pending')
        first=self.grade(data,'partial')
        got=lookup()
        self.assertEqual(got['graded'],first['grade_id'])
        self.assertEqual(got['parts'][1]['result'],'partial')
        self.assertEqual(got['parts'][2]['result'],'missing')
        self.assertEqual(got['parts'][2]['submission_status'],'missing')
        self.assertTrue(all(p['status']==p['grading_status']=='graded' for p in got['parts']))
        second=self.grade(data,'fail',replaces=first['grade_id'],reason='复核判据')
        self.assertEqual(lookup()['graded'],second['grade_id'])
        self.assertEqual(lookup()['parts'][1]['result'],'fail')
        self.assertIn('需纠正',ev.feedback(self.c,data)['feedback'])
        source=self.root/'revision.md'
        source.write_text((EX/(LESSON+'.md')).read_text(encoding='utf-8')+'\n',encoding='utf-8')
        self.publish(source)
        self.assertTrue(lookup()['archived'])
        self.assertEqual(lookup()['parts'][1]['result'],'fail')
        self.assertEqual(self.cli('answers')['pending'],[])

    def test_51_teacher_observations_cannot_promote(self):
        self.publish()
        data=self.payload()
        ev.receive(self.c,data)
        for flag in ('unknown','assisted'):
            marks={p['id']:dict(result='pass',reason='另有帮助或表现无法观察',evidence=flag) for p in self.sheet()['parts']}
            event,_=ev.grade(self.c,self.c.get(),data['submission_id'],marks,self.c.get()['revision'])
            self.assertTrue(all(not p['independent'] for p in event['results'].values()))

    def test_R01_init_is_idempotent(self):
        self.publish()
        a=self.cli('prepare','--unit','1')
        self.assertIsNone(a['level'])
        self.assertEqual(a['next']['href'],LESSON+'.html')
        self.assertEqual(len(a['concepts']),4)
        self.assertTrue(self.cli('init')['reused'])
        self.assertFalse(self.cli('next')['missing'])

    def test_R02_missing_and_grade_replay(self):
        self.publish()
        data=self.payload()
        data['answers'][2]['value']=' '
        ev.receive(self.c,data)
        x=self.grade(data)
        self.assertEqual(x['results']['Q2/process'],'pass')
        self.assertEqual(x['next']['missing'],['Q2/why'])
        self.assertEqual(x['next'],self.cli('next'))
        self.assertTrue(self.grade(data,expected=0)['duplicate'])
        self.assertEqual(self.c.get()['revision'],x['revision'])
        self.assertEqual(self.cli('answers')['pending'],[])

    def test_R03_assistance_practice_and_order(self):
        self.publish()
        data=self.payload()
        data['answers'][1][ev.FLAGS[0]]=True
        ev.receive(self.c,data)
        self.assertEqual(self.grade(data)['next']['kind'],'first')
        self.attempt('practice-control')
        self.attempt('variant-01')
        c=self.c.get()['mastery']['concepts']['夺回控制权']
        self.assertFalse(c.get('advance_ready'))
        self.assertFalse(c.get('first_pass_at'))

    def test_R04_required_concepts_and_review(self):
        for n in range(1,5):
            self.assertEqual(self.attempt('unit-01-%02d'%n)['next']['kind'],'variant')
            r=self.attempt('variant-%02d'%n)
            if n < 4:
                self.assertEqual(r['completed'],[])
                self.assertEqual(r['next']['target_concept_ids'],[self.c.get()['requirements']['U1'][n]])
        self.assertEqual(r['completed'],['U1'])
        self.assertEqual(r['next']['unit_id'],'U2')
        self.assertEqual(curriculum.decision(self.c.get(),'2099-01-01')['kind'],'review')
        r=self.attempt('review-01','fail')
        self.assertEqual(r['completed'],[])
        self.assertEqual(r['next']['kind'],'reteach')
        self.assertTrue(self.c.get()['mastery']['concepts']['夺回控制权']['recheck'])

    def test_R06_counts_and_practice_link(self):
        a=self.attempt(LESSON,'partial')['next']
        self.assertEqual(a['kind'],'practice')
        self.assertIsNone(a['href'])
        self.assertEqual(a['expected_count'],2)
        self.publish('practice-control','--action-id',a['action_id'])
        page=(self.c.public/'index.html').read_text(encoding='utf-8')
        self.assertIn('计划 17 · 已生成 1 · 已完成 0',page)
        self.assertIn('primary-next" href="practice-control.html"',page)
        self.assertEqual(self.cli('next')['href'],'practice-control.html')
        self.assertEqual(self.cli('next')['expected_count'],2)
        self.assertEqual(page.count('class="btn btn-primary primary-next"'),1)

    def test_R07_parallel_receipts(self):
        self.publish()
        path=self.root/'unit2.md'
        raw=(EX/(LESSON+'.md')).read_text(encoding='utf-8')
        path.write_text(raw.replace('U1','U2').replace('夺回控制权','另一个概念').replace(LESSON,'unit2'),
                        encoding='utf-8')
        self.publish(path)
        x,y=self.payload(),self.payload('unit2')
        with patch.object(ev,'now',return_value='2026-01-01T00:00:00+00:00'):
            with ThreadPoolExecutor(max_workers=4) as pool:
                records=list(pool.map(lambda data:ev.receive(self.c,data),[x,y,x,y]))
        self.assertEqual(sum(r['duplicate'] for r in records),2)
        self.assertEqual(len(self.cli('answers')['pending']),2)
        x['answers'][1]['value']='别人'
        with self.assertRaises(ValueError):
            ev.receive(self.c,x)

    def test_R08_archived_sheet_and_invalid_version(self):
        self.publish()
        data=self.payload()
        new=self.root/'new.md'
        new.write_text((EX/(LESSON+'.md')).read_text(encoding='utf-8').replace('日志记录','记录显示'),encoding='utf-8')
        self.publish(new)
        self.assertTrue((self.c.public/(LESSON+'-v1.html')).exists())
        ev.receive(self.c,data)
        self.assertTrue(self.cli('answers')['pending'][0]['archived'])
        for k in ['unit_id','course_id','workspace_id','sheet_revision','mode','kind','lesson_id']:
            with self.assertRaises(ValueError):
                ev.receive(self.c,dict(data,**{k:999}))

    def test_R10_local_sources(self):
        a=self.publish()
        self.assertFalse((self.c.public/(LESSON+'.md')).exists())
        self.assertTrue(self.publish()['cached'])
        self.assertTrue(Path(a['index']).is_relative_to(self.root))
        self.assertEqual(len(list(self.root.parent.iterdir())),1)
        with self.assertRaises(ValueError):
            store.Course(self.root,'../test')

    def test_R11_redo_after_interrupted_grade(self):
        self.publish()
        data=self.payload()
        ev.receive(self.c,data)
        original=store.atomic
        def interrupt(p,content):
            if p==self.c.state:
                raise OSError('disk interruption')
            original(p,content)
        with patch.object(store,'atomic',side_effect=interrupt),self.assertRaises(OSError):
            self.grade(data)
        self.assertTrue(self.c.pending.exists())
        self.cli('recover')
        self.assertTrue(self.grade(data)['duplicate'])
        self.assertEqual(self.c.get()['mastery']['concepts']['夺回控制权']['attempts'],1)

    def test_R11_migrate_keeps_unknowns_deduplicates_and_backs_up(self):
        prior={'meta':{'version':'4.3.3','name':'操作系统'},'extra':[1,2], 'mastery':{
            'concepts':{'过往':dict(level=3,last_error='旧记录',advance_ready=True)}}}
        self.c.state.write_text(store.dumps(prior),encoding='utf-8')
        ans=self.c.public/'answers'
        ans.mkdir()
        for path in ['latest.json','01-012.json']:
            (ans/path).write_text('{"answers":[]}',encoding='utf-8')
        result=self.cli('migrate','--dry-run')
        self.assertEqual(result['legacy_answers'],1)
        self.assertFalse(Path(result['backup']).exists())
        result=self.cli('migrate','--apply')
        self.assertEqual(store.read(Path(result['backup'])/'learning-state.json'),prior)
        state=self.c.get()
        self.assertEqual(state['extra'],[1,2])
        self.assertEqual(state['mastery']['concepts']['过往']['level'],3)
        self.assertFalse(state['mastery']['concepts']['过往']['advance_ready'])
        self.assertEqual(self.cli('migrate','--apply')['changes'],[])
        self.assertEqual(self.cli('answers','--legacy')['assistance'],'unknown')

    def test_corrupt_state_never_reset(self):
        self.c.state.write_text('{',encoding='utf-8')
        with self.assertRaises(ValueError):
            self.cli('init')
        self.assertEqual(self.c.state.read_text(),'{')

    def test_R13_material_scope_and_change(self):
        f=self.root/'manifest.json'
        doc=self.root/'notes.txt'
        doc.write_text('A',encoding='utf-8')
        page=dict(unit=1,chapter='3',locator='p4',summary_only=True,verified=True)
        def push():
            f.write_text(store.dumps([dict(id='book',file=doc.name,edition='A',pages=[page])]),encoding='utf-8')
            self.cli('materials','--file',f)
        with self.assertRaises(ValueError):
            push()
        page.update(verified=False)
        push()
        self.assertEqual(self.cli('prepare')['sources'][0]['scope'],'仅摘要')
        page.update(summary_only=False,rendered=True)
        push()
        self.assertIn('未阅读',self.cli('prepare')['sources'][0]['scope'])
        page.update(read=True,verified=True,conflict=True)
        with self.assertRaises(ValueError):
            push()
        page.update(conflict=False)
        push()
        self.assertEqual(self.cli('prepare')['sources'][0]['scope'],'已核验')
        doc.write_text('AB')
        self.assertIn('需重读',self.cli('prepare')['sources'][0]['scope'])
        push()
        self.assertIn('未阅读',self.cli('prepare')['sources'][0]['scope'])

    def test_skip_no_credit(self):
        self.cli('skip','--unit','1')
        self.assertEqual(self.cli('next')['unit_id'],'U2')
        self.assertFalse(curriculum.completed(self.c.get()))
        self.cli('resume','--unit','1')
        self.assertEqual(self.cli('next')['unit_id'],'U1')

    def test_regrade_audited_without_double_count(self):
        self.publish()
        data=self.payload()
        ev.receive(self.c,data)
        with self.assertRaises(ValueError):
            self.grade(data,expected=0)
        g=self.grade(data,'fail')
        with self.assertRaises(ValueError):
            self.grade(data)
        new=self.grade(data,replaces=g['grade_id'],reason='核对题设后纠正')
        self.assertEqual(new['next']['kind'],'variant')
        self.assertEqual(len(list((self.c.private/'grades').glob('*.json'))),2)
        self.assertEqual(self.c.get()['mastery']['concepts']['夺回控制权']['attempts'],1)

    def test_three_failures_pause(self):
        for name in [LESSON,'practice-control','variant-01']:
            result=self.attempt(name,'fail')
        self.assertEqual(result['next']['kind'],'prerequisite')

    def test_grade_requires_independent_variant_and_human_check(self):
        self.attempt()
        self.publish('variant-01')
        data=self.payload('variant-01')
        ev.receive(self.c,data)
        self.grade(data,transfer_checked=False)
        self.assertFalse(self.c.get()['mastery']['concepts']['夺回控制权']['advance_ready'])

    def test_bad_publish_keeps_last_page(self):
        p=Path(self.publish()['file'])
        before=p.read_bytes()
        bad=self.root/'bad.md'
        bad.write_text('bad')
        with self.assertRaises(ValueError):
            self.publish(bad)
        self.assertEqual(before,p.read_bytes())

    def test_invalid_part_or_assistance(self):
        self.publish()
        for k,v in [('hint_used_before_submit',None),('value','Z'),('attempt',0),('part_id','X')]:
            x=self.payload()
            x['answers'][0][k]=v
            with self.assertRaises(ValueError):
                ev.receive(self.c,x)

    def test_local_http_submit_feedback_and_private_files(self):
        self.publish()
        handler=type('Course',(course_server.CourseHandler,),dict(answer_dir=self.c.public/'answers',course=self.c.name))
        server=course_server.ThreadingHTTPServer(('127.0.0.1',0),handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base='http://127.0.0.1:%s/'%server.server_port
        def post(url,obj):
            request=Request(base+'api/'+url,data=store.dumps(obj).encode(),headers={'Content-Type':'application/json'})
            with urlopen(request,timeout=3) as r:
                return json.load(r)
        data=self.payload()
        self.assertEqual(post('answers',data)['submission_id'],data['submission_id'])
        self.assertEqual(post('results',data)['status'],'pending')
        self.grade(data)
        feedback=post('results',data)['feedback']
        self.assertIn('第 2 题 · 第 2 问',feedback)
        self.assertNotIn('Q2/why',feedback)
        for path in ['answers/','answers/latest.json','api/answers/latest','%2e%2e/teachers/','example.md']:
            with self.assertRaises(HTTPError):
                urlopen(base+path,timeout=3)
        self.assertTrue(Path(self.cli('export')['export']).exists())


    def test_bridge_session_notifications_fallback_and_questions(self):
        from scripts.dsh_bridge import Bridge
        self.publish()
        data=self.payload()
        events=[]
        def notify(event):
            events.append(event)
            if len(events)==1:
                raise TimeoutError()
            return True
        bridge=Bridge(self.c,'authorized',notify,lambda q:q['lesson_id']+' 回复')
        self.assertEqual(set(bridge.capabilities()),{'answers-v2','events','results','questions'})
        self.assertFalse(bridge.dispatch('answers',data)['notified'])
        self.assertTrue(bridge.dispatch('answers',data)['notified'])
        self.assertTrue(bridge.dispatch('answers',data)['duplicate'])
        self.assertEqual(len(events),2)
        self.assertEqual(events[0],events[1])
        self.assertEqual(bridge.dispatch('results',data)['status'],'pending')
        self.grade(data)
        self.assertEqual(bridge.dispatch('results',data)['status'],'graded')
        self.assertIn('U1-L01',bridge.dispatch('questions',dict(data,text='为什么？'))['answer'])
        with self.assertRaises(ValueError):
            Bridge(self.c,'different').dispatch('results',data)

    def test_prepublished_variant_can_be_bound_once(self):
        self.publish('variant-01')
        a=self.attempt()['next']
        self.assertEqual(a['kind'],'variant')
        self.publish('variant-01','--action-id',a['action_id'])
        self.assertEqual(self.cli('next')['href'],'variant-01.html')

    def test_host_public_subpath_and_wrong_build(self):
        from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
        from urllib.parse import unquote
        folder=self.c.public
        calls=[]
        class Fake(BaseHTTPRequestHandler):
            stale=False
            def do_GET(self):
                route=unquote(self.path)
                if route=='/app/teacher/api/health':
                    calls.append('health')
                    output=store.dumps(dict(ok=True,plugin=dsh_host.PLUGIN_NAME,version='1',
                                      capabilities=['answers-v2','events','questions','results'],
                                      workspaces=['example'])).encode()
                elif route.startswith('/app/teacher/example/操作系统/'):
                    output=b'<html>wrong</html>' if self.stale else (folder/Path(route).name).read_bytes()
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header('Content-Length',str(len(output)))
                self.end_headers()
                self.wfile.write(output)
        server=ThreadingHTTPServer(('127.0.0.1',0),Fake)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url='http://127.0.0.1:%d/app'%server.server_port
        def publish():
            with patch.dict(os.environ,{'DSH_HOME':str(self.root/'fake')}):
                return self.cli('publish','--file',EX/(LESSON+'.md'),'--mode','dsh','--public-base',url,
                                '--dsh-url',url,'--workspace','example')
        result=publish()
        self.assertTrue(result['link'].startswith(url+'/teacher/example/'))
        self.assertTrue(publish()['host_cached'])
        self.assertEqual(len(calls),1)
        Fake.stale=True
        self.assertIsNone(publish()['link'])
        self.assertFalse(publish()['host_cached'])
        self.assertEqual(len(calls),2)

    def test_identical_answers_different_ids(self):
        self.publish()
        data=self.payload()
        ev.receive(self.c,data)
        x=ev.receive(self.c,dict(data,submission_id='different'))
        self.assertTrue(x['duplicate'])
        self.assertEqual(x['submission_id'],data['submission_id'])

    def test_out_of_order_grading(self):
        self.publish()
        self.publish('unit-01-02')
        a,b=self.payload(),self.payload('unit-01-02')
        ev.receive(self.c,a)
        ev.receive(self.c,b)
        self.grade(b)
        self.grade(a)
        self.assertEqual(len(self.c.get()['mastery']['concepts']),2)

    def test_duplicate_or_malformed_question_rejected(self):
        with self.assertRaises(ValueError):
            ev.flatten([{'id':'Q1','parts':[{'id':'x'},{'id':'x'}]}])

    def test_edited_submission_cannot_count_twice(self):
        self.publish()
        a=self.payload()
        a['answers'][0]['value']='A'
        ev.receive(self.c,a)
        self.grade(a)
        b=self.payload()
        ev.receive(self.c,b)
        r=self.grade(b)
        self.assertEqual(r['next']['kind'],'first')
        self.assertFalse(self.c.get()['mastery']['concepts']['夺回控制权']['advance_ready'])

    def test_editorial_change_alone_not_transfer(self):
        self.attempt()
        text=(EX/(LESSON+'.md')).read_text(encoding='utf-8')
        text=text.replace('kind: lesson','kind: practice\nchanged_condition: 数字改变').replace(LESSON,'same')
        text=text.replace('assessment_kind: first','assessment_kind: variant')
        f=self.root/'same.md'
        f.write_text(text,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'题数'):
            self.publish(f)


class Host(unittest.TestCase):
    def test_R09_statuses(self):
        for code,expected in [(401,'auth-required'),(403,'forbidden'),(404,'route-unknown')]:
            with patch.object(dsh_host,'urlopen',side_effect=HTTPError('x',code,'',{},None)):
                data=dsh_host.detect('os','ws','https://example.org/base')
                self.assertEqual(data['mode'],'dsh-'+expected)
                self.assertFalse(data['install_required'])

    def test_R09_retry_once_and_redact_registry(self):
        health={'ok':True,'plugin':dsh_host.PLUGIN_NAME,'workspaces':['ws','someone-else'],'token':'private'}
        with patch.object(dsh_host,'_json_get',side_effect=[{'_status':'auth-required'},health]) as get:
            result=dsh_host.detect('os','ws','https://example.org/app',public_base='https://host/dsh',token='secret')
        self.assertEqual(get.call_count,2)
        self.assertEqual(result['share_link'],'https://host/dsh/teacher/ws/os/index.html')
        self.assertNotIn('private',str(result))
        self.assertNotIn('someone-else',str(result))

"""5.1 contracts across subjects and prior sheet revisions."""
import json
import re
import tempfile
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import patch
from scripts import assessment, check_lesson, classroom, demo, lesson_html, teacher, teaching, state_store as store, usage_report, evaluate_course


def call(*params):
    return teacher.execute(teacher.parser().parse_args(list(map(str,params))))


class TeachingTests(unittest.TestCase):
    def test_fallback_explicit_exam_and_profile(self):
        general=call('plan','--subject','未分类的专业')['teaching']
        self.assertEqual(general['task'],'general')
        self.assertFalse(general['exam'])
        self.assertEqual(call('plan','--subject','历史')['teaching']['task'],'evidence')
        self.assertEqual(call('plan','--subject','英语','--task','create','--exam')['teaching']['task'],'create')
        self.assertTrue(call('plan','--subject','英语','--exam')['teaching']['exam'])
        self.assertNotIn('408',json.dumps(general,ensure_ascii=False))

    def test_course_unit_and_local_override(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            params=['--course','读写','--workspace-root',t]
            route=root/'course.json'
            route.write_text(json.dumps(dict(teaching=dict(subject='语文',exam=True),
                units=[dict(id='U1'),dict(id='U2',teaching=dict(task='create'))])))
            self.assertEqual(call('init',*params,'--route',route)['teaching']['task'],'evidence')
            self.assertEqual(call('prepare',*params,'--unit','U1')['teaching']['task'],'evidence')
            self.assertEqual(call('prepare',*params,'--unit','U2')['teaching']['task'],'create')
            tmp=call('prepare',*params,'--unit','U2','--task','recall','--level','advanced','--no-exam')['teaching']
            self.assertEqual((tmp['task'],tmp['level'],tmp['exam']),('recall','advanced',False))
            original=call('prepare',*params,'--unit','U2')['teaching']
            self.assertTrue(original['exam'])
            self.assertEqual(original['task'],'create')

    def test_bad_unit_config_no_state_written(self):
        with tempfile.TemporaryDirectory() as t:
            route=Path(t)/'route.json'
            route.write_text('{"units":[{"teaching":{"task":"typo"}}]}')
            with self.assertRaises(ValueError):
                call('init','--course','X','--workspace-root',t,'--route',route)
            self.assertFalse(store.Course(t,'X').state.exists())

    def test_free_course_and_publish_single_render(self):
        with tempfile.TemporaryDirectory() as t:
            params=['--course',demo.SAMPLES['math'],'--workspace-root',t]
            call('init',*params,'--task','reason','--level','beginner')
            original=lesson_html.MarkdownRenderer.render
            seen=[]
            def count(*args,**kw):
                seen.append(1)
                return original(*args,**kw)
            with patch.object(lesson_html.MarkdownRenderer,'render',count):
                report=call('publish',*params,'--mode','offline','--file',demo.BASE/'subjects/math/lesson.md')
            self.assertEqual(len(seen),1)
            self.assertEqual(report['guide']['questions'],2)
            self.assertIsNone(report['guide']['verified_link'])
            self.assertIn('导出',report['guide']['submit'])
            self.assertIn('围栏',report['guide']['first_step'])
            self.assertEqual(call('prepare',*params)['teaching']['level'],'beginner')

    def test_short_table_and_escaped_pipe(self):
        renderer=lesson_html.MarkdownRenderer()
        text,_=renderer.render("A\\|B | C\n:-|--:\n1|2")
        self.assertIn('text-align:right',text)
        self.assertIn('A|B',text)
        self.assertNotIn('<table>',renderer.render("```text\nA|B\n-|-\n1|2\n```")[0])
        errors,_=check_lesson.check("a|b|c\n-|-\n1|2")
        self.assertTrue(any('列数' in e for e in errors))

    def test_experiment_and_gantt(self):
        cases=[dict(label=s,result='<b>',why='x',grid=[1,2]) for s in ('a','b')]
        page=classroom.render_block('experiment',json.dumps(dict(title='<script>',cases=cases)))
        self.assertNotIn('<script>',page)
        self.assertIn('&lt;b&gt;',page)
        self.assertIn('type="range"',page)
        bad=[dict(title='t',segments=[dict(label='a',duration=n)]) for n in (True,-2,0,1.2)]
        for spec in bad:
            with self.assertRaises(ValueError):
                classroom.render_block('gantt',json.dumps(spec))
        for obj in ([cases[0]]*2,[cases[0],dict(cases[1],grid=[2,999])]):
            with self.assertRaises(ValueError):
                classroom.render_block('experiment',json.dumps(dict(title='t',cases=obj)))
        bars=classroom.render_block('gantt',json.dumps(dict(title='t',start=5,segments=[
            dict(label='X',duration=6),dict(label='Y',duration=2),dict(label='Z',duration=1)])))
        self.assertIn('6fr 2fr 1fr',bars)
        self.assertIn('13–14',bars)

    def test_rr_proportions_and_wait_for_all_six_quanta(self):
        source=(demo.BASE/'subjects/scheduling/lesson.md').read_text(encoding='utf-8')
        cases=json.loads(re.findall(r'```experiment\n(.*?)\n```',source,re.S)[-1])['cases']
        self.assertEqual(len(cases),6)
        for quantum,case in enumerate(cases,1):
            ready=deque('A')
            jobs={'A':6,'B':2,'C':1}
            clock=0
            end={}
            for seg in case['segments']:
                k=ready.popleft()
                length=min(quantum,jobs[k])
                self.assertEqual((seg['label'],seg['duration']),(k,length))
                for name,at in [('B',1),('C',3)]:
                    if clock<at<=clock+length:
                        ready.append(name)
                clock+=length
                jobs[k]-=length
                if jobs[k]:
                    ready.append(k)
                else:
                    end[k]=clock
            self.assertFalse(ready)
            self.assertEqual(clock,9)
            a,b,c=end['A']-6,end['B']-3,end['C']-4
            self.assertIn(f'{a}、{b}、{c}。平均等待 {a+b+c}/3',case['result'])

    def test_all_sample_pairs(self):
        checked=set()
        with tempfile.TemporaryDirectory() as t:
            for name,course in demo.SAMPLES.items():
                if name=='408':
                    continue
                with self.subTest(name=name):
                    for path in (demo.BASE/'subjects'/name).glob('*.md'):
                        self.assertEqual(check_lesson.check(path.read_text(encoding='utf-8')),([],[]))
                    self.assertEqual(demo.build(t,subject=name)['href'],'lesson.html')
                    params=['--course',course,'--workspace-root',t]
                    checked.add(call('prepare',*params)['teaching']['task'])
                    c=store.Course(t,course)
                    for sheet_id in ('lesson','transfer'):
                        sheet=store.read(c.private/'sheets'/(sheet_id+'@1.json'))
                        data={k:sheet[k] for k in assessment.BINDINGS}
                        data.update(schema=assessment.ANSWERS,submission_id='trial-'+sheet_id,answers=[
                            dict(question_id=p['question_id'],part_id=p['part_id'],attempt=1,value=p['answer'],
                                 **dict.fromkeys(assessment.FLAGS,False)) for p in sheet['parts']])
                        f=Path(t)/'payload.json'
                        f.write_text(store.dumps(data),encoding='utf-8')
                        call('submit',*params,'--file',f)
                        marks={p['id']:dict(result='pass',reason='模拟通过') for p in sheet['parts']}
                        f.write_text(store.dumps(dict(marks=marks,transfer_checked=True)),encoding='utf-8')
                        report=call('grade',*params,'--file',f,'--submission-id',data['submission_id'],
                                    '--expected-revision',c.get()['revision'])
                        if sheet_id=='lesson':
                            self.assertEqual(report['next']['href'],'transfer.html')
                            self.assertFalse(report['completed'])
                        else:
                            self.assertIn('U1',report['completed'])
        self.assertEqual(checked,set(teaching.PROFILES)-{'general'})

    def test_cli_legacy_state_keeps_sheet(self):
        with tempfile.TemporaryDirectory() as t:
            demo.build(t,subject='math')
            c=store.Course(t,demo.SAMPLES['math'])
            state=c.get()
            state['meta']['version']=state['mastery']['version']='5.0.0'
            del state['route']['teaching']
            c.state.write_text(store.dumps(state),encoding='utf-8')
            before=c.state.read_bytes()
            params=['--course',c.name,'--workspace-root',t]
            self.assertFalse(call('migrate',*params,'--dry-run')['applied'])
            self.assertEqual(call('prepare',*params)['teaching']['task'],'general')
            self.assertEqual(before,c.state.read_bytes())
            call('sync',*params)
            self.assertEqual(store.read(c.state)['meta']['version'],store.VERSION)
            self.assertEqual(c.get()['sheets'],state['sheets'])

    def test_stage_metrics_and_missing(self):
        rows=[dict(event_id='a',stage='publish',model_calls=2,cost=0.05,currency='unit'),
              dict(event_id='b',stage='grade',model_calls=1)]
        report=usage_report.summarize(rows)
        self.assertEqual(report['totals']['model_calls'],3)
        self.assertIsNone(report['totals']['cost'])
        self.assertIsNone(report['totals']['total_tokens'])
        self.assertEqual(report['stages']['publish']['cost'],0.05)
        for invalid in [rows[0],dict(rows[1],cost=5,currency='other'),dict(rows[1],model_calls=True),
                        dict(rows[1],answer='unexpected')]:
            with self.assertRaises(ValueError):
                usage_report.summarize([rows[0],invalid])
        event=dict(rows[1],uncached_input_tokens=42,cache_read_tokens=40,output_tokens=3,cache_write_tokens=10)
        self.assertEqual(usage_report.summarize([event])['totals']['total_tokens'],85)

    def test_followup_groups_keep_unknown(self):
        row=dict(case='text',variant='A',start='unknown',temperature='warm',day_7='assisted')
        result=evaluate_course.summarize([row])[0]
        self.assertEqual(result['day_7']['valid'],0)
        self.assertEqual(result['reteach_transfer']['unknown'],1)

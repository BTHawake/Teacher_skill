"""Synthetic records only. No hosted services, global settings or learner identity."""
import json
from datetime import datetime, timedelta
from functools import lru_cache
import itertools
from pathlib import Path
import re
import struct
import tempfile
import unittest
from unittest.mock import patch

from scripts import assessment, classroom, curriculum, check_lesson, demo, followup, outcomes, paging, teacher
from scripts import state_store as store

BASE = demo.BASE / 'subjects'


class Content(unittest.TestCase):
    def test_reference_trace(self):
        ref=[1,2,3,1,4,2,5,1,2,3,4,5]
        for policy,evicted,total in zip(paging.POLICIES,[1,2,3,1],[10,10,7,10]):
            rows=paging.trace(ref,3,policy)
            self.assertEqual(rows[4]["before"][rows[4]["index"]],evicted)
            self.assertEqual(rows[-1]["misses"],total)
        self.assertEqual(rows[4]["bits"],[1,0,0])
        self.assertEqual(rows[4]["hand"],1)
        self.assertEqual(rows[6]["scanned"],[2])
        self.assertEqual(rows[6]["after"],[4,2,5])
        for ref,policy,expected in [
            ([1,2,3,4,1,2,5,1,2,3,4,5],"FIFO",[9,10]),
            ([2,3,2,1,5,3,2,5,4],"FIFO",[6,5]),
            ([2,3,2,1,5,3,2,5,4],"OPT",[5,5])]:
            self.assertEqual([paging.trace(ref,n,policy)[-1]["misses"] for n in (3,4)],expected)

    def test_opt_matches_exhaustive_minimum(self):
        # All 729 length-six requests on three pages. Enumerate every valid eviction.
        for requests in itertools.product(range(3),repeat=6):
            @lru_cache(None)
            def best(i, pages):
                if i==len(requests):
                    return 0
                item=requests[i]
                if item in pages:
                    return best(i+1,pages)
                if len(pages)<2:
                    return 1+best(i+1,pages|{item})
                return 1+min(best(i+1,(pages-{v})|{item}) for v in pages)
            self.assertEqual(best(0,frozenset()),paging.trace(list(requests),2,"OPT")[-1]["misses"])

    def test_paging_input_limits(self):
        for refs in [[],[True,2],["<tag>",2],[-1,2], [3]*33]:
            with self.assertRaises(ValueError):
                paging.render(dict(frames=3,refs=refs))

    def test_lecture_examples_are_checked(self):
        for n,v in [(2.5-.625,'3FF00000'),(5-3.75,'3FA00000'),(3.5-2.75,'3F400000'),
                    (2.25-1.75,'3F000000'),(1.5+1.5,'40400000'),(-2.5,'C0200000')]:
            self.assertEqual(struct.pack('>f',n).hex().upper(),v)
        for name in ['paging','binary32']:
            raw=(BASE/name/'lesson.md').read_text(encoding='utf8')
            errors,notes,meta,content,headings,quiz=check_lesson.inspect_lesson(raw)
            self.assertEqual((errors,notes),([],[]))
            self.assertEqual(content.count('class="predict"'),3)
            if name=='paging':
                self.assertEqual(content.count('class="clock-ring"'),12)
                self.assertEqual(len(assessment.flatten(quiz["questions"])),7)
            else:
                self.assertIn("0x3FF00000",content)
                self.assertEqual(content.count('class="walk-panel"'),5)
            self.assertTrue(check_lesson.check(re.sub(r"```(?:paging|walkthrough).*?```","",raw,flags=re.S))[0])
            self.assertTrue(check_lesson.check(raw.replace('"criterion"', '"note"'))[0])

    def test_full_encoding_in_operand_field(self):
        with self.assertRaisesRegex(ValueError,"尾数"):
            classroom._walk(dict(title="计算",columns=["A 的尾数","B 的尾数"],
                                steps=[dict(line="输入",why="提取",values=["1","2"]),dict(line="写回",why="重组",values=["0x3FF00000","1.875"])]))

    def test_counts(self):
        x=outcomes.counts(["pass"]*4+["fail"]*2+["assisted"]*2+["missing","unobserved"])
        self.assertEqual((x["rate"],x["valid"],x["due"],x["coverage"]),(4/6,6,10,.6))
        self.assertIsNone(outcomes.counts(["unknown"])["rate"])
        self.assertIsNone(outcomes.counts(["upcoming"])["coverage"])

    def test_all_delayed_pairs(self):
        with tempfile.TemporaryDirectory() as t:
            seen=set()
            for name,course in demo.SAMPLES.items():
                if name=="408":
                    continue
                demo.build(t,subject=name,followups=True)
                c=store.Course(t,course)
                s=c.get()
                seen.add(s['route']['teaching']['task'])
                self.assertEqual(len(followup.opportunities(s)),2)
                for phase in followup.WINDOWS:
                    self.assertFalse((c.public/(phase+'.html')).exists())
                    self.assertNotIn(phase+'@1',s['sheets'])
                    self.assertTrue((c.private/'reserves'/(phase+'.json')).is_file())
            self.assertEqual(len(seen),7)


class Adaptive(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.name = "paging"
        self.c = store.Course(self.root,demo.SAMPLES[self.name])
        demo.build(self.root,subject=self.name,followups=True)

    def run_cli(self,cmd,*args):
        argv=[cmd,"--course",self.c.name,"--workspace-root",self.root,*args]
        return teacher.execute(teacher.parser().parse_args(list(map(str,argv))))

    def submit(self,aid,result="pass",hint=False,error="concept",**extra):
        s=self.c.get()
        sheet=store.read(self.c.private/"sheets"/(s["artifacts"][aid]["sheet"]+".json"))
        data={k:sheet[k] for k in assessment.BINDINGS}
        data.update(schema=assessment.ANSWERS,submission_id="test-"+aid,answers=[
            dict(question_id=p["question_id"],part_id=p["part_id"],value="模拟回答",attempt=1,
                 hint_used_before_submit=hint,solution_seen_before_submit=False) for p in sheet["parts"]])
        assessment.receive(self.c,data)
        self.marks=self.root/"marks.json"
        self.marks.write_text(store.dumps(dict(transfer_checked=True,
            marks={p["id"]:dict(result=result,reason="测试依据",error_type=error) for p in sheet["parts"]},**extra)),encoding="utf8")
        self.grade_args=["grade","--file",self.marks,"--submission-id",data["submission_id"],
                         "--expected-revision",s["revision"]]
        return self.run_cli(*self.grade_args)

    def home(self):
        return (self.c.public/"index.html").read_text(encoding="utf8")

    def test_grade_reteaches_retests_and_advances(self):
        update=dict(change_reason="先分清时间依据，再学习调度",units=[dict(id="U1"),dict(id="U2",title="调度")])
        self.assertNotIn('reteach.html',self.home())
        g=self.submit("lesson","fail",plan_update=update)
        self.assertEqual(g["next"]["href"],"reteach.html")
        self.assertIsNone(g['author'])
        self.assertEqual(g["plan_revision"],2)
        self.assertIn(update["change_reason"],self.home())
        self.assertIn('primary-next" href="reteach.html"',self.home())
        self.assertTrue(self.run_cli(*self.grade_args)["duplicate"])
        self.assertEqual(self.c.get()["revision"],g["revision"])
        self.assertEqual(self.submit("reteach")["next"]["href"],"first.html")
        self.assertEqual(self.submit("first")["next"]["href"],"transfer.html")
        g=self.submit("transfer")
        self.assertEqual((g["completed"],g["next"]["unit_id"]),(["U1"],"U2"))
        self.assertEqual(g["author"]["purpose"],"lesson")
        summary=self.run_cli("outcomes")["groups"][0]
        self.assertEqual(summary["first_transfer"]["rate"],1)
        self.assertEqual(summary["after_reteach"]["valid"],1)

    def test_targeted_before_generic(self):
        for subject, code in (("paging","belady"),("binary32","normalize")):
            if subject != self.name:
                self.c = store.Course(self.root,demo.SAMPLES[subject])
                demo.build(self.root,subject=subject,followups=True)
            state = self.c.get()
            self.assertEqual(state['revision'],state['mastery']['next_action']['source_revision'])
            result=self.submit("lesson","fail",error=code)
            self.assertEqual(result["next"]["href"],code+".html")
            self.assertFalse((self.c.public/"reteach.html").exists())

    def test_opt_misconception(self):
        result=self.submit("lesson","fail",error="opt")
        self.assertEqual(result["next"]["href"],"opt.html")
        self.assertIn("预约表",(self.c.public/"opt.html").read_text(encoding="utf8"))
        self.assertFalse((self.c.public/"belady.html").exists())

    def test_two_question_practice_and_first(self):
        g=self.submit("lesson","partial")
        self.assertEqual(g["next"]["href"],"practice.html")
        self.assertEqual(g["next"]["expected_count"],2)
        self.assertFalse((self.c.public/"reteach.html").exists())
        self.assertEqual(self.submit("practice")["next"]["kind"],"first")
        self.assertEqual(self.run_cli("next")["href"],"first.html")

    def test_stale_reserve_and_conflict(self):
        src=BASE/self.name/"bank"/"practice.md"
        self.assertTrue(self.run_cli("reserve","--file",src)["duplicate"])
        with self.assertRaises(ValueError):
            self.run_cli("publish","--file",src,"--mode","offline")
        bad=self.root/'bad.md'
        bad.write_text(src.read_text(encoding='utf8').replace('artifact_id: practice','artifact_id: other'),
                       encoding='utf8')
        with self.assertRaises(ValueError):
            self.run_cli("reserve","--file",bad)
        self.assertNotIn("practice@1",self.c.get()["sheets"])

    def test_fails_atomically_and_can_retry(self):
        p=self.c.private/'reserves'/'reteach.json'
        original=p.read_bytes()
        p.write_text('{}')
        with self.assertRaises(ValueError):
            self.submit('lesson','fail')
        self.assertEqual(self.c.get()["grades"],{})
        p.write_bytes(original)
        self.assertEqual(self.run_cli(*self.grade_args)["next"]["href"],"reteach.html")

    def test_bad_plan_update_cannot_lose_or_double_a_grade(self):
        with self.assertRaises(ValueError):
            self.submit("lesson",plan_update={"units":[]})
        self.assertEqual(self.c.get()["grades"],{})
        self.assertEqual(len(self.run_cli("answers")["pending"]),1)
        self.assertEqual(self.submit("lesson")["next"]["kind"],"variant")

    def test_regrade_recalculates_and_assistance_cannot_promote(self):
        self.submit('lesson')
        g=self.submit('transfer')
        self.assertEqual(self.run_cli('outcomes')['groups'][0]['first_transfer']['rate'],1)
        self.submit('transfer','partial',replaces=g['grade_id'],reason="复核")
        s=self.run_cli("outcomes")
        self.assertNotIn("测试依据",json.dumps(s,ensure_ascii=False))
        self.assertEqual(s["groups"][0]["first_transfer"]["valid"],1)
        self.assertEqual(s["groups"][0]["first_transfer"]["rate"],0)
        self.assertFalse(self.run_cli('next')['kind']=='finish')

    def test_time_windows(self):
        self.submit("lesson")
        self.submit("transfer")
        s=self.c.get()
        anchor=datetime.fromisoformat(next(iter(s['mastery']['concepts'].values()))["baseline_at"])
        def time(h):
            return (anchor+timedelta(hours=h)).isoformat()
        for h,expected in [(17,"未到期"),(18,"到期"),(36,"到期"),(36.01,"已过窗")]:
            self.assertEqual(followup.opportunities(s,time(h))[0]["status"],expected)
        self.assertNotIn("day1.html",self.home())
        with patch.object(followup,"now",return_value=time(24)),patch.object(assessment,"now",return_value=time(24)):
            self.assertEqual(self.run_cli("sync")["href"],"day1.html")
            self.assertNotIn('day7.html',self.home())
            self.submit("day1",hint=True)
            one=self.run_cli("outcomes")['groups'][0]['day1']
            self.assertEqual(one['counts']['assisted'],1)
            self.assertIsNone(one['rate'])
        with patch.object(followup,"now",return_value=time(168)),patch.object(assessment,"now",return_value=time(168)):
            self.assertEqual(self.run_cli("sync")["href"],"day7.html")
            self.submit("day7")
            self.assertEqual(self.run_cli("outcomes")['groups'][0]['day7']['rate'],1)

    def test_calendar_rollover_does_not_spoil_window(self):
        self.submit('lesson')
        self.submit('transfer')
        state=self.c.get()
        record=next(iter(state['mastery']['concepts'].values()))
        self.assertEqual(curriculum.decision(state,record['next_review_at'])['kind'],'finish')

    def test_missing_receipt_is_not_a_silent_zero(self):
        self.submit('lesson')
        (self.c.private/'submissions'/'test-lesson.json').unlink()
        with self.assertRaisesRegex(ValueError,'缺少答卷'):
            self.run_cli('outcomes')

    def test_skip_and_no_double_count(self):
        self.submit('lesson')
        info=self.run_cli('followup')
        self.run_cli('followup','--skip','day1','--expected-revision',info['revision'])
        with self.assertRaises(ValueError):
            self.run_cli('followup','--skip','day7','--expected-revision',info['revision'])
        self.assertFalse((self.c.public/'day1.html').exists())
        outcome=self.run_cli('outcomes')['groups'][0]
        self.assertEqual(outcome['day1']['counts']['skipped'],1)
        self.assertIsNone(outcome['first_transfer']['rate'])

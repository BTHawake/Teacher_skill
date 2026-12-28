"""Regression tests for the teaching-quality preview."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_lesson
import classroom
import lesson_html as lh
import mastery
import verify_page

DEMO = ROOT / "examples" / "deep-lesson.md"


class ClassroomTests(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(check_lesson.check(DEMO.read_text(encoding="utf-8")), ([], []))
        with tempfile.TemporaryDirectory() as work:
            out = lh.build_lesson("计算机组成原理", DEMO, Path(work), quiet=True, copy_source=True)
            page = out["html"].read_text(encoding="utf-8")
            self.assertTrue(verify_page.verify_file(out["html"])["ok"])
            self.assertEqual(page.count('class="predict"'), 3)
            self.assertEqual(page.count('class="walk-panel"'), 4)
            self.assertEqual(page.count('class="quiz-question"'), 3)
            self.assertEqual(page.count('class="hint scaffold"'), 3)
            self.assertEqual(page.count('class="quiz-card"'), 1)
            self.assertIn('class="btn btn-primary quiz-submit"', page)
            self.assertNotIn('id="toggle-answers"', page)
            self.assertIn('class="intro-skip"', page)
            self.assertIn('id="step-menu"', page)
            self.assertNotIn("__CHAT__", page)
            self.assertNotIn("__ASK__", page)

    def test_offline_quiz_needs_no_service(self):
        page = lh.render_lesson_page(
            {"standalone": True, "course": "示例", "title": "独立课"},
            "<h2>示例</h2>", [], "示例",
            quiz={"questions": [{"prompt": "Q"}]}, api_token="omit-token-on-export",
            api_path="/teacher/api/answers")
        self.assertNotIn("omit-token-on-export", page)
        self.assertNotIn('class="btn btn-primary quiz-submit"', page)
        self.assertNotIn('href="index.html"', page)
        self.assertIn("复制我的答案", page)

    def test_bad_feedback(self):
        with self.assertRaises(ValueError):
            classroom.render_block("predict", json.dumps({
                "prompt": "问题", "options": ["a", "b"], "feedback": ["ok"], "answer": "A"}))

    def test_untrusted_text(self):
        block = classroom.render_block("predict", json.dumps({
            "prompt": "x<y", "options": ["<div>", "b"], "feedback": ['"x"', '<script>'], "answer": "B"}))
        self.assertNotIn("<script>", block)
        self.assertIn("&quot;x&quot;", block)
        self.assertIn('data-right="1"', block)

    def test_invalid_step(self):
        with self.assertRaises(ValueError):
            classroom.render_block("walkthrough", json.dumps({
                "title": "x", "columns": ["x", "y"],
                "steps": [{"line": "x", "why": "a", "values": ["a"]}, {}]}))
        with redirect_stderr(io.StringIO()):
            errors, _ = check_lesson.check("```predict\n{}\n```")
        self.assertTrue(any("组件" in e for e in errors))

    def test_essay_walkthrough(self):
        block = classroom.render_block("walkthrough", json.dumps({
            "title": "证据", "steps": [{"line": "x", "why": "a"}, {"line": "y", "why": "b"}]}))
        self.assertNotIn('class="tiles"', block)
        self.assertEqual(block.count('class="walk-panel"'), 2)

    def test_no_quiz(self):
        errors, _ = check_lesson.check("## 练习\n::: answer\n折叠解答\n:::")
        self.assertIn("没有有效 quiz，学生无法交卷", errors)

    def test_question_ids_and_answer(self):
        raw = DEMO.read_text(encoding="utf-8").replace('"Q2"', '"Q1"').replace('"answer":"C"', '"answer":"D"')
        errors, _ = check_lesson.check(raw)
        self.assertTrue(any("id 重复" in e for e in errors))
        self.assertTrue(any("不匹配" in e for e in errors))

    def test_different_drafts(self):
        def sheet(prompt):
            page = lh.render_quiz_card({"questions": [{"prompt": prompt}]}, {"unit": "4"})
            return page.split('data-sheet="')[1].split('"')[0]
        self.assertNotEqual(sheet("旧题"), sheet("新题"))

    def test_two_quiz_blocks_combine_once(self):
        raw = '```quiz\n{"questions":[{"id":"A"}]}\n```\n'
        r = lh.MarkdownRenderer()
        body, headings = r.render(raw + raw.replace('"A"', '"B"'))
        page = lh.render_lesson_page({}, body, headings, "课程", quiz=r.quiz)
        self.assertEqual(page.count('class="quiz-card"'), 1)
        self.assertEqual(page.count('class="quiz-question"'), 2)


class IndependentEvidenceTests(unittest.TestCase):
    def test_practice_is_not_variant(self):
        state = mastery.default_state()
        for kind in ["first", "practice", "practice"]:
            r = mastery.record_result(state, "位权", "pass", kind=kind, complete_unit=True)
        self.assertFalse(r["concept"]["advance_ready"])
        self.assertEqual(r["action"]["mode"], "variant")
        self.assertEqual(state["progress"]["completed_units"], [])
        r = mastery.record_result(state, "位权", "pass", kind="variant")
        self.assertTrue(r["concept"]["advance_ready"])

    def test_variant_requires_first(self):
        state = mastery.default_state()
        for kind in ["practice", "variant", "review", "variant"]:
            r = mastery.record_result(state, "进位", "pass", kind=kind)
            self.assertEqual(r["action"]["mode"], "first")
            self.assertFalse(r["concept"]["advance_ready"])
        r = mastery.record_result(state, "进位", "pass", kind="first")
        self.assertFalse(r["concept"]["advance_ready"])
        self.assertEqual(r["action"]["mode"], "variant")

    def test_review_failure_reopens_evidence(self):
        state = mastery.default_state()
        for kind in ["first", "variant", "practice"]:
            r = mastery.record_result(state, "进位", "pass", kind=kind)
        self.assertTrue(r["concept"]["advance_ready"])
        mastery.record_result(state, "进位", "fail", kind="review")
        r = mastery.record_result(state, "进位", "pass", kind="practice")
        self.assertFalse(r["concept"]["advance_ready"])
        self.assertEqual(r["action"]["mode"], "variant")

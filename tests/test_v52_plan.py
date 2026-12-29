"""v5.2.0 plan revision and index rendering tests."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import teacher, state_store


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.course = state_store.Course(self.root, "通用课程")
        route = {"total_units": 2, "units": [
            {"id":"U1","title":"建立基础","goal":"解释核心概念","required_concepts":["概念A"]},
            {"id":"U2","title":"独立应用","goal":"处理新情境","required_concepts":["概念B"]}]}
        self.route_path = self.root/"route.json"
        self.route_path.write_text(json.dumps(route,ensure_ascii=False),encoding="utf8")
        self.run_cli("init", "--route", self.route_path)

    def run_cli(self, command, *args):
        return teacher.execute(teacher.parser().parse_args([
            command, "--course", "通用课程", "--workspace-root", str(self.root), *map(str,args)]))

    def test_plan_read_and_home_visible(self):
        plan = self.run_cli("plan")
        self.assertEqual([u["id"] for u in plan["units"]], ["U1","U2"])
        page = (self.course.public/"index.html").read_text(encoding="utf8")
        self.assertIn("目前的学习计划", page)
        self.assertIn("建立基础", page)
        self.assertIn("独立应用", page)

    def test_plan_update_keeps_ids_and_records_revision(self):
        state = self.course.get()
        changed = {"change_reason":"根据首测结果，先补充基础再进入迁移",
                   "units":[
                     {"id":"U2","title":"独立应用（后置）","goal":"处理新情境","required_concepts":["概念B"]},
                     {"id":"U1","title":"基础补强","goal":"解释核心概念","required_concepts":["概念A"]},
                     {"id":"U3","title":"迁移验证","goal":"解决陌生任务","required_concepts":["概念C"]}]}
        path = self.root/"new-plan.json"
        path.write_text(json.dumps(changed,ensure_ascii=False),encoding="utf8")
        updated = self.run_cli("plan","--file",path,"--expected-revision",state["revision"])
        self.assertEqual(updated["plan_revision"],2)
        self.assertEqual([u["id"] for u in updated["units"]],["U2","U1","U3"])
        self.assertIn("根据首测结果",updated["change_reason"])
        self.assertEqual(len(self.course.get()["plan_history"]),1)

    def test_stale_revision_and_removal_rejected(self):
        state = self.course.get()
        path = self.root/"bad-plan.json"
        path.write_text(json.dumps({"units":[{"id":"U1","title":"只留一个","required_concepts":["概念A"]}]}),encoding="utf8")
        with self.assertRaises(ValueError):
            self.run_cli("plan","--file",path,"--expected-revision",state["revision"]-1)
        with self.assertRaises(ValueError):
            self.run_cli("plan","--file",path,"--expected-revision",state["revision"])


if __name__ == "__main__":
    unittest.main()

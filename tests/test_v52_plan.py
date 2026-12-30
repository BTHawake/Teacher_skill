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


    def change(self, units, **kw):
        self.route_path.write_text(state_store.dumps(dict(
            change_reason="根据实际表现调整顺序", units=units, **kw)), encoding="utf8")
        return self.run_cli("plan", "--file", self.route_path,
                            "--expected-revision", self.course.get()["revision"])

    def test_reorder_changes_real_decision(self):
        self.change([{"id":"U2"},{"id":"U1"}])
        self.assertEqual(self.run_cli("next")["unit_id"], "U2")
        self.assertEqual(self.run_cli("prepare")["goal"], "处理新情境")
        self.assertEqual(self.run_cli("plan")["units"][0]["status"], "进行中")

    def test_new_unit_can_publish_grade_and_advance(self):
        from scripts import assessment
        sample = Path(__file__).resolve().parents[1]/"examples"/"subjects"/"math"
        u = state_store.read(sample/"route.json")["units"][0]
        self.change([dict(u, id="U3"), {"id":"U1"}, {"id":"U2"}])
        state = self.course.get()
        self.assertTrue(state["fixed_concepts"]["U3"])
        self.assertEqual(state["requirements"]["U3"], u["required_concepts"])
        for aid in ["lesson", "transfer"]:
            raw = (sample/(aid+".md")).read_text(encoding="utf8")
            path = self.root/(aid+".md")
            path.write_text(raw.replace("方格里的数学", self.course.name).replace("U1", "U3"),encoding="utf8")
            self.run_cli("publish","--mode","offline","--file",path,"--action-id",self.run_cli("next")["action_id"])
            sheet=state_store.read(self.course.private/"sheets"/(aid+"@1.json"))
            data={k:sheet[k] for k in assessment.BINDINGS}
            data.update(schema=assessment.ANSWERS,submission_id=aid,answers=[
                dict(question_id=p["question_id"],part_id=p["part_id"],value=p["answer"],
                     attempt=1,**dict.fromkeys(assessment.FLAGS,False)) for p in sheet["parts"]])
            assessment.receive(self.course,data)
            marks={p["id"]:dict(result="pass",reason="测试核对") for p in sheet["parts"]}
            self.route_path.write_text(state_store.dumps(dict(marks=marks,transfer_checked=True)),encoding="utf8")
            grade=self.run_cli("grade","--submission-id",aid,"--file",self.route_path,
                               "--expected-revision",self.course.get()["revision"])
        self.assertEqual(grade["completed"],["U3"])
        self.assertEqual(grade["next"]["unit_id"],"U1")
        records=self.course.get()["grades"]
        self.change([{"id":"U2"},{"id":"U1"},{"id":"U3"}])
        self.assertEqual(self.course.get()["grades"],records)
        self.assertEqual(self.run_cli("next")["unit_id"],"U2")
        self.assertEqual(self.run_cli("plan")["units"][2]["status"],"已完成")

    def test_patch_preserves_metadata_noop_and_escapes(self):
        self.change([{"id":"U1","teaching":{"task":"create","level":"beginner"},
                      "prerequisites":["基础"]},{"id":"U2"}])
        self.change([{"id":"U1","title":"<img>","teaching":{"level":"advanced"}},{"id":"U2"}])
        prepared = self.run_cli("prepare")
        self.assertEqual(prepared["teaching"]["task"],"create")
        self.assertEqual(prepared["teaching"]["level"],"advanced")
        self.assertEqual(prepared["prerequisites"],["基础"])
        self.assertEqual(prepared["goal"],"解释核心概念")
        page=(self.course.public/"index.html").read_text(encoding="utf8")
        self.assertIn("&lt;img&gt;",page)
        before=self.course.state.read_bytes()
        self.change([{"id":"U1"},{"id":"U2"}])
        self.assertEqual(before,self.course.state.read_bytes())

    def test_reject_invalid_without_writes(self):
        before=self.course.state.read_bytes()
        for extra in [{"id":"U3","required_concepts":["概念A"]},
                      {"id":"U3","required_concepts":["a","a"]},
                      {"id":"U3","teaching":{"task":"bad"}},
                      {"title":"不指定编号"},{"id":"U3","goal":123}]:
            with self.assertRaises(ValueError):
                self.change([{"id":"U1"},{"id":"U2"}, extra])
        self.assertEqual(before,self.course.state.read_bytes())

    def test_sync_repairs_old_incomplete_plan(self):
        s=self.course.get()
        s["route"]["units"].insert(0,dict(id="U3", title="新课",required_concepts=["概念C"]))
        s["route"]["total_units"]=3
        self.course.state.write_text(state_store.dumps(s),encoding="utf8")
        before=self.course.state.read_bytes()
        self.assertEqual(self.run_cli("next")["unit_id"],"U3")
        self.assertEqual(before,self.course.state.read_bytes())
        self.run_cli("sync")
        self.assertTrue(state_store.read(self.course.state)["fixed_concepts"]["U3"])
        self.assertIn("概念C",self.run_cli("plan")["units"][0]["goal"])
        self.assertNotIn("<small>新课</small>",(self.course.public/"index.html").read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main()

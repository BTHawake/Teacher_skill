"""Run installed scripts from a separate course workspace, including a real local submission."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dsh_host
import dsh_register

COURSE = "计算机组成原理"


class WorkspaceOutputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.cwd = self.base / "Teacher_skill 课程 408"
        self.cwd.mkdir()
        self.install = self.base / "外部安装" / ".dsh" / "skills" / "teacher"
        self.scripts = self.install / "scripts"
        shutil.copytree(ROOT / "scripts", self.scripts, ignore=shutil.ignore_patterns("__pycache__"))
        self.env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
                        DSH_HOME=str(self.base / "isolated-dsh"))
        self.state = self.cwd / "teachers" / COURSE / "learning-state.json"
        self.directory = self.cwd / "讲义" / COURSE

    def cli(self, script, *args, ok=True):
        run = subprocess.run([sys.executable, str(self.scripts / script), *args], cwd=self.cwd,
                             env=self.env, capture_output=True, encoding="utf-8", timeout=20)
        self.assertEqual(run.returncode == 0, ok, run.stderr + run.stdout)
        return run.stdout

    def build(self, *args, ok=True):
        return self.cli("lesson_html.py", "build", "--course", COURSE, "--file",
                        str(ROOT / "examples" / "deep-lesson.md"), "--copy-source", *args, ok=ok)

    def test_cwd_contains_skill_name(self):
        self.cli("learning_state.py", "--new", COURSE)
        output = self.build()
        self.assertTrue(self.state.is_file())
        self.assertIn(str(self.directory), output)
        for name in ("index.html", "unit-04.html", "unit-04.md"):
            self.assertTrue((self.directory / name).is_file())
        self.assertFalse((self.install / "teachers").exists())
        self.assertFalse((self.install / "讲义").exists())
        self.assertEqual(set(self.base.iterdir()), {self.cwd, self.base / "外部安装"})

    def test_cwd_is_the_skill_directory(self):
        self.cwd = self.install
        self.build()
        self.assertTrue((self.cwd / "讲义" / COURSE / "unit-04.html").is_file())

    def test_new_never_resets_learning_history(self):
        self.cli("learning_state.py", "--new", COURSE)
        self.cli("learning_state.py", "--update", str(self.state), '{"user":{"level":"复习"}}')
        original = self.state.read_bytes()
        self.cli("learning_state.py", "--new", COURSE, ok=False)
        self.assertEqual(original, self.state.read_bytes())

    def test_explicit_output_is_respected(self):
        self.build("--output-dir", "试验导出")
        self.assertTrue((self.cwd / "试验导出" / COURSE / "unit-04.html").is_file())
        self.assertFalse(self.directory.exists())

    def test_profile_and_distillation_stay_in_cwd(self):
        self.cli("skill_writer.py", "create", "--name", "练习", "--slug", "local", "--subject", "数学")
        self.cli("skill_writer.py", "update", "--slug", "local")
        self.assertTrue((self.cwd / "teachers" / "local" / "meta.json").is_file())
        self.cli("skill_writer.py", "create", "--name", "练习", "--slug", "../other", "--subject", "数学", ok=False)
        self.cli("reverse_distill.py", "--analyze", str(ROOT / "SKILL.md"), "--generate", "local")
        self.assertTrue((self.cwd / "subjects" / "local-teacher-SKILL.md").is_file())
        self.assertFalse((self.install / "teachers").exists())

    def test_service_receives_answers_in_current_workspace(self):
        self.build()
        process = subprocess.Popen([sys.executable, "-u", str(self.scripts / "course_server.py"),
                                    "--course", COURSE, "--port", "0"], cwd=self.cwd, env=self.env,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        try:
            first = process.stdout.readline()
            address = process.stdout.readline().strip()
            self.assertIn("http://127.0.0.1:", address, first + address)
            base = address[address.index("http://"):]
            with urlopen(base + "api/health", timeout=5) as response:
                self.assertEqual(json.load(response)["course_key"], dsh_host.course_key(self.directory))
            body = json.dumps({"course": COURSE, "unit": "4", "answers": [{"id": "Q1", "value": "B"}]})
            req = Request(base + "api/answers", data=body.encode(), headers={"Content-Type": "application/json"})
            with urlopen(req, timeout=5) as response:
                self.assertTrue(json.load(response)["ok"])
            answers = json.loads((self.directory / "answers" / "latest.json").read_text(encoding="utf-8"))
            self.assertEqual(answers["answers"][0]["value"], "B")
        finally:
            process.terminate()
            process.communicate(timeout=10)

    def test_wrong_course_server_is_not_reused(self):
        health = {"ok": True, "service": "teacher.skill", "course_key": dsh_host.course_key(self.base / COURSE)}
        with patch.object(dsh_host, "_json_get", return_value=health), \
                patch.object(dsh_host, "_http_ok", return_value=False), \
                patch.object(dsh_host, "_free_port", return_value=17543):
            decision = dsh_host.detect(COURSE, self.cwd.name, workspace_root=self.cwd)
        self.assertEqual(decision["suggested_port"], 17543)
        self.assertIn(str(self.directory.parent), decision["start_command"])

    def test_dsh_alias_collision_never_rebinds_or_issues_link(self):
        registry = self.base / "registry.json"
        dsh_register.register(registry, self.cwd.name, self.install)
        old = registry.read_bytes()
        self.cli("dsh_register.py", "--registry", str(registry), ok=False)
        self.assertEqual(registry.read_bytes(), old)
        health = {"ok": True, "plugin": dsh_host.PLUGIN_NAME, "workspaces": [self.cwd.name]}
        out = io.StringIO()
        with patch.object(dsh_host, "_json_get", return_value=health), \
                patch.object(dsh_register, "registry_path", return_value=registry), contextlib.redirect_stdout(out):
            self.assertEqual(2, dsh_host.main(["--workspace-root", str(self.cwd), "--course", COURSE, "--json"]))
        self.assertEqual("workspace-conflict", json.loads(out.getvalue())["mode"])
        self.assertNotIn("share_link", out.getvalue())

    def test_broken_registry_is_preserved(self):
        registry = self.base / "broken.json"
        for content in ("{", "[]", '{"workspaces":[]}'):
            registry.write_text(content, encoding="utf-8")
            self.cli("dsh_register.py", "--registry", str(registry), ok=False)
            self.assertEqual(content, registry.read_text(encoding="utf-8"))

    def test_dsh_register_defaults_to_cwd(self):
        registry = self.base / "registry.json"
        self.cli("dsh_register.py", "--registry", str(registry))
        self.cli("dsh_register.py", "--registry", str(registry))
        mapping = json.loads(registry.read_text(encoding="utf-8"))["workspaces"]
        self.assertEqual(mapping, {self.cwd.name: str(self.cwd)})


if __name__ == "__main__":
    unittest.main()

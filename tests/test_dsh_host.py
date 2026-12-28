# -*- coding: utf-8 -*-
"""dsh_host.py 的宿主决策测试（不启动真实服务）。"""

import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import dsh_host  # noqa: E402


class DshHostTests(unittest.TestCase):
    def test_prefers_dsh_plugin(self):
        def fake_get(url, timeout=1.0):
            if url.endswith("/teacher/api/health"):
                return {"ok": True, "plugin": "dsh-teacher-skill", "prefix": "/teacher"}
            return None

        with mock.patch.object(dsh_host, "_json_get", fake_get):
            result = dsh_host.detect(
                "计算机组成原理", "TeacherSkillEditor", "http://127.0.0.1:3080",
                public_base="https://dsh.example.com/dsh",
            )
        self.assertEqual(result["mode"], "dsh-plugin")
        self.assertEqual(result["api_path"], "/teacher/api/answers")
        self.assertTrue(result["link"].startswith("/teacher/TeacherSkillEditor/"))
        self.assertEqual(
            result["public_url"],
            "https://dsh.example.com/dsh/teacher/TeacherSkillEditor/"
            "%E8%AE%A1%E7%AE%97%E6%9C%BA%E7%BB%84%E6%88%90%E5%8E%9F%E7%90%86/index.html",
        )
        self.assertFalse(result["install_required"])
        self.assertFalse(result["temporary"])
        self.assertEqual(result["recommended"], "dsh-plugin")
        self.assertEqual(result["link_mode"], "absolute")
        self.assertTrue(result["share_required"])
        self.assertTrue(result["share_ready"])
        self.assertEqual(result["base_path"], "/dsh")
        self.assertEqual(result["share_link"], result["public_url"])
        self.assertIn("/dsh/teacher/", result["share_link"])

    def test_requires_registration_for_unknown_workspace(self):
        def fake_get(url, timeout=1.0):
            if url.endswith("/teacher/api/health"):
                return {
                    "ok": True,
                    "plugin": "dsh-teacher-skill",
                    "prefix": "/teacher",
                    "configured": True,
                    "workspaces": ["其他工作区"],
                }
            return None

        with mock.patch.object(dsh_host, "_json_get", fake_get):
            result = dsh_host.detect("计算机组成原理", "TeacherSkillEditor", "http://127.0.0.1:3080")
        self.assertEqual(result["mode"], "dsh-plugin-register-required")
        self.assertTrue(result["register_required"])
        self.assertIn("dsh_register.py", result["register_command"])
        self.assertIn("还没注册", result["chat_hint"])

    def test_legacy_plugin_without_workspace_list_still_works(self):
        def fake_get(url, timeout=1.0):
            if url.endswith("/teacher/api/health"):
                return {"ok": True, "plugin": "dsh-teacher-skill", "prefix": "/teacher"}
            return None

        with mock.patch.object(dsh_host, "_json_get", fake_get):
            result = dsh_host.detect("计算机组成原理", "TeacherSkillEditor", "http://127.0.0.1:3080")
        self.assertEqual(result["mode"], "dsh-plugin")
        self.assertEqual(result["link_mode"], "root-relative")
        self.assertIsNone(result["share_link"])
        self.assertTrue(result["share_required"])
        self.assertFalse(result["share_ready"])
        self.assertIn("页面内部", result["link_caveat"])
        self.assertIn("DSH 聊天", result["share_hint"])

    def test_uses_running_course_server(self):
        def fake_get(url, timeout=1.0):
            if url.endswith("/api/health"):
                return {
                    "ok": True, "service": "teacher.skill",
                    "course_key": dsh_host.course_key(Path.cwd() / "讲义" / "计算机组成原理"),
                }
            return None

        with mock.patch.object(dsh_host, "_json_get", fake_get):
            with mock.patch.object(dsh_host, "_http_ok", return_value=False):
                result = dsh_host.detect("计算机组成原理", "TeacherSkillEditor", "http://127.0.0.1:3080")
        self.assertEqual(result["mode"], "course-server")
        self.assertIn("/api/answers", result["api_path"])
        self.assertEqual(result["link"], "/index.html")
        self.assertNotIn("suggested_port", result)

    def test_falls_back_to_free_port_and_reports_install(self):
        with mock.patch.object(dsh_host, "_json_get", return_value=None):
            with mock.patch.object(dsh_host, "_http_ok", return_value=False):
                with mock.patch.object(dsh_host, "_free_port", return_value=18765):
                    result = dsh_host.detect("计算机组成原理", "TeacherSkillEditor", "http://127.0.0.1:3080")
        self.assertEqual(result["mode"], "course-server")
        self.assertEqual(result["suggested_port"], 18765)
        self.assertIn("--port 18765", result["start_command"])
        self.assertTrue(result["install_required"])
        self.assertIn("dsh-Teacher-skill", result["install"]["repo"])

    def test_reports_missing_plugin_when_dsh_is_reachable(self):
        with mock.patch.object(dsh_host, "_json_get", return_value=None):
            with mock.patch.object(dsh_host, "_http_ok", return_value=True):
                with mock.patch.object(dsh_host, "_free_port", return_value=18765):
                    result = dsh_host.detect("计算机组成原理", "TeacherSkillEditor", "http://127.0.0.1:3080")
        self.assertEqual(result["mode"], "dsh-plugin-missing")
        self.assertEqual(result["api_path"], "/teacher/api/answers")
        self.assertTrue(result["install_required"])
        self.assertTrue(result["temporary"])
        self.assertEqual(result["recommended"], "install-plugin")
        self.assertIn("8765 只是临时回退", result["chat_hint"])
        self.assertEqual(result["fallback"]["mode"], "course-server")
        self.assertTrue(result["fallback"]["temporary"])


if __name__ == "__main__":
    unittest.main()

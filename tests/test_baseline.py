"""Minimal reproductions derived from the 1.1 baseline."""
import unittest
from unittest import mock
from urllib.error import HTTPError
from scripts import lesson_html as lh, dsh_host


class Reproductions(unittest.TestCase):
    def test_R05_no_toc(self):
        for body in ('', '# 标题\n', '#### 边注\n', '### 边注\n'):
            content, headings = lh.MarkdownRenderer().render(lh.strip_leading_h1(body))
            page = lh.render_lesson_page({'layout': 'article'}, content, headings, '测试',
                                         quiz={'questions': [{'id': 'Q1', 'prompt': '为什么？'}]})
            self.assertIn('class="layout-article single-column"', page)
            self.assertNotIn('aria-label="本页目录"', page)

    def test_R06_plan(self):
        entries = [lh._entry_from_markdown(lh.Path('a.md'), dict(unit=1, title='例子'))]
        page = lh.render_index_page('测试', entries, {'route': {'total_units': 17}})
        self.assertIn('计划 17 · 已生成 1 · 已完成 0', page)

    def test_R09_auth(self):
        with mock.patch.object(dsh_host, 'urlopen', side_effect=HTTPError('u', 401, '', {}, None)):
            result = dsh_host.detect('课', '工作区', 'http://localhost:3080')
            self.assertEqual(result['mode'], 'dsh-auth-required')
            self.assertFalse(result['install_required'])

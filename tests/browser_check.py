"""Optional CI browser test. No browser/Node dependency in the classroom."""
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import course_server, demo, state_store


def check():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        root=Path(tmp).resolve()
        demo.build(root)
        extra = ('scheduling','math','paging','binary32')
        for sample in extra:
            demo.build(root, subject=sample)
        course=state_store.Course(root,'操作系统')
        for k in extra:
            shutil.copy2(root/'讲义'/demo.SAMPLES[k]/'lesson.html',course.public/(k+'.html'))
        shutil.copy2(ROOT/'tests'/'browser_matrix.html',course.public/'matrix.html')
        handler=type('Fixture',(course_server.CourseHandler,),dict(course=course.name,answer_dir=course.public/'answers'))
        with course_server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            base='http://127.0.0.1:%d/' % server.server_port
            browser=p.chromium.launch()
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto(base+'matrix.html')
            page.wait_for_function("document.querySelector('#summary').innerText!=='检测中' || document.querySelector('pre').innerText")
            print(page.locator('body').inner_text())
            assert '15 组页面 · 0 处异常' in page.locator('#summary').inner_text()
            assert not errors,errors
            page.goto(base+'unit-01-01.html')
            page.locator('.deck-toc a').last.click()
            text=page.locator('.quiz-text').first
            text.fill('独立作答')
            text.press('ArrowLeft')
            assert text.is_visible()
            page.reload()
            assert text.input_value()=='独立作答' and text.is_visible()
            hint = page.locator('.scaffold summary').first
            assert hint.is_visible() and not page.locator('.quiz-answer').first.is_visible()
            hint.focus()
            hint.press('Enter')
            assert page.locator('.aid-status').first.inner_text() == '已使用帮助'
            page.emulate_media(media='print')
            assert not hint.is_visible()
            page.emulate_media(media='screen')
            assert hint.is_visible()
            with page.expect_download() as exported:
                page.locator('.download').click()
            import json
            payload = json.loads(exported.value.path().read_text(encoding='utf8'))
            assert payload['answers'][0]['hint_used_before_submit']
            assert not payload['answers'][0]['solution_seen_before_submit']
            assert page.locator('.quiz-answer').first.is_visible()
            page.locator('#ask').click()
            page.locator('#ask-box textarea').press('ArrowLeft')
            assert text.is_visible()
            page.keyboard.press('Escape')
            page.screenshot(path='browser-quiz.png')
            page.goto(base+'practice-control.html')
            page.screenshot(path='browser-practice.png')
            def go(step):
                menu = page.locator('#step-menu')
                if menu.is_visible():
                    menu.select_option(str(step))
                else:
                    page.locator(f'.deck-toc a[data-step="{step}"]').click()

            for width in (360,390,768,1024,1440):
                page.set_viewport_size(dict(width=width,height=840))
                page.goto(base+'binary32.html')
                go(4)
                for i in range(4):
                    page.locator('.walk-more').click()
                assert page.locator('.binary-fields:visible').count()==1
                assert '0x3FF00000' in page.locator('.binary-fields').inner_text()
                assert page.evaluate('document.documentElement.scrollWidth') <= width+1
                for sample, step in [('math',2),('scheduling',5),('paging',3)]:
                    page.goto(base+sample+'.html')
                    go(step)
                    widget = page.locator('.deck-step.active .experiment')
                    control = widget.locator('input')
                    control.press('ArrowRight')
                    assert control.input_value() == '1'
                    assert widget.locator('.case-panel:visible').count()==1
                    assert page.evaluate('document.documentElement.scrollWidth') <= width+1
                    if sample=='paging':
                        assert widget.locator('.case-panel:visible .policy').count()==4
                        assert widget.locator('.clock-ring:visible').count()==1
                    if sample=='scheduling':
                        bands=widget.locator('.case-panel:visible .band')
                        assert bands.count()==5
                        assert abs(bands.nth(0).bounding_box()['width']/bands.nth(3).bounding_box()['width']-2)<.02
            assert not errors,errors
            browser.close()
            server.shutdown()


if __name__=='__main__':
    check()

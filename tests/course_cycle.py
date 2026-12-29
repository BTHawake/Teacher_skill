"""Real loopback lifecycle with synthetic answers. Run directly from a clean checkout."""
import subprocess as sp
import sys
import json
import urllib.request as net
import tempfile
import re
import html
import os
import signal
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    w=Path(tmp)/'Teacher_skill 测试 workspace'
    w.mkdir()
    def run(*args):
        return json.loads(sp.check_output([sys.executable,str(root/'scripts'/'teacher.py'),args[0],'--course','操作系统',*args[1:]],cwd=w))
    def post(path,body):
        req=net.Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':base[:-1]})
        with net.urlopen(req,timeout=5) as res:return json.load(res)
    result=sp.check_output([sys.executable,str(root/'scripts'/'demo.py'),'--subject','408'],cwd=w,encoding='utf-8')
    base=result.split('本机地址 ')[1].strip()
    def fetch(s):
        with net.urlopen(base+s,timeout=5) as response:
            return response.read().decode()
    server=json.loads((w/'teachers'/'操作系统'/'local-server.json').read_text())
    try:
        print('Demo:',len(fetch('index.html')), 'chars')
        for i in range(1,5):
            for name in ['unit-01-0'+str(i),'variant-0'+str(i)]:
                a=run('next')
                assert a['href']==name+'.html',a
                raw=fetch(a['href'])
                body=json.loads(html.unescape(re.search('data-binding="([^"]+)"',raw)[1]))
                sheet=json.loads((w/'teachers'/'操作系统'/'sheets'/(name+'@1.json')).read_text())
                assert body['results'] and body['sheet_revision']==1
                body.update(schema='teacher.skill/answers/v2',submission_id='synthetic-'+name,answers=[dict(question_id=p['question_id'],part_id=p['part_id'],value=p['answer'],attempt=1,hint_used_before_submit=False,solution_seen_before_submit=False) for p in sheet['parts']])
                res=post('api/answers',body)
                assert res['ok'] and post('api/answers',body)['duplicate']
                pending=run('answers')
                assert len(pending['pending'])==1
                spec=dict(marks={p['id']:dict(result='pass',reason='合成记录') for p in pending['pending'][0]['parts']},transfer_checked=True)
                (w/'grade.json').write_text(json.dumps(spec))
                r=run('grade','--file','grade.json','--submission-id',res['submission_id'],'--expected-revision',str(pending['revision']))
                assert r['ok'] and post('api/results',body)['status']=='graded'
                assert run('next')==dict(ok=True,**r['next'])
                print(name,'->',r['next']['kind'],r['next']['href'],r['completed'])
        assert '计划 17 · 已生成 1 · 已完成 1' in fetch('index.html')
        print('E2E PASS')
    finally:
        # The demo was launched inside this isolated temporary workspace.
        if 'pid' in server and server['port']==int(base.split(':')[-1].strip('/')):
            os.kill(server['pid'],signal.SIGTERM)

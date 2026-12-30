"""Exercise unpublished and released material over real loopback HTTP with synthetic marks."""
import html
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


def check(subject, name, error):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        private = work / 'teachers' / name

        def run(script, *args):
            return subprocess.check_output([sys.executable, str(SCRIPTS/script), *args],
                                           cwd=work, encoding='utf-8', env=dict(os.environ,PYTHONIOENCODING='utf-8'))

        def cli(command,*args):
            return json.loads(run('teacher.py',command,'--course',name,*args))

        run('demo.py','--subject',subject,'--followups')
        local = json.loads((private/'local-server.json').read_text(encoding='utf8'))
        base = 'http://127.0.0.1:%d/' % local['port']

        def get(path):
            with urlopen(base+path,timeout=5) as res:
                return res.read().decode('utf8')

        def post(path,obj):
            req = Request(base+'api/'+path,data=json.dumps(obj).encode(),
                          headers={'Content-Type':'application/json','Origin':base[:-1]})
            with urlopen(req,timeout=5) as res:
                return json.load(res)

        try:
            for key in (error,'day1','day7','first','reteach'):
                try:
                    get(key+'.html')
                except HTTPError as exc:
                    assert exc.code==404
                else:
                    raise AssertionError('unpublished '+key)
            for aid, following in [('lesson',error),(error,'first'),('first','transfer'),('transfer',None)]:
                path=aid+'.html'
                assert cli('next')['href']==path
                assert 'primary-next" href="'+path+'"' in get('index.html')
                page=get(path)
                payload=json.loads(html.unescape(re.search('data-binding="([^"]+)"',page)[1]))
                assert payload['results']
                sheet=json.loads((private/'sheets'/(aid+'@1.json')).read_text(encoding='utf8'))
                rows=[dict(question_id=p['question_id'], part_id=p['part_id'], attempt=1,
                           value='合成回答',hint_used_before_submit=False,solution_seen_before_submit=False)
                      for p in sheet['parts']]
                payload.update(schema='teacher.skill/answers/v2', submission_id='case-'+aid,answers=rows)
                receipt=post('answers',payload)
                assert receipt['ok'] and post('answers',payload)['duplicate']
                pending=cli('answers')
                parts=pending['pending'][0]['parts']
                marks={p['id']:dict(result='pass',reason='合成判据') for p in parts}
                if aid=='lesson':
                    marks[parts[-1]['id']].update(result='fail',error_type=error)
                spec=dict(marks=marks,transfer_checked=aid=='transfer')
                (work/'g.json').write_text(json.dumps(spec),encoding='utf8')
                grade=cli('grade','--submission-id',receipt['submission_id'],'--file','g.json',
                          '--expected-revision',str(pending['revision']))
                assert post('results',payload)['status']=='graded'
                assert grade['next']['artifact_id']==following,grade
            assert grade['completed']==['U1'] and grade['next']['kind']=='finish'
            report=cli('outcomes')['groups'][0]
            assert report['first_transfer']['valid']==report['after_reteach']['valid']==1
            assert report['day1']['due']==report['day7']['due']==0
            print(subject,'HTTP PASS')
        finally:
            os.kill(local['pid'],signal.SIGTERM)


if __name__=='__main__':
    check('paging','内存实验室','belady')
    check('binary32','浮点实验室','normalize')

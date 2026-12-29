"""Time an offline first publish and a no-change publish. Includes CLI startup."""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    def run(command,*args):
        t=time.perf_counter()
        out=subprocess.check_output([sys.executable,str(ROOT/'scripts'/'teacher.py'),command,
                                     '--course','操作系统',*map(str,args)],cwd=work,encoding='utf-8')
        return json.loads(out),round(1000*(time.perf_counter()-t),1)
    src=ROOT/'examples'/'408'
    _, init=run('init','--route',src/'route.json')
    times=[]
    for i in range(6):
        data,ms=run('publish','--mode','offline','--file',src/'unit-01-01.md','--copy-source')
        assert data['cached']==bool(i)
        times.append(ms)
    print(json.dumps(dict(init_ms=init,cold_ms=times[0],warm_ms=times[1:],internal_retries=None)))

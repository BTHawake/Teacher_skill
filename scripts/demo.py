"""Prepare the synthetic 408 course in the caller's workspace."""
import argparse
from pathlib import Path
if __package__:
    from . import teacher
else:
    import teacher

EXAMPLES = Path(__file__).resolve().parents[1]/'examples'/'408'


def build(root, mode='offline', full=True):
    def run(cmd,*args):
        return teacher.execute(teacher.parser().parse_args(
            [cmd,'--workspace-root',str(root),'--course','操作系统',*map(str,args)]))
    if (Path(root)/'teachers'/'操作系统'/'learning-state.json').exists():
        from json import loads
        state=loads((Path(root)/'teachers'/'操作系统'/'learning-state.json').read_text(encoding='utf-8-sig'))
        if state.get('route',{}).get('example_id')!='teacher-408-v5':
            raise ValueError('检测到其他操作系统课程，请在空目录运行试课')
    run('init','--route',EXAMPLES/'route.json')
    paths = sorted(EXAMPLES.glob('unit-*.md'))
    if full:
        paths += sorted(f for f in EXAMPLES.glob('*.md') if f not in paths)
    for path in paths:
        run('publish','--mode',mode,'--copy-source','--file',path)
    return run('next')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offline', action='store_true')
    p.add_argument('--lessons-only',action='store_true')
    args=p.parse_args()
    root=Path.cwd()
    print('正在生成 408 操作系统示例…')
    build(root,'offline' if args.offline else 'local',not args.lessons_only)
    print('课程首页',root/'讲义'/'操作系统'/'index.html')
    if not args.offline:
        from state_store import read
        port=read(root/'teachers'/'操作系统'/'local-server.json')['port']
        print('本机地址 http://127.0.0.1:%d/' % port)

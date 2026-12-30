"""Publish a sample in the caller's workspace. No network needed in offline mode."""
import argparse
from pathlib import Path

if __package__:
    from . import teacher
    from .state_store import Course, read
else:
    import teacher
    from state_store import Course, read

BASE = Path(__file__).resolve().parents[1]/'examples'
EXAMPLES = BASE/'408'
SAMPLES = dict(paging='内存实验室', binary32='浮点实验室', math='方格里的数学', reading='档案与判断', english='英语沟通', coding='算法与边界',
               writing='实用写作', decision='活动策划', recall='标记与记忆', scheduling='调度实验室')
SAMPLES['408'] = '操作系统'


def build(root, mode='offline', full=True, subject='408', followups=False):
    """Retain the v5 build() API for downstream callers. CLI starts with math."""
    folder = EXAMPLES if subject == '408' else BASE/'subjects'/subject
    name = SAMPLES[subject]
    course = Course(root, name)
    route = read(folder/'route.json')
    if course.state.exists() and course.get()['route'].get('example_id') != route['example_id']:
        raise ValueError(f'已存在同名课程《{name}》，请在空目录运行试课')
    if not course.state.exists() and course.public.exists() and any(course.public.iterdir()):
        raise ValueError(f'已有《{name}》文件，请在空目录运行试课')

    def run(cmd,*args):
        return teacher.execute(teacher.parser().parse_args(
            [cmd,'--workspace-root',str(root),'--course',name,*map(str,args)]))

    run('init','--route',folder/'route.json')
    paths = sorted(folder.glob('unit-*.md')) if subject == '408' else [folder/'lesson.md']
    if full:
        paths += sorted(f for f in folder.glob('*.md') if f not in paths)
    for path in paths:
        run('publish','--mode',mode,'--copy-source','--file',path)
    if full:
        for path in sorted((folder/'bank').glob('*.md')):
            if path.stem not in course.get()['artifacts']:
                selector = ['--error-type',path.stem] if path.stem in ('belady','opt','normalize') else []
                run('reserve','--file',path,'--mode',mode,*selector)
    if followups:
        for window in ('day1','day7'):
            if window not in course.get()['artifacts']:
                run('reserve','--file',folder/'followups'/(window+'.md'),'--window',window,'--mode',mode)
    return run('next')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--subject',choices=SAMPLES,default='math')
    p.add_argument('--offline',action='store_true')
    p.add_argument('--lessons-only',action='store_true')
    p.add_argument('--followups',action='store_true',help='启用次日和七日独立复测')
    args = p.parse_args()
    if args.followups and args.subject=='408':
        p.error('原版 408 单元保留原复习设计，请使用 paging 或 binary32 试用定时复测')
    root = Path.cwd()
    course = Course(root, SAMPLES[args.subject])
    print(f'正在生成《{course.name}》…')
    build(root,'offline' if args.offline else 'local',not args.lessons_only,args.subject,args.followups)
    print('课程首页',course.public/'index.html')
    if not args.offline:
        port = read(course.private/'local-server.json')['port']
        print('本机地址 http://127.0.0.1:%d/' % port)

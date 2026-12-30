"""Build a read-only sample gallery from the real demo publisher."""
import argparse
from html import escape
from pathlib import Path
import tempfile
from urllib.parse import unquote, urlsplit

if __package__:
    from . import demo, verify_page, publication
    from .state_store import VERSION
else:
    import demo, verify_page, publication
    from state_store import VERSION

CARDS = {
    'paging': ('操作系统', '多给一个页框，怎么反而缺页更多？', '在第五步停住，对照四种算法换出的页。'),
    'binary32': ('计算机组成原理', '两个数相加，为什么指数反而减小？', '从数量级预测走到 32 位编码，再反向验算。'),
    'math': ('数学推理', '围栏一样长，菜地就一样大吗？', '拖动宽度，数一数多出了几格。'),
    'reading': ('史料阅读', '一张告示能证明开门了吗？', '从值班簿里找到一句反证。'),
    'english': ('英语表达', '怎么让同事一看就知道该怎么回复？', '换一个介词，比较两个时间约定。'),
    'coding': ('程序设计', '找到一个 4，为什么还要继续找？', '跟踪二分查找的左右边界。'),
    'writing': ('写作修改', '第一次来的人能找到教室吗？', '给陌生读者改一条路线指引。'),
    'decision': ('活动策划', '读书会选场地，最便宜就够了吗？', '改变到场人数，找出改选的时刻。'),
    'recall': ('识记辨别', '三枚印记，怎样不再混淆？', '撤掉选项，试试从两端回忆。'),
    'scheduling': ('计算机专题', '短任务后来，谁先用处理器？', '切换时间片，对照按比例画出的执行区间。'),
    '408': ('原版专项', '谁能打断一个死循环？', '从内核接管开始，体验 U1 四课与配套练习。'),
}


def catalog():
    cards = []
    for i, (key,(subject,title,action)) in enumerate(CARDS.items(),1):
        start = 'unit-01-01' if key=='408' else 'lesson'
        links = f'<a class="start" href="{key}/{start}.html">进入课堂 <span>→</span></a>'
        if key!='408':
            links += f'<a href="{key}/transfer.html">独立变式</a>'
        links += f'<a href="{key}/index.html">课程目录</a>'
        cards.append(f'<article><header><span>{escape(subject)}</span><small>{i:02d}</small></header>'
                     f'<h2>{escape(title)}</h2><p>{escape(action)}</p><footer>{links}</footer></article>')
    return (Path(__file__).with_name('gallery_template.html').read_text(encoding='utf-8')
            .replace('<!--VERSION-->', VERSION).replace('<!--CARDS-->', '\n'.join(cards)))


def build(target):
    target=Path(target)
    if target.exists():
        raise ValueError('请指定尚不存在的输出目录')
    target.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        for key,course in demo.SAMPLES.items():
            demo.build(root,subject=key)
            folder=target/key
            folder.mkdir()
            for src in (root/'讲义'/course).glob('*.html'):
                page=src.read_text(encoding='utf-8')
                if str(root) in page or 'data-api-token=' in page or 'class="btn btn-primary quiz-submit"' in page:
                    raise ValueError('离线课件含工作区信息或在线交卷按钮')
                anchor = '<a class="gallery-back" href="../index.html">← 全部试课</a>'
                page=page.replace('</main>',anchor+'</main>',1)
                if anchor not in page:
                    raise ValueError('未找到课件主区域 '+src.name)
                (folder/src.name).write_text(page,encoding='utf-8')
    (target/'index.html').write_text(catalog(),encoding='utf-8')
    for page in target.rglob('*.html'):
        if not verify_page.verify_file(page)['ok']:
            raise ValueError('页面结构校验失败 '+str(page))
        parser=publication.Links()
        parser.feed(page.read_text(encoding='utf-8'))
        for href in parser.links:
            url=urlsplit(href)
            if url.scheme or not url.path:
                continue
            path=(page.parent/unquote(url.path)).resolve()
            if not path.is_relative_to(target.resolve()) or not path.is_file():
                raise ValueError('示例内链接失效 '+href)
    return target/'index.html'


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    print(build(p.parse_args().output))

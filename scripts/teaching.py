"""Small teaching briefs. Select the assessed performance before the subject."""
from __future__ import annotations

# opener, model, acceptable evidence, changed condition, optional medium
PROFILES = {
    'general': ('拿出一个具体例子，先试着判断或做一步。', '完整示范，把选择和理由一一对应。',
                '给一份未见过的任务，指出完成标准和自检办法。', '改一个会影响判断的条件，再解释如何调整。', '实物描述或对照样例'),
    'recall': ('给一个线索，先不看选项回忆。', '把易混项放在一起，找能排除邻项的特征。',
               '撤掉线索后独立提取，并辨认一个近似干扰项。', '换提示方向、上下文或分类对象，延迟再测。', '遮盖卡或分类表'),
    'reason': ('先估数量级、方向或可行性。', '翻译已知量，经关键关系推到结论，换一种方法验算。',
               '独立写出关键依据、结论与核验，接受等价推导。', '撤销一项前提或逆向求解，检查原结论还能否成立。', '关系图、数轴或参数对照'),
    'procedure': ('给最小输入，先试第一步。', '跟踪每一步的条件、动作与状态，解释为什么不会丢失正确结果。',
                  '用新输入执行，交出关键中间状态和验证结果。', '改变初始状态、顺序或边界，让旧办法暴露失效点。', '状态表、逐步推演或比例时间轴'),
    'evidence': ('读一小段可定位材料，先分清观察和推断。', '并列两种解释，逐条权衡支持、反证和材料缺口。',
                 '引用准确，证据能支持主张，回应竞争解释并限定结论。允许多解。', '增加一条冲突证据或更换来源，重估结论的强弱。', '原文批注或证据对照'),
    'language': ('明确说给谁听，在什么场合，希望对方做什么。', '保持意图不变，只改一个表达，比较语义、语气或搭配。',
                 '在新场景产出完整表达，按意思、自然度和场合评价，接受合理变体。', '更换受众、关系或交流目的，再改写并说明选择。', '最小对比或短对话'),
    'create': ('给一个真实用途，先交一小段草稿或动作描述。', '示范修改前后，指出每次修改解决了哪个可观察的问题。',
               '交作品或过程证据，按事先公开的分项标准给具体修改建议。未观察到的技能保留未知。', '改变受众、材料或限制，提交修订并解释取舍。', '样稿对照或评价量表'),
    'decision': ('说明目标与限制，先选一种方案。', '逐项权衡备选方案、代价和不确定性，指出可能翻转决策的条件。',
                 '新情境下给出选择、证据、放弃的收益和重新评估的触发点。', '更换优先级或资源约束，重新比较可行方案。', '决策表或情境切换'),
}
LEVELS = {
    'unknown': '用一次低门槛尝试探查基础，跳过时保留未知。',
    'beginner': '从熟悉场景讲清目标、最少术语和一个先修动作，再进入正式任务。',
    'intermediate': '给半成品，让学生补最容易跳过的一步并自检。',
    'advanced': '从反例、歧义或多种解法切入，按表现回补先修。',
}
DEFAULTS = {}
for task, subjects in {
    'reason': 'math 数学 physics 物理 chemistry 化学',
    'procedure': 'programming 编程 408 操作系统',
    'language': 'english 英语 法语 日语',
    'evidence': 'chinese 语文 历史 history 阅读',
    'create': '写作 设计 美术',
    'decision': '管理 项目管理',
}.items():
    DEFAULTS.update(dict.fromkeys(subjects.split(), task))


def options(args):
    return {name: getattr(args, name) for name in ('task','level','subject','exam')
            if getattr(args, name, None) is not None}


def brief(course, route, unit, args, learner=None):
    settings = {}
    for layer in (route, unit):
        block = layer.get('teaching', {})
        if not isinstance(block, dict):
            raise ValueError('teaching 须为对象')
        settings.update(block)
    settings.update(options(args))
    subject = settings.get('subject') or unit.get('subject') or route.get('subject') or course
    if not isinstance(subject, str):
        raise ValueError('subject 须为文本')
    task = settings.get('task', 'auto')
    if task == 'auto':
        task = DEFAULTS.get(subject.strip().lower(), 'general')
    level = settings.get('level', learner if learner in tuple(LEVELS) else 'unknown')
    exam = settings.get('exam', False)
    if task not in tuple(PROFILES) or level not in tuple(LEVELS) or type(exam) is not bool:
        raise ValueError('请核对 teaching.task、level 和 exam')
    opener, model, evidence, transfer, media = PROFILES[task]
    cue = {
        'procedure':'先展示每次操作前后的状态，再指出第一个会改变结果的选择。过程较长时使用 depth: trace。',
        'reason':'保留中间量、单位和反算，解释何时失效。多步计算可用 depth: derive。',
        'evidence':'对齐原文、推断、竞争解释和证据缺口。并排比较时用 depth: compare。',
        'language':'先写听者可能理解的意思，再对照最少改动的两种表达。',
        'create':'对照作品修改前后，用受众的任务检验改动，允许合理异解。',
        'decision':'改变一个约束或偏好，展示选择如何翻转及何时无解。',
        'recall':'撤掉提示，再反向提取，并说明一个近邻为什么不合适。'
    }.get(task,'把关键判断和理由连起来，用一个边界情况复核。')
    return dict(depth_check=cue,subject=subject or '未指定', task=task, level=level, scaffold=LEVELS[level],
                opener=opener, model=model, evidence=evidence, transfer=transfer, optional_media=media,
                exam=exam, assessment=('按明确的考试范围对照题型和给分点，区分真题与自拟题。'
                                      if exam else '在真实用途下独立完成，按可观察表现给反馈。'))


def navigation(meta, headings, count, delivery, link):
    first = meta.get('first_step') or next(('从「'+h['text']+'」开始。' for h in headings if h['level']==2),
                                           '先试做开头的任务。')
    submit = ('在答题卡复制或导出答卷，回到原对话交给老师。'
              if delivery == 'offline' else '在答题卡提交。未收到通知时，回到对话说“答好了”。')
    return dict(title=meta['title'], first_step=first, questions=count, submit=submit,
                verified_link=link or None)

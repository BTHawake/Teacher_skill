# Teacher Skill 5.3.0

你可以让老师教数学、读材料、练表达或改作品。先选学习者要完成的任务，再决定怎样示范和评价。课件是可交互的单文件 HTML，答疑与判读留在对话中。Python 3.9+ 标准库负责发布、交卷、记录与下一步，宿主模型或老师负责内容和开放题评价。

[使用手册](docs/使用手册.md) · [教学与计划](docs/v5.3.0-教学与计划.md) · [DeepSeek 复测单](examples/evaluation/DeepSeek-v5.3.0.md) · [v5.2.0 开发基线](docs/Teacher_skill-v5.2.0-开发基线.md) · [验收记录](docs/验收记录-v5.3.0.md) · [变更](CHANGELOG.md) · [English](README_EN.md)

## 5.3.0 试用重点

先试页面置换和浮点相消。观察预测、推演、纠错与反向验证是否连贯。课程首页突出当前单元，老师可以根据实际表现把计划调整与评分一起提交。可按需预留后续练习，匹配时才开放入口。`python scripts/demo.py --subject paging --followups` 可生成含两次复测的示例。首次使用请在空的学习目录通过安装路径运行脚本。`followup` 查看时段，`sync` 刷新静态首页，`outcomes` 查看有效独立作答和覆盖率。

当前为可试用的工程候选版。未验证真实学生学习收益或 DeepSeek 账单变化。完整交付包根目录的 `Git/` 是本版升级材料，源码目录内的同名文件夹保留早期版本历史。

## 先试一课

解压整个交付包，打开同级的 `离线试课/index.html`。静态样课能试答、看提示、导出，无法把进度写回你自己的工作区。要保留正式记录，加载包含 SKILL.md 的完整 Teacher_skill 目录，或在自己的空目录运行下面的命令。不要把整个交付包当作技能安装。

```powershell
$S = 'D:\工具\Teacher_skill'
python "$S\scripts\teacher.py" --version
python "$S\scripts\teacher.py" plan --subject 语文 --task create --level beginner
python "$S\scripts\demo.py" --subject reading
```

macOS 或 Linux 可用 `python3 /实际路径/Teacher_skill/scripts/demo.py --subject reading`。打开打印的本机链接。静态输出加 `--offline`，只生成正课加 `--lessons-only`。无参数从数学开始。课堂保存在当前目录的 `讲义/<课程>/`，学习状态和每版题卡、答卷与评分在 `teachers/<课程>/`。

| demo.py 的 --subject | 学生要做的事 | 首测后独立变式 |
|---|---|---|
| paging | 对照四种页面置换策略与 Clock 指针 | 反推造成分歧的操作 |
| binary32 | 预测数量级，对阶相消并读回编码 | 由结果反求输入 |
| math | 通过方格判断周长和面积的关系 | 一边改用墙 |
| reading | 从虚构档案判断计划有没有执行 | 两个来源存在转抄 |
| english | 写一条清楚得体的英文请求 | 截止时间改为共同上线时间 |
| coding | 二分找第一个不小于目标的位置 | 改为严格大于 |
| writing | 修改给陌生读者的路线指引 | 接收者已走到中途，终点改变 |
| decision | 按硬条件和偏好挑选场地 | 偏好改变，预算收紧 |
| recall | 记住并区分三种自拟标记 | 只剩部分线索 |
| scheduling | 读调度甘特图，观察六种时间片 | 改变同时入队的顺序 |
| 408 | 保留原操作系统示例，U1 四课 | 四份变式及补讲、短练、复习 |

## 让老师生成新课

宿主加载 `SKILL.md` 后可以直接说“教我读两份意见相反的材料。我容易把作者的推测当事实，先让我试着判断，再给新材料练习”。宿主按目标选择本课的 `--task`。示例名称只用于演示，任意学科可用自己的课程名。课件写法见 [讲稿模板](prompts/lesson_template.md)，其他学科与风格见 [学科插件](ref/subject-plugins.md)。

已有 v5.0.0 课程在原工作区续用。升级前保留整课副本。早期课程先预演迁移，步骤见手册。原始基线、旧版说明和旧验收报告仅供回查。

## 开发验证

```bash
python -m unittest discover -s tests -q
python tests/course_cycle.py
python tests/adaptive_cycle.py
node tests/classroom_interactions.cjs examples/deep-lesson.html
node tests/answers_v2.cjs
node tests/experiment.cjs
python scripts/usage_report.py examples/evaluation/usage-synthetic.jsonl
python tests/benchmark.py
python scripts/gallery.py sample-gallery
```

最后一条命令会在尚不存在的 sample-gallery 文件夹重新生成 11 门离线示例，共 43 个 HTML 文件。浏览器回归入口为 `python tests/browser_check.py`，测试环境另需 Playwright 和 Chromium。课堂运行无需 Node 或 Playwright。

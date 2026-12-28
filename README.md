# Teacher Skill 5.0.0

用本地 Markdown 讲稿生成单文件 HTML 课堂。学生先预测、再推演、分问作答。老师按证据批改，首页给出一个可执行的下一步。课程数据保存在上课时打开的工作目录。

[使用手册](docs/使用手册.md) · [改造基线](docs/Teacher_skill-改造基线.md) · [更新日志](CHANGELOG.md) · [验收报告](docs/验收报告.md) · [English](README_EN.md)

## 三种开始方式

- **看样课**　交付包中的 `离线试课/index.html` 可以直接打开。U1 有四节课，路线共 17 个示例单元。页面支持预测、分步推演、复制问题和导出答卷。打包静态样例用于试读，正式记录请在自己的工作目录重新生成。
- **体验本机交卷**　在希望保存试课的空目录执行下面的命令。把示例安装路径换成解压后的项目目录。启动后打开打印的本机链接。服务监听本机，答卷不会自动发到聊天。
- **作为技能使用**　把包含 `SKILL.md` 的完整项目目录作为宿主的 `teacher` 技能加载。首次只需读入口。旧安装方式见[原项目说明](README-v4.md#安装)。从原远程重新下载可能得到旧版，以 `teacher.py --version` 为准。

```powershell
$Skill = 'D:\工具\Teacher_skill'
python "$Skill\scripts\demo.py"
```

macOS 或 Linux 运行 `python3 /实际安装路径/Teacher_skill/scripts/demo.py`。用 `--offline` 可只构建文件，增加 `--lessons-only` 仅构建四节正课。已有同名非示例课程时，示例命令会停止。运行时只用 Python 3.9+ 标准库及现代浏览器。模型由宿主提供，开放题需要老师按评分依据判读。

## 从哪里看结果

| 需要的内容 | 位置 |
|---|---|
| 课程首页、讲稿和课件 | `讲义/操作系统/` |
| 原始提交、批改与每版评分标准 | `teachers/操作系统/submissions/`、`grades/`、`sheets/` |
| 当前学习状态 | `teachers/操作系统/learning-state.json` |
| 新手使用、迁移、回退与 DSH | [使用手册](docs/使用手册.md) |
| 学科插件与定制风格 | [学科协议](ref/subject-plugins.md)、[408 专项](subjects/408-teacher-SKILL.md)、[人物素材](ref/persona-intake.md) |
| 新旧版可比的测评任务 | [三学科对照评测](examples/evaluation/tasks.md) |

## 开发验证

在本项目根目录运行。课堂本身无需 Node 或 Playwright。

```bash
python -m unittest discover -s tests -q
python scripts/check_lesson.py examples/deep-lesson.md
python scripts/verify_page.py --file examples/deep-lesson.html
node tests/classroom_interactions.cjs examples/deep-lesson.html
node tests/answers_v2.cjs
python tests/benchmark.py
```

桌面与移动宽度回归入口为 `python tests/browser_check.py`，需要测试环境已安装 Python Playwright 和 Chromium。GitHub Actions 单独设置了浏览器测试作业。原始 v4 文档作为兼容资料保留。涉及学情写入、宿主、交卷和发布时以本版手册为准。

> 此页保留 v4 兼容资料。v5 学情、发布、主链接及交卷以 [使用手册](../docs/使用手册.md) 和 [交付流程](lesson-delivery.md) 为准。

# 子模块引用

在教学过程中，根据需要加载以下模块：

## 通用模块

- `ref/teaching-sop.md` — **核心**：完整教学流程（Phase 0-5 全部步骤 + 工具规则 + 通用规则）
- `ref/management-commands.md` — 管理命令表 + 进化模式 + 教学档案结构
- `ref/teaching-strategies.md` — 三级教学策略详细定义（强/中/弱）
- `ref/teaching-techniques.md` — 通俗化讲解技巧和类比库
- `ref/question-templates.md` — 各类型题目的出题模板
- `ref/learner-diagnosis.md` — 学情诊断详细指南
- `ref/cross-disciplinary-thinking.md` — 跨学科思维教学模块（知识联网、举一反三、联想激发）
- `ref/verification-framework.md` — 教学效果验证框架（检测题类型、评分标准、教学调整规则）
- `ref/extraction-framework.md` — 统一提取框架（四维提取 + 三重验证，v2.4 新增）
- `ref/skill-to-curriculum-guide.md` — 技能教学操作指引
- `ref/nuwa-absorption.md` — 女娲.skill 吸收分析报告（v2.3）
- `ref/reverse-distillation-report.md` — 技能教学调研报告（生态分析）
- `ref/improvement-roadmap.md` — 改进计划与版本路线图（v4.2 更新）
- `ref/deliberate-practice-research.md` — 刻意练习调研报告（v2.5 设计依据）
- `ref/forgetting-curve-research.md` — 艾宾浩斯遗忘曲线调研（v2.6 间隔复习设计依据）
- `ref/unified-extraction-research.md` — 统一提取管道调研（v2.4 设计依据）
- `ref/html-lessons.md` — **HTML 课件格式指南**（deck/quiz/图示/答题卡/服务/排错）
- `ref/dsh-hosting.md` — **DSH 宿主选择**（插件/独立服务/静态导出、探测与链接规则）
- `ref/html-first-teaching.md` — **HTML-first 教学法**（课堂/聊天分工、课件生成、批改与补讲）
- `ref/adaptive-teaching.md` — **自适应教学引擎**（掌握度、决策规则、练习与复习）
- `ref/subject-plugins.md` — **学科插件协议**（knowledge / methodology 分流、微流程表）

## 提示词模板

- `prompts/lesson_template.md` — 单元分步课件 Markdown 模板（deck + quiz + 图示）
- `prompts/practice_template.md` — 练习页模板（薄弱点变式 + 折叠答案）
- `prompts/reteach_template.md` — 补讲页模板（换表征 + 2 道变式）
- `prompts/review_template.md` — 复习页模板（到期回顾 + 1 道检测）
- `prompts/intake.md` / `prompts/style-extractor.md` / `prompts/teaching_builder.md` 等 — 教学档案相关模板

## 脚本

- `scripts/check_lesson.py` — 课件结构与题目检查。
- `scripts/classroom.py`、`scripts/ui/` — 试用版的课堂组件与嵌入资源。

- `scripts/lesson_html.py` — **v4.2**：Markdown → 分步 HTML 课件 + 答题卡 + 课程目录
- `scripts/dsh_host.py` — **v4.2**：探测 DSH 插件/课程服务/空闲端口，给出链接决策
- `scripts/dsh_register.py` — **v4.2**：把 AI 判断的 workspace root 写入插件注册表
- `scripts/verify_page.py` — **v4.2**：验收文件完整性与 HTTP 可打开性，输出 PASS/FAIL
- `scripts/course_server.py` — **v4.2**：本地课件服务 + 答题卡提交写入 `answers/latest.json`
- `scripts/mastery.py` — **v4.2**：掌握度记录、复习调度、下一步建议、薄弱点练习目标
- `scripts/generate_quiz.py` — 自动生成练习题
- `scripts/evaluate_answer.py` — 评估用户答案并给出反馈
- `scripts/track_progress.py` — 追踪学习进度
- `scripts/learning_state.py` — 学习状态持久化管理（v2.1 新增）
- `scripts/skill_writer.py` — 教学档案文件管理器
- `scripts/reverse_distill.py` — 技能教学分析工具（v2.1）
- `scripts/extract_subtitle.py` — 从视频链接/本地文件提取字幕
- `tests/` — 单元测试（`python -m unittest discover -s tests`）

## 学科专用教学策略

| 学科 | 类型 | 文件 | 触发词 |
|------|------|------|--------|
| **数学** | knowledge | `subjects/math-teacher-SKILL.md` | 数学、公式、计算、证明、方程、函数、微积分、概率 |
| **编程** | knowledge | `subjects/programming-teacher-SKILL.md` | 编程、代码、Python、JavaScript、开发、算法、数据结构 |
| **语文** | knowledge | `subjects/chinese-teacher-SKILL.md` | 语文、文言文、古诗、阅读、写作、作文、文学 |
| **英语** | knowledge | `subjects/english-teacher-SKILL.md` | 英语、英文、语法、单词、雅思、托福、四六级 |
| **物理** | knowledge | `subjects/physics-teacher-SKILL.md` | 物理、力学、电学、热学、光学、运动、牛顿 |
| **化学** | knowledge | `subjects/chemistry-teacher-SKILL.md` | 化学、反应、方程式、配平、酸碱、有机化学 |
| **历史** | knowledge | `subjects/history-teacher-SKILL.md` | 历史、朝代、古代史、近代史、时间线、历史人物 |
| **生物** | knowledge | `subjects/biology-teacher-SKILL.md` | 生物、细胞、基因、遗传、进化、生态、人体 |
| **AI / 人工智能** | knowledge | `subjects/ai-teacher-SKILL.md` | AI、大模型、LLM、ChatGPT、Claude、DeepSeek、Prompt、Agent、智能体、MCP、RAG、AI工具 |
| **费曼思维**（反蒸馏） | methodology | `subjects/feynman-teacher-SKILL.md` | 费曼、Feynman、反自欺、货物崇拜、第一性原理、科学思维、批判性思维、命名≠理解 |

当用户提到的学科与上表匹配时，读取对应文件，先看 frontmatter 的 `type`，再执行文件内的「执行微流程（v4.0）」。如果用户没有明确学科，使用默认教学策略；自定义学科按 `subjects/_template-SKILL.md` 扩展。

---

# 版本历史

| 版本 | 说明 |
|------|------|
| v2.0.0 | 新增跨学科思维模块 + AI 学科 + 7 个新学科 |
| v2.1.0 | 教学流程从 SKILL.md 拆分独立，新增学习状态管理，新增验证回路 |
| v2.2.0 | 技能教学：从开源 skill / 网络资料生成课程；中间确认点 |
| v2.3.0 | 吸收女娲.skill 的双 Agent 审查与增量更新模式 |
| v2.4.0 | 统一提取管道（四维提取 + 三重验证） |
| v2.5.0 | 刻意练习循环 + 心智演练 |
| v2.6.0 | 艾宾浩斯间隔复习 + 学习状态持久化增强 |
| v2.7.0 | 渐进式路径 + 教学错误纠正流程 |
| v2.8.0 | 课前搜索、评估检测系统、应试套路教学法 |
| **v3.0.0** | HTML 讲义/练习导出 + 课程复习目录；学科插件化（knowledge / methodology 分流）；轻量启动模式；搜索失败优雅降级；单元测试 + CI |
| **v4.0.0** | **HTML-first：分步 deck 主课堂 + 答题卡提交服务 + 补讲/练习/复习页；动画、主题、翻转卡、图示 DSL（flow/layers/timeline/cycle/compare/bars）；AI 读取 `answers/latest.json` 批改** |
| **v4.1.0** | **DSH 宿主探测：优先同源 `/teacher` 插件，其次独立课程服务，自动给可直接打开的链接；插件独立仓库 dsh-Teacher-skill；答题卡支持 `--api-path` / workspace / token** |
| **v4.1.1** | **远程链接修复：不再发 `127.0.0.1` 绝对地址；当时默认根相对，v4.3.2 已修正为仅根路径可用** |
| **v4.2.0** | **DSH 缺插件先提醒安装、8765 标注临时回退；网页顶部栏新增 `← 返回对话`（opener → referrer → DSH 根路径）** |
| **v4.3.0** | **workspace 注册表：AI 用 pwd 判断并写 `~/.dsh/teacher-workspaces.json`；插件去硬编码；fallback 端口由 AI 自选（`--port 0`）；主课件稳定编号 `unit-04`，源文件默认不复制** |
| **v4.3.1** | **试听反馈修复：公式多行保留、步数统一、移动端顶栏不换行、`--port 0` flush、独立服务文档 URL 修正** |
| **v4.3.2** | **PublicBase：`dsh_host` 输出 `share_link`/`link_mode`/`base_path`；子路径必须 `--public-base`** |
| **v4.3.3** | **DSH 聊天修正：根相对会被前端当工作区文件拦截；聊天一律发绝对 `share_link`，根路径也要 PublicBase** |

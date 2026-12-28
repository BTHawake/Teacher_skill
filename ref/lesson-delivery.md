# HTML 课件（v4.2）：主课堂 + 自动选宿主

每单元生成一个**分步课件**，用户看 HTML 学习；聊天只负责答疑、批改和决策。

```
讲义/计算机组成原理/
├── index.html                     # 课程地图：进度、到期复习、薄弱点、AI 建议
├── unit-04.html         # 分步 deck：讲义 + 图示 + 答题卡
├── unit-04.md           # 源文件（可改后 rebuild）
├── practice-04-错题变式.html       # 练习页
├── reteach-04-位权.html            # 补讲页
└── answers/latest.json             # 答题卡提交（AI 读取）
```

主课件用稳定编号 `unit-04.md/html`，标题只放 frontmatter。源文件直接写进 `讲义/<course>/`；**build 默认不复制源文件**，只有显式 `--copy-source` 才复制。

### 第一步：探测宿主，不要默认开 8765

```bash
python scripts/dsh_host.py --course "计算机组成原理" \
  --workspace "TeacherSkillEditor" --json
```

按 `mode` 决策：

| mode | 做法 | 发给用户 |
|------|------|----------|
| `dsh-plugin` | 用 `/teacher/` 同源挂载 | DSH 聊天只发 `share_link`；没有就先问 PublicBase |
| `dsh-plugin-register-required` | 插件已装但 workspace 没注册 | 先 `dsh_register.py`，再 build |
| `dsh-plugin-missing` | DSH 可达但插件没挂；**先提醒安装**，不静默回退 | 说明 8765 只是临时方案；等用户确认 |
| `course-server`（已有） | 复用现有服务 | 现有 `http://...` 链接（临时模式） |
| `course-server`（需启动） | 启动课程服务 | `http://127.0.0.1:<port>/...`（临时模式） |

**链接选择（DSH 聊天不要发根相对）：**

- DSH 聊天里 `/teacher/...` 会被前端当成工作区文件拦截，不发
- `share_link` 有值 → 发它
- 没有 `share_link` → 问用户完整 DSH 地址，或设置 `DSH_PUBLIC_URL` 后重跑
- `link` / 根相对只用于页面内部、独立 HTML、非 DSH 场景
- PublicBase 优先级：`--public-base` > `DSH_PUBLIC_URL` / `DSH_WEB_PUBLIC_URL` > 问用户

**注册工作区：**

```bash
python scripts/dsh_register.py --workspace-root "$PWD" --workspace "<workspace>"
```

这是 AI 自己判断 workspace 后的动作；插件只服务注册过的根。旧版插件没有 `workspaces` 字段时，按 legacy `workspaceRoot` 继续用。

**优先级**：DSH 插件 > 已有课程服务 > 新开端口。远程 DSH 首选插件，避免 8765 转发。

### 缺插件时的聊天话术

检测到 `dsh-plugin-missing` 时，先说清楚再动手：

> 检测到你在 DSH 上，但 `/teacher` 插件还没装。\
> 8765 只是临时回退，需要额外端口转发；装插件后链接直接跟着 DSH 域名走。\
> 要现在装吗？（安装需要重启一次 DSH）

用户确认后才安装；不装才用 `fallback`，并在聊天里标注“临时链接”。不要偷偷改 `~/.dsh` 或重启 DSH。

### 网页里的“返回对话”

DSH `/teacher/` 页面的顶部栏有 `← 返回对话`：
优先聚焦 `window.opener`，其次回 `document.referrer`，最后回 DSH 根路径。独立 8765 / `file://` 页面不显示，避免误跳课程目录。

### 插件模式（远程 DSH 首选）

插件仓库：`git@github.com:BTHawake/dsh-Teacher-skill.git`（独立仓库，不在本 skill 内）。

安装后生成：

```bash
python scripts/lesson_html.py build --course "计算机组成原理" \
  --file "讲义/计算机组成原理/unit-04.md" \
  --state "teachers/计算机组成原理/learning-state.json" \
  --api-path "/teacher/api/answers" \
  --workspace "TeacherSkillEditor"
```

发链接：

```markdown
[打开第 4 单元课件](填入探测结果中的绝对地址，指向 unit-04.html)
```

### 独立服务模式

```bash
# 1. 启动本地课件服务（后台运行）
mkdir -p "$PWD/讲义/计算机组成原理"
python scripts/course_server.py --course "计算机组成原理" --port 0

# 2. 生成课件
python scripts/lesson_html.py build --course "计算机组成原理" \
  --file "讲义/计算机组成原理/unit-04.md" \
  --state "teachers/计算机组成原理/learning-state.json" \
  --server-url "http://127.0.0.1:<实际端口>"
```

### 生成后必须验活（AI 自己干）

不要“生成完就把链接发出去”。每次都要：

1. 先用 `pwd` 确认当前是课程工作区；路径含 `Teacher_skill` 或 `.dsh/skills` 时不要在这里生成
2. 先跑 `dsh_host.py --json`：
   - `dsh-plugin` → 继续
   - `dsh-plugin-register-required` → 先 `dsh_register.py --workspace-root "$PWD" --workspace "<workspace>"`
   - `dsh-plugin-missing` → 先提醒安装，不静默用 8765
3. 用绝对路径输出：`--output-dir "$PWD/讲义"`；build 后看它打印的 `html_path`
4. 验文件 + 验 HTTP：

```bash
python scripts/verify_page.py \
  --file "$PWD/讲义/计算机组成原理/unit-04.html" \
  --url "http://127.0.0.1:3080/teacher/TeacherSkillEditor/计算机组成原理/unit-04.html"
```

5. 只有输出 `RESULT: PASS` 才发链接；`FAIL` 时先修路径/服务，不要发坏链接
6. 有浏览器工具时，再打开一次并截图确认不是空白页

独立 8765 模式把 `--url` 换成 `http://127.0.0.1:8765/...`。

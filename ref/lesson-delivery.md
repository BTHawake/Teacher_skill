# v5 交付

在用户启动目录调用安装路径下的 `scripts/teacher.py`，首次用 doctor，后续按需 prepare、publish、answers、grade、next。每次提供课程名。讲稿和 HTML 默认在当前目录的 `讲义/<课程>`，学情与原始证据在 `teachers/<课程>`。不改到技能目录，不自动注册，不因未登录重装插件。

- 本机用 `publish --mode local`。校验服务目录和页面内容后才发链接。
- 离线用 `--mode offline`。说明交卷需要复制或导出。作为课件目录一起交付时保留 index.html。
- DSH 用 `--mode dsh --remote --dsh-url 宿主 --public-base 学生入口`。只发返回的非空 link。若 401，使用宿主授权上下文复查一次。403 检查权限，404 或登录页检查前缀。没有绑定或页面证据就交付文件。
- 改稿后先比对错误，按原稿编号重新发布。不要替换旧答卷或原始状态。只有用户明确授权时登记新映射。

命令样例、故障处理和回退见 [使用手册](../docs/使用手册.md)。

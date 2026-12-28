# Teacher Skill 5.0.0

Local Markdown lessons with browser interactions, a versioned answer sheet, auditable grading and an evidence-based course home. The ten subject workflows are retained, with a new Chinese 408 specialization. The classroom uses vanilla JS and the Python 3.9+ standard library.

From an empty learning workspace run `python /path/to/Teacher_skill/scripts/demo.py` and open the printed loopback URL. Add `--offline` to build without starting a service. The four lessons cover Unit 1 of a 17-unit sample route. Use the HTML folder included in the delivery for read-only exploration. Generate your own workspace to keep records.

Use `scripts/teacher.py` with `init`, `prepare`, `publish`, `answers`, `grade`, `next`, `doctor` and `migrate`. Each command takes `--course`. The default workspace is the caller's current directory. Use a dry run before migrating legacy state. The host or teacher judges open-ended answers. Embedded solutions in self-study files do not provide exam security.

[Chinese manual](docs/使用手册.md) · [Checks and limitations](docs/验收报告.md) · [Legacy installation notes](README_EN-v4.md)

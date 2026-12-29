# 针对性练习与迁移

读取 next 的单元、目标、实际题量、缺项与 action_id。选择与第一处分歧直接相关的短任务。题数按父题计算。需要分开观察的行为各设小问，用独立的 criterion、提示和讲解。

- practice 参考 `examples/408/practice-control.md`。用 learning 模式，先辨析再应用。选择题可按选项顺序给 feedback。只补缺项时另设 `purpose: missing`，保留原问题背景，只问漏掉的内容。
- first 是新题首测，variant 是改变情境或条件的独立变式。均使用 `kind: practice` 与 `mode: assessment`，assessment_kind 分别为 first、variant。变式写明 changed_condition，参见 `examples/subjects/english/transfer.md` 或 `examples/subjects/math/transfer.md`。改变数值不足以验证迁移。
- 用 `teacher.py publish --course 课程 --file 讲稿 --action-id 编号` 绑定决策。老师按独立性和评分项判断，只有确实改变条件才在评分文件中确认 transfer_checked。

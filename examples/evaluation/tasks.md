# 三学科对照测评

A 使用原始 v4.3.3，B 使用本包。保持模型、材料、起始掌握度、时间上限与提示规则一致。每组覆盖先修未知、原题会做但变式失败、基础扎实。独立作答后记录有无使用帮助，第二天交叉使用另一道新题。每人每个时间点只计一份独立首答。不要保存身份信息。

| 主题 | 首次迁移任务 | 次日新题 | 评分要点 |
|---|---|---|---|
| 408 | 取消抢占时钟后，仅靠网络设备事件能否保证每 5 ms 接管一次？ | 系统只在进程进入阻塞时换人，永不阻塞的进程会产生什么后果？ | 说明控制回到内核的必要路径，给出一段无法接管的时间线，分清接管与改选 |
| 二分 | 在 [1,2,2,4] 找第一个大于 2 的位置，说明等号出现时舍弃哪边 | 写出有序序列中小于 3 的元素个数，处理空序列与全小于 3 | 前题零起点结果 3，等于 2 时左界越过中点。后题取首个大于等于 3 的下标，无匹配返回长度。解释区间收缩 |
| 文本证据 | 自拟“她没有回信，却悄悄续缴了父亲的住院费。”冷漠与克制分别能解释什么？ | 自拟“他拒绝了颁奖邀请，把请柬折好，夹在日记里。”能否断言他不在意认可？ | 区分行动事实与动机推断，引用相反细节，给出至少一个可检验的替代解释和所缺材料 |

每次评价分别给正确性、因果完整、错因反馈、边界反例、独立迁移 0–2 分。0 为错误或空缺，1 为部分满足，2 需要能指明具体证据。总分至少 8 且明确没有重大错误才算内容达标。学习效果另报无提示通过数和有效无提示首答数，辅助、缺答与失访分列。

将去标识后的 JSON 数组放到本地私有目录，用 `python scripts/evaluate_course.py 数据.json` 分组汇总。每行按同一供应方、同一计费币种采集。未测值留空，不把工具回显字符叠加到供应方输入 token。工具次数从确认到可打开链接，包括失败。独立批改结果可填 pass、fail、assisted、missing、unknown。下行为未观测模板。

```json
[{"case":"408","variant":"B","start":"unknown","temperature":"cold",
  "first_transfer":null,"next_day":null,"rubric":null,"critical_error":null,
  "open_ms":null,"feedback_ms":null,"tool_calls":null,"internal_retries":null,
  "input_tokens":null,"output_tokens":null,"cache_read_tokens":null,"cache_write_tokens":null,
  "image_units":null,"tool_result_chars":null,"cost":null}]
```

rubric 为包含 accuracy、causality、feedback、boundaries、transfer 的整数对象。每指标少于 20 个观测给出原始值，达到 20 个才显示中位数和 P95。未知不填零。不要将命令行耗时当成学生学习时长。

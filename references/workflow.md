# 工作流与设计理由

## 流程（run_all.py）

```
discover -> extract -> params -> draft -> audit -> assemble
```

| 步骤 | 输入 | 输出 | 关键决策 |
|---|---|---|---|
| discover | 材料目录 | 文件清单（case/task + 材料） | 按扩展名+名称前缀+内容三重分类：config/environment/dataset_card/log/record |
| extract | 各文件 | 六类要素索引 + 材料行缓存 | yaml 子集解析（缩进嵌套）；kv 行支持中文键；日志只收 override/set/winner 行；步骤需 输入/操作/输出/判断 字段 |
| params | 索引 | 参数表（sourced/blocked）+ 追问 | 同名不同值 → 全部 conflict；值比较剥去括注与引号（`[em, f1]` 与 `em, f1（…）` 视为一致） |
| draft | 索引+表 | 章节 markdown + claims + gaps | 数值只从表注入；每处带值文本记录 claim{value,param,locator}；材料行引用一律放反引号 |
| audit | 草稿+索引+表 | 15 项检查 | 数字溯源是双向的：定位重放（值在行内）+ 文中独立数字被 claim 覆盖 |
| assemble | 全部 | 6 产物 + result.json | result.json 携带 case_id 与 output_contract 全部字段、status/uncertainty/changes |

## 数字溯源的边界（NUMBERS_TRACED 的判定口径）

- **算独立数值**：`0.0003`、`128`、`20260214`、表格单元里的 `32`——都必须被
  某条 claim 覆盖（claim 值按词边界包含该数字）。
- **不算独立数值**：标识符内部的数字（`a6000`、`cu121`、`8f4c21e`）与点分
  版本号的截断（`3.11.9` 只算一个值，不拆成 `3.11` 和 `9`）。判定用词边界
  正则 `(?<![0-9A-Za-z_.])\d+(\.\d+)?(?![0-9A-Za-z_.])`。
- **豁免上下文**：标题行、有序列表编号、表格分隔行、反引号内的原文引用
  （命令、材料原句、定位本身）。

## 为什么冲突不取舍

学习率在配置里是 0.0003、日志 override 是 0.0001。哪一个是论文真实运行值，
只有作者知道——Skill 的正确行为是：两行都标 `conflict`、正文一个都不写、
3.7 节生成追问「应以哪个来源为准？」。审计的 `NO_BLOCKED_VALUES_IN_PROSE`
保证 blocked 值不出现在正文陈述句里。

## 限制条件为什么逐条引用

「数据有限，未来工作进一步研究」是零信息量的套话。材料里真实存在的限制
是具体事实：某次运行发散被排除、基线数字来自不同硬件的报告、主结果单次
运行无重复、test 划分只用了一次。draft 把这些原句放进反引号引用并带定位，
`LIMITS_CONCRETE` 检查每条限制都引用了材料且无套话。

## 失败处理

| 情况 | 行为 |
|---|---|
| 缺 case.json | 退出码 2 |
| 某材料解析失败 | 跳过该文件，sources 标注 kind，不影响其余 |
| 要素类缺失 | 对应小节写显式缺口；COVER_SIX 接受「缺口已标注」 |
| 冲突/待确认 | 3.7 节追问；result.uncertainty 逐条列出 |
| 审计 error | status=partial，qa-report 全量列出 |

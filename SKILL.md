---
name: methods-experiments-writer
description: |
  从零散实验材料（配置文件、训练日志、数据集卡片、实验记录、评测协议）撰写
  学术论文的「方法与实验」章节：六类要素（步骤、实验设置、参数、数据集、
  对照、可复现性与限制）逐条还原，每个数值经参数表回溯到材料定位，
  冲突与缺口显式标注交作者确认，不编造任何材料外数值。
---

# 方法与实验章节写作（methods-experiments-writer）

## 用途

把散落的实验材料整理成可执行、可核验、可复现的「方法与实验」章节草稿。
解决四个问题：

| 考察点 | 本 Skill 的做法 |
|---|---|
| 写得全 | 六类要素逐一覆盖；材料缺失的要素写显式缺口说明，不省略 |
| 写得准 | 正文数值只允许来自参数表 `sourced` 行；每条带 `file@line` 定位；冲突取值不擅自取舍 |
| 做得着 | 复现清单（代码版本、环境、命令、数据获取、随机种子、重复次数）逐项带来源 |
| 说得住 | 限制条件逐条引用材料原文（含失败运行、硬件不一致等待确认项）；追问清单交作者 |

## 调用方式

```bash
python scripts/run_all.py --input <materials-dir> --work <work-dir> --out <output-dir> \
    [--built-at 2026-01-01T00:00:00Z]
```

输入目录（`/input`）应包含：

| 文件 | 必需 | 说明 |
|---|---|---|
| `case.json` | 是 | 案例元数据：`case_id`、`section`、`output_contract`、`constraints` |
| `task.md` | 否 | 任务说明（受众、格式要求） |
| `*.yaml / *.yml / *.json` | 可选 | 训练/评测配置（按扩展名解析） |
| `env*.txt` | 可选 | 软硬件环境记录（`key: value` 行） |
| `run*/log*.txt` | 可选 | 训练日志（解析 override 行） |
| `dataset*.md` | 可选 | 数据集卡片（`名称/版本/规模/划分/预处理/下载` 字段） |
| `records.md` 等记录 | 可选 | 实验记录：有序步骤（每步 输入/操作/输出/判断）、基线、重复、注意事项 |
| `eval*.txt` / 协议文件 | 可选 | 评测协议（首行含「协议/评测/protocol」即按协议解析） |

输出目录（写入 6 个产物）：

| 文件 | 内容 |
|---|---|
| `methods-experiments.md` | 章节草稿（3.1–3.7 小节，可编辑） |
| `params.table.md` / `params.table.json` | 参数表：名称、取值、单位、作用对象、来源、定位、状态 |
| `evidence-map.json` | 事实与来源映射：每条 claim 的章节、取值、参数、定位 |
| `qa-report.json` | 审计逐项结果与动作日志 |
| `result.json` | 结果契约：`case_id` + output_contract 全部字段 + status/uncertainty/changes |

`result.json` 的 `status`：`success`（审计 0 error）/ `partial`（有 error，缺口如实说明）。
`uncertainty` 列出全部冲突与材料缺口；`changes` 是逐步动作记录。

## 硬规则（审计兜底）

1. **NUMBERS_TRACED**：正文中每个独立出现的数字必须被某条 claim 覆盖；
   claim 定位必须能在材料原文中重放（值出现在定位行内）。
2. **冲突不取舍**：同名参数在多个来源取值不同 → 全部标记 `conflict`，正文不采用，
   进入「需人工确认」并生成追问。
3. **缺口不补写**：材料缺失的要素写「材料缺口」说明，不编造。
4. **限制条件引用材料**：逐条引用失败运行、不一致、TODO 等原文，不写模板套话。

## 自查方法

```bash
python scripts/selfcheck.py --input examples/demo-case/input   # 17/17：审计重放 + 14 个篡改负例
python src/reproduce.py                                        # 10/10：包级体检（预算/语法/确定性/示例一致）
python scripts/baseline.py --input examples/demo-case/input --work .t/base   # 与朴素模板对照
```

## 最小示例

`examples/demo-case/` 是一组完整输入输出：输入 8 个材料文件（含一个学习率冲突、
一个基线硬件不一致、单次运行无重复三处"待确认"），输出 7 个产物。
示意（非正式案例结果）：`params.table.json` 含 37 条 sourced 与 4 条 blocked 行；
`methods-experiments.md` 的 3.7 节列出学习率冲突追问与硬件不一致确认项。

## 异常处理

| 情况 | 行为 |
|---|---|
| 缺 `case.json` | 退出码 2，不产出 |
| 配置/日志无法解析 | 对应来源跳过并在 sources 中标注 kind，正文不受影响 |
| 同名参数冲突 | 全部 blocked，需人工确认，不写入正文 |
| 材料无某类要素 | 章节对应小节写显式缺口，审计 COVER_SIX 允许（缺口已标注） |
| 审计有 error | `status=partial`，qa-report 列出全部失败项 |

## 适用边界

- 材料需为 UTF-8 文本（yaml/json/md/txt）；PDF 等二进制材料需先转文本。
- 语言为中文材料+中文成稿（定位与参数名保留原文）。
- 不生成 docx/pdf（产物为可编辑 Markdown）；不引入材料外的事实。

# 产物契约与复现

## 每案例产物（6 个，全部 UTF-8 文本）

| 文件 | 内容 | 可核验性 |
|---|---|---|
| `methods-experiments.md` | 章节草稿：3.1 步骤 / 3.2 实验设置 / 3.3 参数配置 / 3.4 数据集与划分 / 3.5 对照实验 / 3.6 可复现性与限制条件 / 3.7 需人工确认 | 每个取值带 `` `file@line` `` 定位 |
| `params.table.md` | 参数表（markdown 视图），含未采用取值清单 | 与 `.json` 同源渲染 |
| `params.table.json` | 参数表数据：rows（name/short/value/unit/target/source_kind/locator/status）+ needs_confirmation | 每行 locator 可重放 |
| `evidence-map.json` | claims（id/section/text/value/param/locator）+ gaps + conflicts | 逐条可回溯到材料行 |
| `qa-report.json` | 15 项审计逐项结果 + 动作日志 | 每项有 ok/detail |
| `result.json` | case_id、status、output_contract 全部字段、boundaries、uncertainty、changes、outputs（含 sha256） | 契约字段齐全（CONTRACT 检查） |

另有 `SHA256SUMS`（运行时名；随包以 `SHA256SUMS.txt` 后缀提交过资源白名单），
覆盖上述全部产物。

## 参数行的四种状态

| status | 含义 | 是否进正文 |
|---|---|---|
| `sourced` | 唯一来源且定位可重放 | 是（claim 覆盖） |
| `conflict` | 同名参数多来源不同值 | 否；进 3.7 追问 |
| `needs_confirmation` | 来源不明（预留） | 否；进 3.7 |
| （缺失） | 材料没有该要素 | 小节写缺口说明 |

## 审计项（methodaudit，15 项）

```
COVER_SIX                  六类要素全部 written 或缺口已标注
NUMBERS_TRACED             正文独立数字全部被 claim 覆盖（词边界判定）
CLAIM_LOCATORS_RESOLVE     每个 claim 的定位可重放
CLAIMS_QUOTE_MATERIAL      重放行内确实包含 claim 值（双向取证）
NO_BLOCKED_VALUES_IN_PROSE 冲突/未确认值不出现在正文陈述中
STEPS_ORDERED              步骤编号连续且每步有字段
SETUP_SEPARATED            环境与训练/评测条件分开陈述
REPRO_COMPLETE             复现清单六项齐全（缺项需显式标注）
LIMITS_CONCRETE            限制条件逐条引用材料原文（无套话）
BASELINE_VERSIONED         对照陈述逐条带定位引用
GAPS_EXPLICIT              需人工确认块存在且内容非空
PARAM_LOCATORS_RESOLVE     参数表每行定位可重放
DATASET_SPEC               数据集字段（版本/划分/规模）与章节互相印证
OUTPUTS_WRITTEN            声明的产物真实存在且非空
MARKDOWN_SHAPE             小节编号连续、表格列数一致
```

## 复现

```bash
python scripts/run_all.py --input examples/demo-case/input \
    --work .t/w --out examples/demo-case/output --built-at 2026-12-04T00:00:00Z
python src/reproduce.py     # 10/10：预算/UTF-8/语法/两次运行一致/示例一致/selfcheck/基线
```

`--built-at` 固定后两次运行逐字节一致；`src/reproduce.py` 每次重新清点
预算与哈希。期望数字：params 37 sourced / 4 blocked；claims 60；
audit 15 checks, 0 error；selfcheck 17/17；确定性 7 文件相同。

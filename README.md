# paper-methods-experiments-writer

把散落的实验材料（配置、日志、数据集卡片、实验记录、评测协议）写成
可执行、可核验、可复现的「方法与实验」章节。每个数值经参数表回溯到
材料定位；冲突取值不擅自取舍；缺口显式标注交作者确认。

## 目录结构

```
SKILL.md             用途 / 调用方式 / 硬规则 / 异常处理 / 适用边界
scripts/             matlib 共享库 + extract / params / draft / methodaudit /
                     run_all / selfcheck / baseline，纯标准库
src/                 reproduce.py（包级体检）write_trace.py（ARM trace 生成）
references/          workflow.md（流程与设计理由）output-contract.md（产物契约+复现）
environment/         resources.yaml（运行时契约）
examples/demo-case/  input（8 个材料文件）output（7 个产物，由脚本生成并逐字节比对）
```

## 快速开始

```bash
python scripts/run_all.py --input examples/demo-case/input \
    --work .t/w --out examples/demo-case/output --built-at 2026-12-04T00:00:00Z
# params: 37 sourced / 4 blocked | claims: 60 | audit: 15 checks, 0 error
# status: success | 6 outputs

python scripts/selfcheck.py --input examples/demo-case/input   # 17/17
python src/reproduce.py                                        # 10/10
```

## 设计要点

1. **参数表是数值的唯一通道**。正文与表格的每个取值都带 `file@start-end`
   定位；审计做两件事——定位可重放（值确实出现在那几行），正文里的独立
   数字都能被某条 claim 覆盖（`NUMBERS_TRACED`）。标识符内部的数字
   （a6000、cu121）与点分版本号（3.11.9）不算独立数值。
2. **冲突全部显式**。同名参数多来源不同值 → 双方都标 `conflict`，
   正文不采用，进入 3.7 需人工确认并生成追问（学习率 0.0003 vs 0.0001）。
3. **复现清单六项**：代码版本、环境、命令、数据获取、随机种子、重复次数，
   每项带定位；缺项如实标注。
4. **限制条件引用原文**：失败运行、硬件不一致、test 只用一次等逐条引用
   材料原句并带定位，不写"数据有限未来工作"式套话。
5. **确定性**：固定 `--built-at` 后两次运行逐字节一致；trace 由
   `src/write_trace.py` 生成到包外路径（.jsonl 不进静态资源集）。

## 包级体检（src/reproduce.py）

预算（≤50 文件 / ≤500KB 单文件 / ≤2MB 合计）、UTF-8、语法、两次运行一致、
示例一致（SHA256SUMS 以 `.txt` 后缀随包，比对时映射回运行时名）、
selfcheck 17/17、基线对照。当前包 26 个文件，全部为预检白名单内的文本类型
（.md/.json/.py/.yaml/.txt），无符号链接、无二进制依赖。

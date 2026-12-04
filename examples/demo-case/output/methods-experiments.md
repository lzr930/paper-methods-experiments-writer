# 方法与实验

本节由实验材料逐条还原；每个数值可经参数表回溯到来源定位，材料冲突与缺口显式标注。

## 3.1 方法步骤

按实验记录还原的操作序列（每步含输入、操作、输出与判断条件）：

1. 准备环境（`records@4-8`）
   - 输入：`env.txt 中的软件版本`
   - 操作：`安装 torch==2.3.1+cu121 与 torch-geometric==2.5.3`
   - 输出：`可运行环境`
   - 判断：`python -c "import torch" 成功`
2. 下载数据（`records@9-13`）
   - 输入：`dataset.md 的下载条目`
   - 输出：`原始数据目录 data/raw/`
   - 判断：`校验和与数据集卡片一致`
   - 命令：`python scripts/download.py --dataset graphqa-mix --version v1.3`（来源 `records@9-13`）
3. 预处理（`records@14-18`）
   - 输入：`data/raw/`
   - 操作：`按 dataset.md 的预处理条目执行（截断与去重）`
   - 输出：`data/proc/ 与划分索引`
   - 判断：`三个子集比例之和为 1`
4. 训练主模型（`records@19-23`）
   - 输入：`train.yaml 与 data/proc/`
   - 输出：`checkpoints/ 与 run_train.txt`
   - 判断：`early stop 触发或达到 max_epochs 60`
   - 命令：`python train.py --config train.yaml`（来源 `records@19-23`）
5. 测试集评测（`records@24-28`）
   - 输入：`best checkpoint 与 test 划分`
   - 操作：`按 eval.txt 协议评测 em 与 f1`
   - 输出：`test em=0.542 f1=0.726`
   - 判断：`评测只使用一次 test 划分`
6. 消融实验（`records@29-33`）
   - 输入：`主配置与去 heads/layers 的变体`
   - 操作：`每个变体重复 3 次训练，种子 20260214/20260215/20260216`
   - 输出：`消融表（另行报告）`
   - 判断：`变体差异大于种子方差才报告`

## 3.2 实验设置

### 环境与软件版本

- python: 3.11.9（`env@2-2`）
- torch: 2.3.1+cu121（`env@3-3`）
- torch-geometric: 2.5.3（`env@4-4`）
- cuda: 12.1（`env@5-5`）
- gpu: nvidia rtx a6000 (48 gb)（`env@6-6`）
- os: ubuntu 22.04（`env@7-7`）
- commit: 8f4c21e (github.com/lab/graphqa, tag paper-v1)（`env@8-8`）

### 训练与评测条件

- 训练硬件：nvidia rtx a6000 (48 gb)（env.gpu）
- 评测硬件：nvidia rtx a6000 (48 gb)（协议文件，`eval@5-5`）

## 3.3 参数配置

## 参数配置表

| 参数 | 取值 | 单位 | 作用对象 | 来源 | 定位 |
|---|---|---|---|---|---|
| `data.dataset` | graphqa-mix | — | data | config | `train@17-17` |
| `data.max_nodes` | 500 | — | data | config | `train@22-22` |
| `data.test_ratio` | 0.2 | ratio | data | config | `train@21-21` |
| `data.text_encoder` | sentence-bert-base | — | data | config | `train@23-23` |
| `data.train_ratio` | 0.7 | ratio | data | config | `train@19-19` |
| `data.val_ratio` | 0.1 | ratio | data | config | `train@20-20` |
| `data.version` | v1.3 | — | data | config | `train@18-18` |
| `dataset.下载` | python scripts/download.py --dataset graphqa-mix --version v1.3 | — | data | dataset_card | `dataset@8-8` |
| `dataset.划分` | 0.7 / 0.1 / 0.2（train / val / test，按随机种子 20260214 划分） | — | data | dataset_card | `dataset@6-6` |
| `dataset.名称` | graphqa-mix | — | data | dataset_card | `dataset@3-3` |
| `dataset.版本` | v1.3 | — | data | dataset_card | `dataset@4-4` |
| `dataset.版本说明` | v1.2 与 v1.3 的差异为问答模板去重；论文全部结果基于 v1.3 | — | data | dataset_card | `dataset@10-10` |
| `dataset.规模` | 48000 questions / 12000 graphs | — | data | dataset_card | `dataset@5-5` |
| `dataset.许可` | cc-by-4.0 | — | data | dataset_card | `dataset@9-9` |
| `dataset.预处理` | 文本截断 256 tokens；图截断 max_nodes 500；去重后入库 | tokens | data | dataset_card | `dataset@7-7` |
| `env.commit` | 8f4c21e (github.com/lab/graphqa, tag paper-v1) | — | environment | environment | `env@8-8` |
| `env.cuda` | 12.1 | — | environment | environment | `env@5-5` |
| `env.gpu` | nvidia rtx a6000 (48 gb) | GB | environment | environment | `env@6-6` |
| `env.os` | ubuntu 22.04 | — | environment | environment | `env@7-7` |
| `env.python` | 3.11.9 | — | environment | environment | `env@2-2` |
| `env.torch` | 2.3.1+cu121 | — | environment | environment | `env@3-3` |
| `env.torch-geometric` | 2.5.3 | — | environment | environment | `env@4-4` |
| `eval.baseline` | gat-full-v2.1 | — | eval | config | `train@26-26` |
| `eval.eval_gpu` | nvidia rtx a6000 (48 gb) | GB | eval | record | `eval@5-5` |
| `eval.reporting` | 点估计，不报置信区间（单次运行） | — | eval | record | `eval@6-6` |
| `eval.test_protocol` | test 划分只评测一次；best checkpoint 按 val_f1 选择 | — | eval | record | `eval@4-4` |
| `model.dropout` | 0.1 | — | model | config | `train@7-7` |
| `model.heads` | 4 | — | model | config | `train@6-6` |
| `model.hidden_dim` | 128 | — | model | config | `train@4-4` |
| `model.layers` | 3 | — | model | config | `train@5-5` |
| `model.name` | gat-compact | — | model | config | `train@3-3` |
| `train.batch_size` | 32 | — | train | config | `train@12-12` |
| `train.early_stop_patience` | 8 | — | train | config | `train@14-14` |
| `train.max_epochs` | 60 | epoch | train | config | `train@13-13` |
| `train.optimizer` | adamw | — | train | config | `train@9-9` |
| `train.seed` | 20260214 | — | train | config | `train@15-15` |
| `train.weight_decay` | 0.01 | — | train | config | `train@11-11` |

未采用的取值（冲突或无来源，需作者确认，见「需人工确认」节）：
- `eval.metrics` = `em, f1（exact match 与 token-level F1）`（conflict，`eval@3-3`）
- `eval.metrics` = `["em", "f1"]`（conflict，`train@1-1`）
- `log.lr` = `0.0001`（conflict，`run_train@2-2`）
- `train.lr` = `0.0003`（conflict，`train@10-10`）

规则：正文只允许出现本表 `sourced` 行的取值；表外数值视为编造，由 `methodaudit` 的 NUMBERS_TRACED 检查兜底。

## 3.4 数据集与划分

### graphqa-mix 数据集卡片

- 名称：graphqa-mix（`dataset@3-3`）
- 版本：v1.3（`dataset@4-4`）
- 规模：48000 questions / 12000 graphs（`dataset@5-5`）
- 划分：0.7 / 0.1 / 0.2（train / val / test，按随机种子 20260214 划分）（`dataset@6-6`）
- 预处理：文本截断 256 tokens；图截断 max_nodes 500；去重后入库（`dataset@7-7`）
- 下载：python scripts/download.py --dataset graphqa-mix --version v1.3（`dataset@8-8`）
- 许可：cc-by-4.0（`dataset@9-9`）

## 3.5 对照实验

材料中与基线/对照相关的原始陈述（逐条带定位，比较条件不并句）：

- `- 基线为 gat-full-v2.1（同数据、同划分、同评测协议）；训练预算（轮数上限与早停耐心）一致`（records，`records@36-36`）
- `- 基线数字取自实验室早期报告，其硬件为 v100；与本报告的 rtx a6000 不一致，待确认`（records，`records@37-37`）
- `- 与基线比较使用相同评价指标（em、f1），统计方式为单次运行点估计`（records，`records@38-38`）

本方法对照的基线为 gat-full-v2.1；比较条件以材料原句为准，凡条件缺失处在「需人工确认」节列出，不补写。

## 3.6 可复现性与限制条件

### 复现清单

1. **代码版本**：`commit: 8f4c21e (github.com/lab/graphqa, tag paper-v1)`（`env@8-8`）
2. **环境**：`软件与硬件清单见 env（共 9 行环境记录）`（`env@8-8`）
3. **命令**：`python scripts/download.py --dataset graphqa-mix --version v1.3`（`records@11-11`）
4. **命令**：`python train.py --config train.yaml`（`records@21-21`）
5. **随机种子**：`20260214`（`run_train@1-1, train@15-15`）
6. **数据获取**：`python scripts/download.py --dataset graphqa-mix --version v1.3`（`dataset@8-8`）
7. **重复次数**：`划分: 0.7 / 0.1 / 0.2（train / val / test，按随机种子 20260214 划分）`（`dataset@6-6`）
8. **重复次数**：`- 操作：每个变体重复 3 次训练，种子 20260214/20260215/20260216`（`records@31-31`）
9. **重复次数**：`## 重复与种子`（`records@40-40`）
10. **重复次数**：`- 主结果为单次运行（种子 20260214），未做重复；消融变体重复 3 次`（`records@41-41`）
11. **重复次数**：`- 重复次数：主表每格 1 次运行，消融 3 次`（`records@42-42`）
12. **重复次数**：`[2026-03-02 09:14:02] run start run_id=20260302-a seed=20260214`（`run_train@1-1`）
13. **重复次数**：`seed: 20260214`（`train@15-15`）

### 限制条件

- 材料 `records` 记录：`- 基线数字取自实验室早期报告，其硬件为 v100；与本报告的 rtx a6000 不一致，待确认`（`records@37-37`）
- 材料 `records` 记录：`## 注意事项`（`records@44-44`）
- 材料 `records` 记录：`- run 20260301-b 以 lr=0.001 训练发散，已排除，不进入任何表格`（`records@45-45`）
- 材料 `records` 记录：`- 日志中的 override lr: 0.0001 与 train.yaml 的 0.0003 冲突，正文取值待确认`（`records@46-46`）

## 3.7 需人工确认

- **[conflict]** `lr`：`材料给出多个取值：0.0001 (run_train@2-2), 0.0003 (train@10-10)` 追问：lr 应以哪个来源为准？请作者确认后替换正文。（`run_train@2-2`, `train@10-10`）
- **[conflict]** `metrics`：`材料给出多个取值：em", "f1 (eval@3-3), em, f1 (train@1-1)` 追问：metrics 应以哪个来源为准？请作者确认后替换正文。（`eval@3-3`, `train@1-1`）

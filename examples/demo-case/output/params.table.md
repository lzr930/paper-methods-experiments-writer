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
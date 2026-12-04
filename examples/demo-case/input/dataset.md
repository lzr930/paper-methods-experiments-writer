# graphqa-mix 数据集卡片

名称: graphqa-mix
版本: v1.3
规模: 48000 questions / 12000 graphs
划分: 0.7 / 0.1 / 0.2（train / val / test，按随机种子 20260214 划分）
预处理: 文本截断 256 tokens；图截断 max_nodes 500；去重后入库
下载: python scripts/download.py --dataset graphqa-mix --version v1.3
许可: cc-by-4.0
版本说明: v1.2 与 v1.3 的差异为问答模板去重；论文全部结果基于 v1.3

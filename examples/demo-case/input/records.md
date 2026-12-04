# 实验记录（graphqa 紧凑模型）

## 操作步骤
1. 准备环境
  - 输入：env.txt 中的软件版本
  - 操作：安装 torch==2.3.1+cu121 与 torch-geometric==2.5.3
  - 输出：可运行环境
  - 判断：python -c "import torch" 成功
2. 下载数据
  - 输入：dataset.md 的下载条目
  - 命令：python scripts/download.py --dataset graphqa-mix --version v1.3
  - 输出：原始数据目录 data/raw/
  - 判断：校验和与数据集卡片一致
3. 预处理
  - 输入：data/raw/
  - 操作：按 dataset.md 的预处理条目执行（截断与去重）
  - 输出：data/proc/ 与划分索引
  - 判断：三个子集比例之和为 1
4. 训练主模型
  - 输入：train.yaml 与 data/proc/
  - 命令：python train.py --config train.yaml
  - 输出：checkpoints/ 与 run_train.txt
  - 判断：early stop 触发或达到 max_epochs 60
5. 测试集评测
  - 输入：best checkpoint 与 test 划分
  - 操作：按 eval.txt 协议评测 em 与 f1
  - 输出：test em=0.542 f1=0.726
  - 判断：评测只使用一次 test 划分
6. 消融实验
  - 输入：主配置与去 heads/layers 的变体
  - 操作：每个变体重复 3 次训练，种子 20260214/20260215/20260216
  - 输出：消融表（另行报告）
  - 判断：变体差异大于种子方差才报告

## 基线与对照
- 基线为 gat-full-v2.1（同数据、同划分、同评测协议）；训练预算（轮数上限与早停耐心）一致
- 基线数字取自实验室早期报告，其硬件为 v100；与本报告的 rtx a6000 不一致，待确认
- 与基线比较使用相同评价指标（em、f1），统计方式为单次运行点估计

## 重复与种子
- 主结果为单次运行（种子 20260214），未做重复；消融变体重复 3 次
- 重复次数：主表每格 1 次运行，消融 3 次

## 注意事项
- run 20260301-b 以 lr=0.001 训练发散，已排除，不进入任何表格
- 日志中的 override lr: 0.0001 与 train.yaml 的 0.0003 冲突，正文取值待确认
- test 划分仅使用一次，未用于调参
- 数据集卡片版本说明与 train.yaml 的 version: v1.3 一致

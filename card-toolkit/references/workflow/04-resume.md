# 断点续接 v4.2

进度以产物和当前证据为准，不以对话摘要或模型记忆为准。M1续接不重复逐闸确认；用户明确暂停后只在用户要求继续时恢复实际创作。

## 有生产计划时

```bash
python3 -B scripts/plan_card.py reconcile --root <工程目录>
python3 -B scripts/plan_card.py status --root <工程目录>
python3 -B scripts/plan_card.py next --root <工程目录> --limit 2
```

reconcile检查通过稿的正文/键/字段、源快照及审稿证据。失效稿与依赖下游标repair，不保留假绿。writing任务不会自动重派；先读已有稿，再显式继续或转repair，避免并发重复覆盖。

任务状态pending→writing→review→passed；返修为repair。通过必须审稿JSON、三句实际正文、逐条门禁和当前审批指纹齐全。approved_entries只是机器通过指纹，不代替审稿或任务计划。

## 旧项目没有计划时

1. 读交付最新成卡、原规划和相关原文，列已有条目与待写范围。
2. 按[项目规划](../../WORKFLOW.md)重建投料计划，保留基线和原文来源，标“旧项目恢复”。
3. 已有稿先逐条核对、审稿和登记，不凭旧勾选直接设置passed。计划外条目明确决定保留/迁移，不盲扫目录合并。
4. 定位首个就绪未通过任务继续。需求改变按[修订纪律](../../WORKFLOW.md)处理。

在已知范围内恢复，不对原卡未知年代、事实或用户决定自作推断。

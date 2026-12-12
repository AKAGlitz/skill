# 历史工程工具边界 v4.2

本目录源自外部rp-card-pipeline，工程配置是card.config.cjs＋data/expand/patch/keys。新版统一生产采用card_standard.json＋src/entries＋production_plan.json，两者不是同一工程格式。

本流程保留独立`card_audit.cjs`成品审计（v4.2已修包裹正则逗号冲突）。其余builder、verify、content_report、key_audit等只用于显式选定的旧工程或迁移，不加入新工作流默认必跑链。旧角色2600/1700、时锚正则限定、源码绝对路径和截图默认环境不覆盖新标准。

新生产使用上级plan_card.py、validate_wangchuan_entry.py、content_metrics.py与verify_effective_content.py，位置及触发按目标宿主确认。历史工具未在本次逐个迁移或运行，不说全套跨平台已验证。不会删除原文件以丢失来源，也不会暗改用户旧工程。

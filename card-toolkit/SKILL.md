---
name: card-toolkit
description: >-
  RP-Hub 制卡工具箱 v4.2：统一素材取材、分层世界书与人物内容模板、目标字数分配、小批任务包和断点续接，附逐条门禁、源码证据、正则/UI/PNG工具及23个专项资料库。
  用户投资料并指定模板/世界书总字数时，由助手先读素材建计划，代表稿校准后按依赖分批写作和审稿；程序不自动语义提取或无人值守生成正文。新建卡、修世界书、正统面具人设、关键词、正则UI、生图和JSON/PNG工程使用。先读WORKFLOW.md，内容模板按INDEX.md路由。
---

# 制卡工具箱 v4.2

当前版本：2026-11-26。唯一生产流程：[WORKFLOW.md](WORKFLOW.md)。变更见[CHANGELOG_v4.2.md](CHANGELOG_v4.2.md)。

## 用户只需给什么

资料位置、采用模板、世界书目标总字数；题材/版本/玩家身份和允许补写范围按当前指令确定。未指定部分从资料推断，真正阻塞再问，不默认塞进无关玩法、变量或生图。用户交出取舍时由助手规划，不让用户自己填写几十个任务。

**一键是用户少操心，不是模型一次吐整本。** 先取材和覆盖表，再分层/内容模板与字数计划，再代表稿、小批写作、逐条审稿、装配和回放。

## 核心命令

从工具箱根目录运行，项目路径显式指定。推荐不建示例条目，防止模板槽位混进成品。

```bash
python3 -B scripts/init_layered_card.py <工程目录> <卡名> --preset compact --strict-facts --no-sample-entries
python3 -B scripts/plan_card.py prepare --root <工程目录> --intake <投料计划.json>
python3 -B scripts/plan_card.py next --root <工程目录> --limit 2
python3 -B scripts/plan_card.py status --root <工程目录>
python3 -B scripts/validate_wangchuan_entry.py --root <工程目录> src/entries/<ID>.json
python3 -B scripts/plan_card.py update --root <工程目录> --task <ID> --state passed --review <审稿结果.json>
python3 -B scripts/plan_card.py reconcile --root <工程目录>
python3 -B scripts/validate_wangchuan_entry.py --root <工程目录> --build --out <工程目录>/outputs/<卡名>_v1.0.json
python3 -B scripts/verify_effective_content.py <工程目录>/outputs/<卡名>_v1.0.json --standard <工程目录>/card_standard.json
node scripts/pipeline/card_audit.cjs <工程目录>/outputs/<卡名>_v1.0.json
node scripts/flow/regex-doctor.mjs <工程目录>/outputs/<卡名>_v1.0.json
```

构建通过不等于模型/宿主/站点上传全部通过；各验证面分别留证。PNG原生块必须原始ASCII JSON，`chara`是base64 UTF-8 JSON。封包工具及目标格式见[封包参考](references/03-卡JSON与PNG互转.md)。

## 路由

| 任务 | 读取 |
|---|---|
| 完整生产、返修、模式 | [统一流程](WORKFLOW.md) |
| 资料＋总字数＋分批任务 | [取材拆单](references/workflow/09-materials-and-batches.md)、[投料样例](templates/production_intake.example.json) |
| 所有内容模板的统一入口 | [模板路由](references/workflow/08-template-routing.md)、[内容注册表](templates/entry_recipes.json) |
| 世界书结构示例：分层交错导引结构/树状世界书分支体系 | [独立思维框架](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)：上层基础认知、当前分支展开、未展开分支保留基础信息；不依赖玩家提问，不拆碎基础人设。地点keys方向不对称：父级可选包含子级key联动背景，子级不得包含父级key |
| 分层、插入、关键词、召回 | 先按[结构示例](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)设计信息分配，再读[世界书](bundle/rp-worldbook/SKILL.md)、[位置](bundle/rp-worldbook-position/SKILL.md)、[关键词审查](bundle/rph-keyword-review/SKILL.md) |
| 某一层具体装什么、风物民俗事件写哪 | [条目颗粒度与内容归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md)：特色/风物/民俗/事件长在地点条目自己身上按颗粒度分层，不另开总览条目；事件默认并入 L4「日常与事件」一节 |
| 群像人物、剧情、场景 | [正统面具](bundle/char-mask/SKILL.md)、[剧情](bundle/char-narrative-arc/SKILL.md)、[场景](bundle/char-scene/SKILL.md) |
| 实卡母样取舍 | [女仆母样说明](references/workflow/10-maid-mother-sample.md) |
| 其他专项与完整脚本 | [INDEX.md](INDEX.md) |

## 核心纪律

1. 外部和原始卡只读；制作、归档、交付职责分开，版本递增。不把中间脚本和机器报告堆进交付。
2. 字数统计统一：目标总字数指启用世界书content汉字，另列有效正文/常驻/触发量；人物不分主配有效汉字≥3000，不为预算削薄正文。
3. 派单四件套：相关原句出处、具体场景、必须成立事实、三句能演的交付自证。程序仅验引用链，审稿还要判断因果、口吻和事实支持。
4. 每次最多1~2条任务；长条在同一任务分段写，合成完整档案。通过需审稿与当前门禁指纹，源/正文/键变更重新核对依赖。
5. 工程检查与RP运行时分开：规划便条只提示下一步，不把检查循环或私有推理塞进角色输出。
6. 旧bundle有历史案例而非全为现行标准。既往样本数字、环境路径和工具局限不能覆盖当前用户需求；不把女仆卡特定数量、硬编码角色、内嵌图和未验接口推广为通用模板。

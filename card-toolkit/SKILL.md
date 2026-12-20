---
name: card-toolkit
description: >-
  RP-Hub 制卡工具箱 v5.2：融合主题驱动与系统观（机制图谱 + 变量三层八类/四问 + 机制四问 + 系统对齐表 + 六层自检），
  采用 6 卷平铺知识库（docs/）+ 统一脚本链 + 五项终审硬门禁（gate_all.py），内置泛用开场白/UI/正则底座、动态世界书现抄组件、双版通用文风与大世界范式。
  新建卡、修世界书、群像/单人设、关键词可达性审核、正则UI、生图和 JSON/PNG 工程使用。先读 WORKFLOW.md，按阶段查 INDEX.md。
---

# 制卡工具箱 v5.2

唯一主流程：[WORKFLOW.md](WORKFLOW.md) · 六卷总索引：[INDEX.md](INDEX.md)

## 用户只需给什么

素材路径（或题材设定）、卡型/文风偏好、目标总字数；其余由助手拆书规划，真正阻塞才提问。
**一键出卡是让用户少操心，不是跳过拆书或一口气吐完。**

## 核心命令（全链已耦合，从工具箱根目录执行）

```bash
# 1. 建工程（自带 card_standard / facts_ledger / card_meta / ui_config.json / 机制图谱.md / 系统对齐表.md）
python3 -B scripts/init_layered_card.py <工程> <卡名> --preset standard --strict-facts --no-sample-entries

# 2. 拆书后准备任务账本 & 小批写作（每次最多 1~2 条）
python3 -B scripts/plan_card.py prepare --root <工程> --intake <投料计划.json>
python3 -B scripts/plan_card.py next --root <工程> --limit 2
python3 -B scripts/validate_wangchuan_entry.py --root <工程> src/entries/<ID>.json
python3 -B scripts/plan_card.py update --root <工程> --task <ID> --state passed --review <审稿结果.json>

# 3. 编译泛用开场白 + 轻终端 + 8 条标准正则（写入 card_meta.json）
python3 -B scripts/build_ui_kit.py --config <工程>/ui_config.json --out-dir <工程>/preview/ui --apply-meta <工程>/card_meta.json

# 4. 装配整卡 JSON（自动同步四路 UI 与双字段正则）
python3 -B scripts/validate_wangchuan_entry.py --root <工程> --build --out <工程>/outputs/<卡名>_v1.0.json

# 5. 一键硬门禁总检 + 生成可达性账本 + 可选封包双块 PNG（任一硬项红灯直接拒绝出包）
python3 -B scripts/gate_all.py <工程>/outputs/<卡名>_v1.0.json --standard <工程>/card_standard.json --require-ui [--pack <封面.png>]
```

## 六卷直达（浅层平铺，干哪活读哪卷）

| 阶段 / 任务 | 直接翻哪份完整卷 |
|---|---|
| 主流程与四段过闸标准 | [WORKFLOW.md](WORKFLOW.md) |
| 主题驱动、机制图谱、变量/机制四问、系统对齐表 | [卷 1-6 主题驱动与系统观](docs/01-世界书与大世界/06-主题驱动与系统观.md) · [机制图谱模板](templates/mechanism_map.example.md) · [系统对齐表模板](templates/alignment_table.example.md) |
| 世界书分层、颗粒度、大世界范式、卡型与动线 | [卷 1-1 分层与颗粒度](docs/01-世界书与大世界/01-分层导引与条目颗粒度.md) · [卷 1-2 夜歌/网状/动态世界书](docs/01-世界书与大世界/02-大世界范式_夜歌_网状_动态世界书.md) · [卷 1-5 卡型与拆单](docs/01-世界书与大世界/05-卡型配方与小说取材拆单.md) |
| 群像面具、人设三层、防扩写翻车、剧情场景 | [卷 2-1 正统面具与长线人设](docs/02-人设剧情与场景/01-正统面具与长线人设.md) · [卷 2-2 防漂移与约束密度](docs/02-人设剧情与场景/02-防漂移与扩写约束密度.md) · [卷 2-3 剧情与场景](docs/02-人设剧情与场景/03-剧情弧与地理场景.md) |
| 关键词三通路、可达性深度审核与防误判 | [卷 3-1 关键词三通路与可达性](docs/03-关键词与审核/01-关键词三通路与可达性审查.md) · [卷 3-2 错题与审查方法](docs/03-关键词与审核/02-关键词错题集与审查方法论.md) |
| 开场白/UI/正则、15 条玩法做法、架构与契约 | [卷 4-2 UI与开场白](docs/04-UI正则与架构/02-UI工程与开场白改造.md) · [卷 4-3 风格与骨架去重](docs/04-UI正则与架构/03-UI风格与界面骨架去重.md) · [卷 4-5 15条玩法做法合卷](docs/04-UI正则与架构/05-玩法做法速查手册_15条合卷.md) |
| AI 四角色验收、四项终审、联动自查与错题集 | [卷 5-1 AI验收门径与联动自查](docs/05-验收与排障/01-AI验收门径与联动自查.md) · [卷 5-3 五类实卡错题集](docs/05-验收与排障/03-五类实卡错题集.md) |
| 现抄组件与双版通用文风 | [动态世界书组件](components/dynamic_worldbook/README.md) · [动作镜头与低频心声 v4.0](templates/通用文风世界书_动作镜头与低频心声_v4.0.json) · [镜头与心声 v1.3](templates/通用文风世界书_镜头与心声_v1.3.json) |
| 全部 22 份合卷与脚本字典 | [INDEX.md](INDEX.md) |

## 六条不可绕过的硬纪律

0. **先成系统再填零件**：S1 必交 `机制图谱.md` 与 `系统对齐表.md`（2–4 个过四问核心变量 + 写/读/显全对齐）；先看整体缺不缺格（扩展），再看局部有没有肉（深化），字数自下而上由知识量加总。
1. **账本归账本，正文归正文**：`原文没有 / 原著未明 / 待核 / 这里不编 / 出自第XX章 / 据楼 / 本条目负责` 只准记在账本与验收报告里，**世界书正文出现即红灯拦截**。
2. **先拆全书再立项，禁多实体硬合并**：长篇小说必须先跑全书实体普查再排条目；一城一条、一人一条、一机制一条，禁把多实体揉成 `A·B·C` 或 `XX总览`。
3. **反注水双线 + 人物底线**：整卡有效干货 ≥80% 且**单条有效占比 ≥70%**（硬拦）；人物有效汉字 ≥3,000（不分主配）；单轮硬拒绝线 110,000 汉字。
4. **关键词看场景可达性，不搞机械一刀切**：`gate_all.py` 输出逐条可达性账本，必须按「UI / 玩家 / AI」三通路人工终审；未达≠死键，可达≠会被用。
5. **整卡默认自带三件套**：`<html lang="zh-CN">` 表单开场白 + UI 终端（四路同步、无孤儿变量）+ 标准正则（`replacement == replaceString`、零内联事件）；真机/流式未跑直写「未执行」。

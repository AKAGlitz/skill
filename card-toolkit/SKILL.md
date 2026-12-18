---
name: card-toolkit
description: >-
  RP-Hub 制卡工具箱 v5.0：统一素材普查、分层世界书与正统面具、泛用开场白/UI/正则编译底座、
  小批任务账本、正文元词零容忍与一键硬门禁（gate_all.py），附可读性/三通路可达性审查与23个专项指南。
  新建卡、修世界书、群像/单人设、状态栏双层分流（夜歌范式）、网状叙事、动态世界书（危机合约范式）、
  关键词审查、正则UI、生图和 JSON/PNG 工程使用。先读 WORKFLOW.md，专项查 INDEX.md。
---

# 制卡工具箱 v5.0

唯一主流程：[WORKFLOW.md](WORKFLOW.md) · 专项总索引：[INDEX.md](INDEX.md)

## 用户只需给什么

素材路径（或题材设定）、卡型/文风偏好、目标总字数；其余由助手拆书规划，真正阻塞才提问。
**一键出卡是让用户少操心，不是跳过拆书或一口气吐完。**

## 核心命令（全链已耦合，从工具箱根目录执行）

```bash
# 1. 建工程（自带 card_standard / facts_ledger / card_meta / 泛用 ui_config.json）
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

## 快速路由

| 要干什么 | 直接看 |
|---|---|
| 四步硬卡点生产主流程 | [WORKFLOW.md](WORKFLOW.md) |
| 分层世界书 / 条目颗粒度 | [28-分层导引](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)、[29-颗粒度归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md) |
| 大世界双层分流 / 网状叙事 / 动态世界书 | [30-夜歌范式](bundle/rp-worldbook/references/30-双层分流与状态栏驱动_夜歌范式.md)、[31-网状叙事](bundle/rp-worldbook/references/31-网状叙事_时空双轴交叉触发.md)、[10-危机合约动态世界书](bundle/rph-advanced-design/references/10-动态世界书与DLC数据包_危机合约范式.md) |
| 关键词可读性与三通路可达性审查 | [rph-keyword-review](bundle/rph-keyword-review/GUIDE.md)、[09-可达性深度审核](bundle/rph-keyword-review/references/09-可达性深度审核.md)、[10-导引真伪与人物拆分](bundle/rph-keyword-review/references/10-导引真伪与人物拆分.md) |
| 群像人设 / 单人设 / 剧情 / 玩法 15 招 | [正统面具](bundle/char-mask/GUIDE.md)、[单人核心](bundle/char-core/GUIDE.md)、[剧情弧](bundle/char-narrative-arc/GUIDE.md)、[15条做法卡](bundle/rph-advanced-design/references/11-玩法做法速查卡_15条.md) |
| 通用文风模板（两版并存） | [动作镜头与低频心声 v4.0](templates/通用文风世界书_动作镜头与低频心声_v4.0.json)（正剧通用）、[镜头与心声 v1.3](templates/通用文风世界书_镜头与心声_v1.3.json)（留存实验对照） |
| 全部 23 专项与脚本目录 | [INDEX.md](INDEX.md) |

## 五条不可绕过的硬纪律

1. **账本归账本，正文归正文**：`原文没有 / 原著未明 / 待核 / 第XX章 / 据楼` 只准记在 `facts_ledger.json` 与验收报告里，**绝不写进世界书正文**（脚本硬拦截）。
2. **先拆全书再立项，禁多实体硬合并**：长篇小说必须先跑全书实体普查再排条目；一座城/一个人/一个核心机制各成一条，严禁把多城或多系统揉成 `A·B·C` 或 `XX总览` 凑字数。
3. **人物有效汉字 ≥3,000（不分主配），单轮触发 110,000 硬拒绝线，有效内容 ≥80%**。
4. **关键词看场景可达性，不搞机械一刀切**：`gate_all.py` 输出逐条可达性账本，必须按「UI 触发 / 人触发 / AI 触发」三通路人工判读；未达≠死键，可达≠会被用。
5. **整卡默认自带三件套**：表单式 `<html lang="zh-CN">` 开场白 + UI 终端（四路同步）+ 标准正则（`replacement == replaceString`）；未跑真机/流式时如实标注「未执行」。

# CHANGELOG v4.0（2026-11-22 全面清理与架构重构）

> 重构前完整快照已归档至：`${WORKSPACE}/归档文件夹/card-toolkit_v3.2_重构前快照_20261122/`

## 一、物理瘦身与去重（36+2 → 23 个精锐专项）

1. **直接删除**：
   - `bundle/rph-fanworld-theme/`（二游/同人大世界卡异质内容）及其全库死链；
   - `bundle/guofeng-director/`（已被 `nai5-prompt-expert` 取代）；
   - `bundle/character-creation/`（空壳路由，收口至 `INDEX.md`）；
   - 全部 5 个 `.bak-*` 残留历史备份文件；
   - 顶层重复目录 `${DSH_HOME}/skills/char-narrative-arc/` 与 `${DSH_HOME}/skills/nai5-prompt-expert/`（仅保留 `card-toolkit/bundle/` 唯一事实源）。
2. **归档外移**：
   - 5 个英文通用写小说技能（`writing-principles`、`creative-writing-craft`、`story-review`、`reader-sim`、`character-sim`）完整移存至 `${WORKSPACE}/外部文件夹/小说写作工具/英文小说写作Skills/`。
3. **合并收口**：
   - **流程四合一**：`WORKFLOW.md` + `rp-card-flow` + `card-workflow` + `rphub-card-flow` → 唯一 `WORKFLOW.md` v4.0，保留的参考与脚本分别归口 `references/workflow/` 与 `scripts/flow/`；
   - **人设二合一**：`char-multi` + `char-mask-state` → `bundle/char-mask/`；
   - **视觉锚点收口**：`bundle/frontend-design/` 移入 `bundle/rph-ui-style/references/frontend-design/`；
   - **错题归位**：`char-narrative-arc` 文末「批量编辑沙箱 HTML 防丢块纪律」移入 `bundle/rp-pitfalls/`；`rph-advanced-design` 删除重复「角色光谱整合」段。

## 二、核心理念与硬标准全面校准

1. **人设与面具规范（`char-mask` / `char-narrative-arc` / `char-anti-drift` / `char-scene` / `char-core`）**：
   - 保留**核心三要素（欲望｜厌恶/恐惧｜演法红线）**，不泛化《魔裁》世界观专有词「原罪」；
   - 取消面具下「半生境/背景来路」，删除「3×2 矩阵」与「攻击性不减反增」教条；
   - 精准化回忆规则：不写完全禁止回忆，明确**不要求 AI 在对话中自然提起过往**，仅恋旧型角色显式加「爱回忆」特质；
   - 确立结局态客观门槛「认清自己」与因人而异分岔（接纳合一 / 羞怯退缩 / 明知硬撑），结局态同样写新面具；
   - 清理好感度与换皮数值刻度，统一改可观察事实推进。
2. **世界书预算与关键词校准（`rp-worldbook` / `rph-release-gate`）**：
   - **单轮触发硬拒绝线 = 110,000 汉字**（30,000 仅提示）；常驻不死卡，按卡片需求在 `card_standard.json` 弹性设定；
   - 非专名普通词 2 字为主（≥3 字给触发率提醒）；专名通过 L1 导引或上级条目喂词闭环；
   - 轻量特化条目（如 NSFW/动作特化）白名单放行直观单字动作键（`吻`、`亲` 等）；含逗号正则强制 `/…/` 包裹。

## 三、新增「预设分层交错模板 + 可配置逐条门禁打包引擎」

- `templates/layered_interleaved_preset.json`：`standard`（L0–L4+L999）与 `compact`（L0+L1+单级地点+L999）预设骨架；
- `templates/card_standard.example.json`：按卡自定义字数门槛、预算、单字动作键白名单与防OOC规则；
- `scripts/init_layered_card.py`：一键初始化工程目录与预设槽位；
- `scripts/validate_wangchuan_entry.py`：吸收外部 strict 引擎（去水分纯汉字计数 / 占位拦截 / RP Hub 扫描器正反例 / `facts_ledger.json` 原文行号校验 / SHA256 指纹锁死），叠加忘川专属的分层交错防自触发、关系防人名扇出、专名喂词检查、80% 有效内容与一键备份构建。
- 同步最新外部审计脚本至 `scripts/pipeline/`。

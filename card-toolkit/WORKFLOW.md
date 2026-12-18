# 制卡统一工作流 v5.0（四段硬卡点）

> 本文件是唯一生产流程。所有红线均由 `init_layered_card.py`、`plan_card.py`、`build_ui_kit.py`、`validate_wangchuan_entry.py` 与 `gate_all.py` 强制耦合执行；**任何硬门禁红灯禁止宣称「已交付」**。

## 协作模式

- **M1 持续制作（默认）**：方向已明确时自动走完 4 阶段，每完成一步简短报进度；只问真正阻塞的缺项。
- **M2 阶段协作**：用户要求先看方案或样条时，在阶段 1 或阶段 2 停下确认。
- **M3 局部返修**：只动用户指定模块；只改 UI/正则/开场白时只动 `card_meta.json`，绝不污染已通过的世界书条目。

---

## 阶段 1 · 拆书普查与立项定盘子

**硬前提：禁止只读前几十章就拍脑袋定条目表！**

1. **全量素材普查**（改编长篇小说/多资料项目必做）：
   - 外部资料只读；按章节/卷幕先统计全书出场频次 Top 人物、全部主要地点、独立势力、核心机制/道具与卷幕时间线，产出《素材覆盖表》与事实账本 `src/facts_ledger.json`。
   - 原著事实、卡内原创、待核留白**在账本里分开登记**；正文一律写成戏内自然表述，**绝不把「原文没有/待核/第XX章」抄进世界书正文**。
2. **选架构与信息域**：
   - 先按卡型选配方（[15-卡型配方](references/workflow/15-card-type-recipes.md)）：单人/箱庭、大世界·角色中心、大世界·群像百科；
   - 按需套用高级范式：[28-分层导引](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)、[30-夜歌双层分流与状态行](bundle/rp-worldbook/references/30-双层分流与状态栏驱动_夜歌范式.md)、[31-网状叙事时空交叉](bundle/rp-worldbook/references/31-网状叙事_时空双轴交叉触发.md)、[10-危机合约动态世界书](bundle/rph-advanced-design/references/10-动态世界书与DLC数据包_危机合约范式.md)、[11-15条玩法做法卡](bundle/rph-advanced-design/references/11-玩法做法速查卡_15条.md)。
   - **单一实体铁律**：一个地点一条、一个人物一条、一个独立机制/组织一条。严禁为了凑字数把多个城/系统硬合并成 `玉城·涡城·桃源` 或 `XX总览`。
   - 中大型改编/大世界整卡应完整覆盖「L0协议 / L1导引 / 地点 / 人物 / 势力与机制 / 剧情 / 关系」全信息域，避免只拆二三十人凑总字数导致信息域过窄。
3. **建工程与锁定字数预算**：
   ```bash
   python3 -B scripts/init_layered_card.py <工程> <卡名> --preset standard --strict-facts --no-sample-entries
   python3 -B scripts/plan_card.py prepare --root <工程> --intake <投料计划.json>
   python3 -B scripts/plan_card.py status --root <工程>
   ```
   - `target_total_chars` 为启用世界书 `content` 原始汉字总目标（默认容差 ±5%）；**人物有效纯汉字 ≥3,000（不分主配）**，不为压预算削薄人物或把剧情写成摘要。

---

## 阶段 2 · 样条校准（过了才许批量铺）

先写 **1 条代表人物 + 1 条代表地点 + 1 条代表剧情**（以及编译出 1 版开场白界面预览）：
- 人物：群像/多人卡一律走 [正统面具](bundle/char-mask/GUIDE.md)（欲望｜厌恶｜红线 + 三副基础面具 + 双层渗透 + 结局态，禁面具名/意象外泄，去好感数值）；纯单人深挖可走 [char-core](bundle/char-core/GUIDE.md)。
- 地点：特色、风物、民俗、四档事件直接长在地点条目自己身上（[29-条目颗粒度与内容归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md)），不另开风物/民俗总览。
- 样条过逐条门禁与人工语感核验后，才放开后续批次。

---

## 阶段 3 · 小批写作与逐条过闸

1. **派单四件套（缺一件不派）**：① 原文逐句出处行段 ② 本条要解决的具体场景 ③ 必须成立的事实清单 ④ 写手交付自证（三句可直接演的正文句）。
2. **每批最多 1~2 条**，长条在同一任务分段写后合成完整档案，绝不把一个人拆成「外貌/语言/性格」碎条（[10-导引真伪与人物拆分](bundle/rph-keyword-review/references/10-导引真伪与人物拆分.md)）。
3. **逐条校验与审稿**：
   ```bash
   python3 -B scripts/plan_card.py next --root <工程> --limit 2
   python3 -B scripts/validate_wangchuan_entry.py --root <工程> src/entries/<ID>.json
   python3 -B scripts/plan_card.py update --root <工程> --task <ID> --state passed --review <审稿结果.json>
   ```
   - 写手自报不算通过；审稿须按 [16-AI出卡验收门径](references/workflow/16-acceptance-gates.md) 查因果、口吻、原著依据、是否混入元词与可演性。
   - 中断续接先跑 `plan_card.py reconcile` 再 `status`（[04-resume](references/workflow/04-resume.md)）。

---

## 阶段 4 · 三件套编译、一键硬门禁与交付

### 4.1 开场白 + UI 终端 + 正则（整卡必配，纯世界书委托除外）

直接从工程里的 `ui_config.json` 定制题材选项与视觉令牌（或按 [17-开场白与UI改造](references/workflow/17-opening-and-ui-conversion.md) 改造实卡模板），一键编译并写入 `card_meta.json`：

```bash
python3 -B scripts/build_ui_kit.py --config <工程>/ui_config.json --out-dir <工程>/preview/ui --apply-meta <工程>/card_meta.json
```

强制基线：
- **开场白**：`first_mes` 只放 ASCII 占位符；显示正则载荷必须以 `<html lang="zh-CN">` 开头（走 RP-Hub iframe 路径，防手机吐纯文本）；分步表单、CSS transition 换页、零内联事件、`triggerSlash` 向上 6 层查找 + 复制兜底、去原生高亮、手机 320–390px 适配；做新卡界面前过一遍 [界面骨架去重](bundle/rph-ui-style/references/06-界面骨架去重.md)。
- **UI 终端**：`initialVariableState / variableState / variableSchema / 模板显示位` 四处一致；由 `--build` 自动写入四路字段（`data.uiTemplates`、`data.ui_templates`、`extensions.ui_templates`、`extensions.rp_hub_ui_templates`）。
- **正则层**：正文容器与对白上色分开写；每条 `replacement == replaceString`、`enabled: true`、`markdownOnly` 与 `promptOnly` 不同真。

### 4.2 装配与一键硬门禁总检

```bash
python3 -B scripts/validate_wangchuan_entry.py --root <工程> --build --out <工程>/outputs/<卡名>_v1.0.json
python3 -B scripts/gate_all.py <工程>/outputs/<卡名>_v1.0.json --standard <工程>/card_standard.json --require-ui --pack <封面.png>
```

`gate_all.py` 一键串行校验：
1. **硬门禁（红灯直接拒绝出包）**：正文零元词/章号污染、有效内容 ≥80%、单轮硬线 ≤110,000、UI 四路一致、正则双字段一致、无裸 HTML `first_mes`、`card_audit.cjs` 零错误、`regex-doctor.mjs` 全过、双块 PNG 回读一致。
2. **软可读性/可达性复核（绝不机械一刀切）**：自动生成 `<卡名>_可达性账本.md`，按 [09-可达性深度审核](bundle/rph-keyword-review/references/09-可达性深度审核.md) 与 [11-审核经验与防误判](bundle/rph-keyword-review/references/11-审核经验阶段总结与防误判.md) 人工核对「UI / 人 / AI 三通路」与场景误触；需要多轮场景回放时运行 `node bundle/rph-keyword-review/scripts/structure-audit.mjs <卡.json> <用例.json>`。

### 4.3 交付与归档纪律

- 只把最新版 JSON / PNG 与简明验收说明放进 `/sdcard/工作区/交付文件夹/<项目名>/`（HTML 预览放 `预览/`），旧版移入 `归档文件夹/_交付旧版本/<项目名>/`。
- 验收说明必须按 [11-宿主与实玩边界](references/workflow/11-host-validation.md) 如实分列「已执行」与「未执行」（真机渲染、点击链路、流式容忍、真模型实玩、站点上传未跑就写未执行，绝不编造绿灯）。

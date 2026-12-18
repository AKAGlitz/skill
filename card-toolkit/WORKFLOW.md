# 制卡统一工作流 v5.0（四段硬卡点与验收标准）

> 本文件是唯一生产流程。所有红线均由 `init_layered_card.py`、`plan_card.py`、`build_ui_kit.py`、`validate_wangchuan_entry.py` 与 `gate_all.py` 强制耦合执行。
> 完整四角色裁决、Finding 模板与专项核查清单见 [16-acceptance-gates.md](references/workflow/16-acceptance-gates.md)。

## 协作模式与通用验收铁律

- **M1 持续制作（默认）**：方向已明确时自动走完 4 阶段，每过一闸简短报进度与实测数字；只问真正阻塞的缺项。
- **M2 阶段协作**：用户要求先看方案或样条时，在阶段 1 或阶段 2 停下确认。
- **M3 局部返修**：只动指定模块；改 UI/正则/开场白只动 `card_meta.json`，绝不污染已通过的世界书条目；改完必须按 [12-联动修改自查表](bundle/rph-release-gate/references/12-联动修改自查表.md) 用旧值全卡反搜归零。
- **验收四档裁决**：`PASS`（硬阻断全过且人工判断通过） / `CONDITIONAL`（无硬阻断，仅留非阻断观察或真机未验项） / `NEEDS_REVISION`（有阻断项，生成 repair 任务修完复审） / `REJECT`（方向/源/契约错，退回阶段 1）。
- **禁止糊弄措辞**：严禁写「基本通过」「应该没问题」「字数够了所以质量达标」「上次通过了」；未跑真机/流式/实玩一律直写「未执行」。

---

## 阶段 1 · 拆书普查与立项定盘子（S1）

**硬前提：禁止只读前几十章就拍脑袋定条目表！**

1. **全量素材普查**（改编长篇小说/多资料项目必做）：
   - 外部资料只读；按章节/卷幕统计全书出场频次 Top 人物、全部主要地点、独立势力、核心机制/道具与卷幕时间线，产出《素材覆盖表》与事实账本 `src/facts_ledger.json`。
   - 原著事实、卡内原创、待核留白**只在账本里分开登记**；正文一律写成戏内自然表述。
2. **选架构、信息域与拆分粒度**：
   - 先按卡型选配方（[15-卡型配方](references/workflow/15-card-type-recipes.md)），按需套用 [28-分层导引](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)、[30-夜歌双层分流与状态行](bundle/rp-worldbook/references/30-双层分流与状态栏驱动_夜歌范式.md)、[31-网状叙事](bundle/rp-worldbook/references/31-网状叙事_时空双轴交叉触发.md)、[10-危机合约动态世界书](bundle/rph-advanced-design/references/10-动态世界书与DLC数据包_危机合约范式.md)、[11-15条玩法做法卡](bundle/rph-advanced-design/references/11-玩法做法速查卡_15条.md)。
   - **单一实体铁律**：一城一条、一人一条、一核心机制/组织一条，严禁把多实体揉成 `A·B·C` 或 `XX总览`。
   - 中大型改编/大世界整卡必须覆盖「L0协议 / L1导引 / 地点 / 人物 / 势力与机制 / 剧情 / 关系」全信息域，禁止只拆二三十人凑总字数。
3. **建工程与锁定预算**：
   ```bash
   python3 -B scripts/init_layered_card.py <工程> <卡名> --preset standard --strict-facts --no-sample-entries
   python3 -B scripts/plan_card.py prepare --root <工程> --intake <投料计划.json>
   python3 -B scripts/plan_card.py status --root <工程>
   ```

### S1 过闸验收标准（缺一项不许进阶段 2）
- [ ] **全书覆盖**：改编项目有《素材覆盖表》与 `facts_ledger.json`，非盲抽前几十章；原作/原创/待核分开登记。
- [ ] **预算闭环**：`plan_card.py prepare` 通过，全部任务目标字数之和等于 `target_total_chars`（±5%），人物目标 ≥3,000（不分主配），依赖图无环。
- [ ] **结构干净**：无多实体硬合并标题，常驻仅放协议/导引/文风，估算单轮 <110,000 汉字，每个大类均指定了至少 1 条 representative 样条。

---

## 阶段 2 · 样条校准（S2）

先写 **1 条代表人物 + 1 条代表地点 + 1 条代表剧情**（以及编译出 1 版开场白界面预览）：
- 人物：群像/多人卡一律走 [正统面具](bundle/char-mask/GUIDE.md)（欲望｜厌恶｜红线 + 三副基础面具 + 双层渗透 + 结局态，防 [扩写翻车与约束密度失衡](bundle/char-anti-drift/references/02-人设扩写翻车与约束密度.md)）；单人深挖可走 [char-core](bundle/char-core/GUIDE.md)。
- 地点：特色、风物、民俗、四档事件长在地点条目自己身上（[29-条目颗粒度与内容归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md)）。

### S2 过闸验收标准（未校准不许批量铺量）
- [ ] **脚本硬过**：代表人物、代表地点、代表剧情全部通过 `validate_wangchuan_entry.py`（0 元词污染、0 乱码、0 占位词、三要素与字数达标）。
- [ ] **人工语感过关**：人物口吻换给别人说不成立、有「她怎么忍」遮掩动作、无强度词堆砌；地点句子挪到别处不成立；剧情有起承转合与不可逆事实且零预设玩家动作。
- [ ] **开场白初版可编译**：`build_ui_kit.py` 通过 `node --check`，界面骨架按题材定制（非只换标题换色）。

---

## 阶段 3 · 小批写作与逐条过闸（S3）

1. **派单四件套（缺一件不派）**：① 原文逐句出处行段 ② 本条要解决的具体场景 ③ 必须成立的事实清单 ④ 写手交付自证（三句可直接演的正文句）。
2. **每批最多 1~2 条**；长条在同一任务分段写后合成完整档案，严禁把人物拆成「外貌/语言/性格」碎条（[10-导引真伪与人物拆分](bundle/rph-keyword-review/references/10-导引真伪与人物拆分.md)）。
3. **逐条校验与独立审稿**：
   ```bash
   python3 -B scripts/plan_card.py next --root <工程> --limit 2
   python3 -B scripts/validate_wangchuan_entry.py --root <工程> src/entries/<ID>.json
   python3 -B scripts/plan_card.py update --root <工程> --task <ID> --state passed --review <审稿结果.json>
   ```
   - 续接先跑 `plan_card.py reconcile` 再 `status`（[04-resume](references/workflow/04-resume.md)）。

### S3 过闸验收标准（逐条生效，写手自报不算通过）
- [ ] **硬检（Checker）**：字数与有效占比达标（人物 ≥3,000，非短条有效占比防注水）、零元词/章号（`原文没有/待核/第X章/据楼`）、零乱码（`\ud800-\udfff`/`\ufffd`）、零占位词、引用行段真实命中、无多实体合并、无 `scanDepth=0` 或贪婪前瞻。
- [ ] **语义审稿（Judge）**：生产者≠审稿者；因果成立、口吻区分、不提前剧透后幕、至少 3 句真实存在且能直接演的正文句；若为 L1/上层导引，遮住下级名字后仍能让人判断分支内容（非假导引）。
- [ ] **失败闭环**：任一 blocker 记入 repair，修完对最新稿复审，不靠手改跳过账本。

---

## 阶段 4 · 三件套编译、一键硬门禁与交付（S4）

### 4.1 三件套编译（整卡必配，纯世界书委托除外）
```bash
python3 -B scripts/build_ui_kit.py --config <工程>/ui_config.json --out-dir <工程>/preview/ui --apply-meta <工程>/card_meta.json
```
- 开场白：`first_mes` 仅放 ASCII 占位符；显示正则以 `<html lang="zh-CN">` 开头、零内联事件、`triggerSlash` 6 层查找 + 复制兜底、去原生高亮、手机 320–390px 适配；过 [06-界面骨架去重](bundle/rph-ui-style/references/06-界面骨架去重.md)。
- UI 终端：模板显示位 / `variableSchema` / `initialVariableState` / `variableState` 一致，无孤儿变量。
- 正则层：正文容器与对白上色分离；`replacement == replaceString`、`enabled: true`、`markdownOnly` 与 `promptOnly` 互斥。

### 4.2 装配与一键总检
```bash
python3 -B scripts/validate_wangchuan_entry.py --root <工程> --build --out <工程>/outputs/<卡名>_v1.0.json
python3 -B scripts/gate_all.py <工程>/outputs/<卡名>_v1.0.json --standard <工程>/card_standard.json --require-ui --pack <封面.png>
```

### S4 最终交付验收标准（硬阻断 + 软复核 + 诚实边界）
1. **自动化硬门禁（`gate_all.py` 必须返回 0，任一红灯禁止交付）**：
   - [ ] **无意义元词清零**：正文零 `原文没有/原著未明/待核/这里不编/来源于第X章/（第X章）/据楼/本条目负责` 污染、零代理区/替换乱码字符。
   - [ ] **反垃圾注水双线达标**：汇总有效内容 ≥80%，且**单条有效内容占比 ≥70%**（`gate_all.py` 直接硬拦单条水肉）；单轮重负载估算 <110,000 汉字。
   - [ ] UI 四路字段（`data.uiTemplates` / `data.ui_templates` / `extensions.ui_templates` / `extensions.rp_hub_ui_templates`）逐字节一致；UI 变量与模板占位符无孤儿/缺项。
   - [ ] 所有正则 `replacement == replaceString`、`markdownOnly/promptOnly` 不冲突；`first_mes` 无裸 HTML；整卡模式具备 `<html` 开场白正则且零内联事件。
   - [ ] `card_audit.cjs` 0 errors、`regex-doctor.mjs` 通过、双块 PNG（`RoleplayHubCard` + `chara`）回读一致。
2. **最终人工复查（无意义元词 / 注水 / 关键词可达性 / 联动）**：
   - [ ] **关键词可达性逐条复查**：审读 `<卡名>_可达性账本.md`（按 [09-可达性深度审核](bundle/rph-keyword-review/references/09-可达性深度审核.md) 与 [11-审核经验与防误判](bundle/rph-keyword-review/references/11-审核经验阶段总结与防误判.md)），对未达项做 UI / 人 / AI 三通路判读、排查上游断链与泛词扇出，绝不搞机械死词率一刀切；必要时跑 `structure-audit.mjs` 多轮回放。
   - [ ] **注水与套话复查**：清查 `gate_all.py` 标出的跨条重复模板段、空洞套话密集条、假导引、同 `position` 重复 `order`、疑似多实体硬合并，以及 `creator_notes` 是否具备 ≥2 个 `#标签`（<10 万字不标 `#大世界`）。
   - [ ] 改过旧规则/协议的卡，已按 [12-联动修改自查表](bundle/rph-release-gate/references/12-联动修改自查表.md) 用旧值反搜全卡归零。
3. **交付落位与诚实边界**：
   - [ ] 只把最新版 JSON / PNG 与简明验收说明放入 `/sdcard/工作区/交付文件夹/<项目名>/`（HTML 预览放 `预览/`），旧版入 `归档文件夹/_交付旧版本/<项目名>/`，长周期项目同步更新施工台账。
   - [ ] 验收说明按 [11-宿主与实玩边界](references/workflow/11-host-validation.md) 分列「已验证」与「未执行」（真机渲染、点击链路、流式两轮、真模型正文、站点上传未跑就明确写未执行）。

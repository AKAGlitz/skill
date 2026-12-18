# 制卡工具箱全集索引 v5.0

> 唯一生产主流程：[WORKFLOW.md](WORKFLOW.md) · 总导引：[SKILL.md](SKILL.md)
> `bundle/` 下全部 **23 个**专项主文档已统一命名为 `GUIDE.md`，避免与顶层唯一入口 `SKILL.md` 抢触发。

---

## ① 平台与架构（4 个）

| 目录 | 核心内容 |
|---|---|
| [rph-card-architecture](bundle/rph-card-architecture/GUIDE.md) | 总体架构选型：模式 A 多脚本渲染型 vs 模式 B 自包含应用直连型；组件协同与状态所有权 |
| [rph-advanced-design](bundle/rph-advanced-design/GUIDE.md) | 高级工程：四维驱动、事件池、CoT、抗漂移、**[10-动态世界书与DLC数据包（危机合约范式）](bundle/rph-advanced-design/references/10-动态世界书与DLC数据包_危机合约范式.md)**、**[11-15条玩法做法速查卡](bundle/rph-advanced-design/references/11-玩法做法速查卡_15条.md)**、**[12-内嵌地图制作与托管经验](bundle/rph-advanced-design/references/12-内嵌地图制作与托管经验.md)** |
| [rph-version-contract](bundle/rph-version-contract/GUIDE.md) | 平台版本边界：1.8.1 / 1.8.3 / 1.9.x / 2.0.x 差异、宿主契约与模型选择器 |
| [rph-migration-terms](bundle/rph-migration-terms/GUIDE.md) | 变量 UI ⇄ 正则 UI 迁移、Protection 分片、术语消歧、音频互斥协议 |

## ② 世界书、触发与排障（5 个）

| 目录 | 核心内容 |
|---|---|
| [rp-worldbook](bundle/rp-worldbook/GUIDE.md) | 忘川分层骨架、11 万硬拒绝线、80% 有效内容；重点读 **[28-分层导引](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)**、**[29-条目颗粒度与归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md)**、**[30-双层分流与状态栏驱动（夜歌范式）](bundle/rp-worldbook/references/30-双层分流与状态栏驱动_夜歌范式.md)**、**[31-网状叙事时空双轴交叉](bundle/rp-worldbook/references/31-网状叙事_时空双轴交叉触发.md)** |
| [rp-worldbook-position](bundle/rp-worldbook-position/GUIDE.md) | 四参数源码机理（`position` / `depth` / `order` / `scanDepth`、`scanDepth=0` 永不激活、合并与缓存） |
| [rp-card-mechanics](bundle/rp-card-mechanics/GUIDE.md) | 机制层五问：时序对齐 / 触发 / 取用 / 输出 / 时效，验证写进去到底生不生效 |
| [rph-keyword-review](bundle/rph-keyword-review/GUIDE.md) | 关键词可读性与可达性审查唯一入口：三通路、[09-可达性深度审核](bundle/rph-keyword-review/references/09-可达性深度审核.md)、**[10-导引真伪与人物拆分](bundle/rph-keyword-review/references/10-导引真伪与人物拆分.md)**、**[11-审核经验阶段总结与防误判](bundle/rph-keyword-review/references/11-审核经验阶段总结与防误判.md)**、脚本 `reachability_audit.py` / `batch_audit.py` / `structure-audit.mjs` |
| [rp-pitfalls](bundle/rp-pitfalls/GUIDE.md) | 五类实卡错题集（正则 / 世界书 / UI / 角色 / 流程工程），按症状查分册，不整读 |

## ③ 正则与 UI（3 个）

| 目录 | 核心内容 |
|---|---|
| [rp-regex](bundle/rp-regex/GUIDE.md) | 正则工程：渲染分支、保护分片、`replacement`/`replaceString` 双字段同步、流式容忍与性能 |
| [rp-ui](bundle/rp-ui/GUIDE.md) | UI 机制：变量 UI / 正则 UI / 世界书 UI、更新链路、iframe 与 CSS/JS 运行时 |
| [rph-ui-style](bundle/rph-ui-style/GUIDE.md) | 信息架构、视觉预算槽位、原生控件治理、**[06-界面骨架去重](bundle/rph-ui-style/references/06-界面骨架去重.md)** |

## ④ 验收与工具链（2 个）

| 目录 | 核心内容 |
|---|---|
| [rph-release-gate](bundle/rph-release-gate/GUIDE.md) | 交付前自动化门禁、流式/点击核查与 **[12-联动修改自查表](bundle/rph-release-gate/references/12-联动修改自查表.md)**（改一处查其余 8 组强耦合） |
| [rph-toolchain](bundle/rph-toolchain/GUIDE.md) | 工具链：API、流式解析、Python 批处理、PNG tEXt 与 **[08-批量条目工程六条教训](bundle/rph-toolchain/references/08-批量条目工程六条教训.md)**（逐条口径/乱码扫查/独立复核） |

## ⑤ 角色、剧情与场景（6 个）

| 目录 | 核心内容 |
|---|---|
| [char-mask](bundle/char-mask/GUIDE.md) | **正统面具与多人卡唯一人设规范**：欲望｜厌恶｜红线、三副基础面具、双层渗透、客观结局态、去好感数值；**[04-人设三层拆分与事件推进](bundle/char-mask/references/04-人设三层拆分与事件推进.md)**（简版/状态详版/时间补丁） |
| [char-narrative-arc](bundle/char-narrative-arc/GUIDE.md) | 长线剧情起承转合（纯外来冲击、多入口、零预设玩家动作）与结局态分流 |
| [char-scene](bundle/char-scene/GUIDE.md) | 地理场景世界书、情感地图、五感优先、NPC 三功能与阶段化反应 |
| [char-anti-drift](bundle/char-anti-drift/GUIDE.md) | 防漂移四条硬约束、硬事实锚点、崩溃上限、静态去过期状态；**[02-人设扩写翻车与约束密度](bundle/char-anti-drift/references/02-人设扩写翻车与约束密度.md)**（行为禁令/强度词占比/她怎么忍） |
| [char-nsfw](bundle/char-nsfw/GUIDE.md) | 亲密向写法：落回人设六段链条与认知错位法 |
| [char-core](bundle/char-core/GUIDE.md) | 纯单人主角卡轻量参考（生境 + 调色盘；≥2 人或面具卡一律走 `char-mask`） |

## ⑥ 特化文风与生图（3 个）

| 目录 | 核心内容 |
|---|---|
| [nsfw-style](bundle/nsfw-style/GUIDE.md) | 特化文风与 XP 玩法分层规范（常驻写法层 vs 按需特化层） |
| [nai5-prompt-expert](bundle/nai5-prompt-expert/GUIDE.md) | NAI V5 提示词与复杂构图专家 |
| [nai-imagegen](bundle/nai-imagegen/GUIDE.md) | STA1N 中转出图 + imgbb 图床直链执行链路 |

---

## ⑦ 工作流专项参考（`references/workflow/`）

| 文件 | 用途 |
|---|---|
| [03-banlist.md](references/workflow/03-banlist.md) / [03-一次性入口问卷.md](references/workflow/03-一次性入口问卷.md) | 禁用表达清单 / 仅用于检查关键缺项 |
| [04-resume.md](references/workflow/04-resume.md) / [07-外部原件基底检查.md](references/workflow/07-外部原件基底检查.md) | 断点续接协议 / 存量旧卡基底保护 |
| [08-template-routing.md](references/workflow/08-template-routing.md) / [09-materials-and-batches.md](references/workflow/09-materials-and-batches.md) | 内容模板统一路由 / 素材拆单与地点扩张 |
| [10-maid-mother-sample.md](references/workflow/10-maid-mother-sample.md) / [11-host-validation.md](references/workflow/11-host-validation.md) | 母样取舍边界 / 宿主与实玩验证口径 |
| [13-novel-to-sandbox.md](references/workflow/13-novel-to-sandbox.md) / [14-structure-sample-full-card.md](references/workflow/14-structure-sample-full-card.md) / [15-card-type-recipes.md](references/workflow/15-card-type-recipes.md) | 小说转箱庭蓝图 / 整卡结构样本 / 三类卡型配方 |
| [16-acceptance-gates.md](references/workflow/16-acceptance-gates.md) / [17-opening-and-ui-conversion.md](references/workflow/17-opening-and-ui-conversion.md) | AI 四角色验收门径与裁决契约 / 开场白与 UI 模板改造流程 |

---

## ⑧ 模板、可复用组件与脚本（`templates/` · `components/` · `scripts/`）

### 模板与组件
- **通用文风（双版并存）**：[通用文风世界书_动作镜头与低频心声_v4.0.json](templates/通用文风世界书_动作镜头与低频心声_v4.0.json)（正剧/全题材通用）、[通用文风世界书_镜头与心声_v1.3.json](templates/通用文风世界书_镜头与心声_v1.3.json)（保留对照）
- **泛用 UI/开场白配置底座**：[templates/ui_kit/ui_config.example.json](templates/ui_kit/ui_config.example.json)（配 `scripts/build_ui_kit.py` 一键编译）
- **世界书骨架**：[layered_interleaved_preset.json](templates/layered_interleaved_preset.json)、[entry_recipes.json](templates/entry_recipes.json)、[sandbox_novel_blueprint.json](templates/sandbox_novel_blueprint.json)、[世界书骨架模板卡_v1.0.json](templates/世界书骨架模板卡_v1.0.json)
- **标准与样例**：[card_standard.example.json](templates/card_standard.example.json)、[production_intake.example.json](templates/production_intake.example.json)、[acceptance_verdict.example.json](templates/acceptance_verdict.example.json)
- **成品组件**：[components/music/](components/music/README.md)（BGM 协议 + 播放器正则）、[components/opening/](components/opening/README.md)（名册轮换 JS/CSS 与改造指南）
- **动态世界书现抄组件**：[components/dynamic_worldbook/](components/dynamic_worldbook/README.md)（真机实测通过的 `panel_template.html` + 常驻状态板/协议 + 双字段同步正则 + DLC 目录示例 + jsdom 测试，改顶部常量即可套用）

### 核心脚本（统一唯一生产链）
| 脚本 | 作用 |
|---|---|
| `scripts/init_layered_card.py` | 初始化工程（含 `card_standard.json`、`facts_ledger.json`、`card_meta.json`、`ui_config.json`） |
| `scripts/plan_card.py` | 总字数分配、原句任务包、代表稿依赖与断点续接 |
| `scripts/validate_wangchuan_entry.py` | 逐条门禁（字数/三要素/占位/正文元词零容忍/反多实体合并/事实账本）+ 全量审计 + `--build`（自动四路 UI + 双字段正则同步） |
| `scripts/build_ui_kit.py` | 从 `ui_config.json` 一键编译 `<html lang="zh-CN">` 表单式开场白 + 轻终端 + 8 条标准正则（含 `node --check`） |
| `scripts/gate_all.py` | **唯一交付总检闸机**：串联元词/正则/UI/有效占比/四路同步/静态审计/regex-doctor + 自动产出可读性可达性账本 + 可选 `--pack` 封双块 PNG |
| `scripts/verify_effective_content.py` / `scripts/content_metrics.py` | 80% 有效内容占比与统一汉字词法计数 |
| `scripts/sync_ui_fields.py` / `scripts/sync_regex_fields.py` | 独立四路 UI 同步检查与正则双字段同步工具 |
| `scripts/pack_card_png.py` | JSON ⇄ PNG 双 tEXt 块（`RoleplayHubCard` + `chara`）互转与 CRC 回读 |
| `scripts/pipeline/card_audit.cjs` | 成品静态结构、正则语法、假名/繁体与首轮触发检查 |
| `scripts/flow/regex-doctor.mjs` / `gate.mjs` / `key-audit.mjs` / `skeleton.mjs` | 正则边界体检与卡片骨架读取 |
| `scripts/sta1n_image.py` / `scripts/sta1n_jobs.py` | STA1N 出图与 imgbb 上传 |
| `scripts/release_bundle.py` | 工具箱自检与发布包导出（防私有配置/断链泄漏） |
| `tests/eval/tasks.md` | 5 道固定回归评估题（改 skill 后对照验效果） |

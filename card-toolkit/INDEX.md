# 制卡工具箱全集索引 v4.2

> 生产唯一入口：[WORKFLOW.md](WORKFLOW.md)。内容模板：[统一路由](references/workflow/08-template-routing.md)。资料、计划、样稿、写手和续接：[取材拆单](references/workflow/09-materials-and-batches.md)。
> v4.2聚合旧模板、外包覆盖/回放方法和女仆母样工艺；专项资料保留来源，不将历史项目数字当新硬规则。

> 本目录 `bundle/` 内置 **23 个**去重对齐后的精锐专项，全部平级、互不嵌套。
> 唯一总流程见顶层 `WORKFLOW.md`；结构与内容模板见 `templates/`；门禁与工具见 `scripts/`。新生产路径使用显式工程目录，历史案例保留原环境记录，不据此宣称所有旧工具跨平台可直接运行。
>
> **v4.1 升级记录（2026-11-22）**：
> - 补齐世界书 L0 基础规则三件套：**纯提示规划思维链（绝对禁检查功能，防无限循环与正文进 CoT）**、**防全知与信息迷雾（角色认知从自身出发 + 正文锁死当下聚焦主角视听范围）**、**面具与扮演总则**；
> - 内置通用可导入文风世界书模板 `templates/通用文风世界书_镜头与心声_v1.3.json`（实测反推版，6 条 system_top）；
> - 彻底解耦一切本机私有路径，形成单一可公开发布的完整 Skill 包。

---

## ① 平台与架构（4 个）

| 目录 | 核心内容 |
|---|---|
| `rph-card-architecture` | 总体架构选型：模式 A 多脚本渲染型 vs 模式 B 自包含应用直连型；组件协同与状态所有权。 |
| `rph-advanced-design` | 复杂卡高级工程：四维驱动、变量持久化、事件池、CoT 设计、抗注意力漂移、生图视觉锚点。 |
| `rph-version-contract` | 平台版本边界：1.8.1 / 1.8.3 / 1.9.x 差异、宿主契约、三槽位模型选择器、跨版本迁移。 |
| `rph-migration-terms` | 变量 UI ⇄ 正则 UI 迁移、Protection 分片影响、术语消歧、音频互斥协议。 |

## ② 世界书与关键词（5 个）

**世界书结构示例：分层交错导引结构/树状世界书分支体系** → [独立思维框架](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)。先设计“未命中也有基础认知、当前分支展开、兄弟分支不全展开”，再设层号与字段；适用于地点、人物、剧情、机制等，不以玩家查资料式提问为前提。

**条目颗粒度与内容归属（地区特色/风物/民俗/事件写在哪）** → [29-条目颗粒度与内容归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md)。特色、风物、民俗、事件都长在地点条目自己身上，按颗粒度分层落位，不另开风物/民俗/事件总览条目；含 L2→L3→L4 同一民俗的三层写法对照、事件何时才单独开池、keys 方向判据（取父条自身地名而非父条 keys）。

| 目录 | 核心内容 |
|---|---|
| **`rp-worldbook`** | **忘川分层交错导引预设骨架（L0/L1/L1b/L2–L4/L999）**、单轮 11 万硬拒绝线、2 字普通键 + 专名喂词 + 轻量特化单字动作键豁免、`/…/` 逗号保护、80% 有效内容门槛。 |
| `rp-worldbook-position` | **插入位置 / 深度 / 排序 / 扫描深度四参数**源码级机理（`scanDepth=0` 永不激活、深度饱和、7 个 position）。 |
| `rp-card-mechanics` | 机制层五问：时序对齐 / 触发 / 取用 / 输出 / 时效，验证写进去到底生不生效。 |
| **`rph-keyword-review`** | **关键词写 / 审 / 修唯一入口（v3.1）**：结构先于键、三条触发通路、供给链审查、正则分诊、可执行多轮回放、逐条可达性深度查验（09 + reachability_audit.py）。 |
| `rp-pitfalls` | 五类错题集（正则 / 世界书 / UI / 角色 / 流程工程，含沙箱 HTML 防丢块纪律），按症状排障。 |

## ③ 正则与 UI（3 个）

| 目录 | 核心内容 |
|---|---|
| `rp-regex` | 正则脚本工程规范：渲染分支、保护分片、`<style>` 数据块路线、`replacement`/`replaceString` 双字段同步、流式容忍与功耗。 |
| `rp-ui` | UI 工程机制：变量 UI / 正则 UI / 世界书 UI 三种实现、两条更新链路可见性、iframe 与 CSS/JS 运行时。 |
| `rph-ui-style` | UI 信息架构、结构层、视觉预算槽位与原生控件治理（`references/frontend-design/` 已收口八种视觉风格锚点）。 |

## ④ 验收与工具链（2 个 · 总流程统一看 `WORKFLOW.md`）

| 目录 | 核心内容 |
|---|---|
| `rph-release-gate` | 交付前自动化门禁与反向警示（结构、字段、世界书、正则、UI、开场白、按钮、生命周期与流式验收）。 |
| `rph-toolchain` | 工具链：API 生成、流式解析、Python 批量改卡、卡数据模型、PNG tEXt、调试。 |

## ⑤ 角色、剧情与场景（6 个）

| 目录 | 核心内容 |
|---|---|
| **`char-mask`** | **忘川正统面具与多人卡唯一人设规范**（对齐魔裁 v1.9）：核心三要素（欲望｜厌恶｜红线）、内外同层独立、动物/社会辅名不进正文、去半生境来路、不强求自然提起过往（仅恋旧加爱回忆）、双层渗透、认清自己客观结局态分岔、去好感数值。 |
| `char-narrative-arc` | 长线剧情起承转合（纯外来冲击、多入口、零预设玩家动作）与结局态四维社交分流。 |
| `char-scene` | 扎实地理场景世界书、情感地图、五感优先、NPC 三功能与阶段化事件反应。 |
| `char-anti-drift` | 防漂移四条硬约束、硬事实锚点、崩溃上限、静态去过期状态、可观察事实推进。 |
| `char-nsfw` | 亲密向写法：落回人设六段链条与认知错位法。 |
| `char-core` | 纯单人主角卡轻量参考（生境 + 正统调色盘；≥2 人或面具卡一律走 `char-mask`）。 |

## ⑥ 特化文风与生图（3 个）

| 目录 | 核心内容 |
|---|---|
| `nsfw-style` | 特化文风与 XP 玩法世界书分层规范（常驻写法层 vs 按需特化层，基于真实语料提炼）。通用「贴身旁白代叙」文风已独立沉淀为可导入世界书。 |
| **`nai5-prompt-expert`** | **NAI V5 提示词与复杂构图专家**（默认生图协作位）。 |
| `nai-imagegen` | STA1N 中转出图 + imgbb 图床直链执行链路。 |

## ⑦ 可复用组件（`components/`）

从实卡拆出的成品零件，带来源与实测边界。与 `bundle/`（规范）、`templates/`（骨架）分层：这里是可以直接装进卡的成品。

| 路径 | 内容 |
|---|---|
| `components/README.md` | 组件库约定与待拆清单 |
| `components/music/` | 场景 BGM 协议（世界书）+ 条件播放器正则 + 状态行清理 + 13 类曲目映射（《魔法少女的扣扣审判》v2.12 拆分） |

---

## 自动化建工程、门禁与工具脚本（`scripts/` & `templates/`）

| 路径 | 用途 |
|---|---|
| `templates/layered_interleaved_preset.json` | 预设分层交错导引骨架（`standard` 多级大卡版 / `compact` 紧凑箱庭版，含 L0 防全知与纯提示思维链） |
| `templates/通用文风世界书_镜头与心声_v1.3.json` | 通用可导入文风世界书（从 14.6 万汉字实跑正文反推：无符号心声六法、施受分工、对白咬合、玩家言行授权；6 条全 system_top） |
| `templates/card_standard.example.json` | 项目类别下限、原始总字数与容差、有效内容、触发估算标准 |
| `templates/entry_recipes.json` | 29种内容骨架的稳定ID、专项路径、填写方法和落位 |
| `templates/sandbox_novel_blueprint.json` | 箱庭小说转卡世界书蓝图：条目族、内容骨架、原文证据、必答问题与相对权重（配 `references/workflow/13-novel-to-sandbox.md`） |
| `templates/production_intake.example.json` | 助手读资料后填写的投料计划，不是要求用户手工派单 |
| `references/workflow/14-structure-sample-full-card.md` | 整卡世界书结构样本（笼中金丝雀 v6.152 抽象版）：L0 总纲→入口→剧情→结局→规则→系统→人物→NPC→地点→内容库→文风→外围的分层总览与最小骨架 |
| `references/workflow/15-card-type-recipes.md` | 卡型配方：单人/箱庭、大世界·角色中心、大世界·群像百科三种范式的必选层、可裁层、关键专项、常见坑与选型速查 |
| `scripts/plan_card.py` | 总字数分配、原句任务包、依赖/代表稿、状态与证据续接，不调用模型 |
| `scripts/content_metrics.py` | 统一汉字与有效内容词法计数，不能代替语义审稿 |
| `scripts/init_layered_card.py` | 一键按预设模板初始化角色卡工程目录与槽位 |
| `scripts/validate_wangchuan_entry.py` | 逐条门禁（字数/三要素/占位/触发回放/事实账本/SHA256 指纹）+ 全量分层交错审计 + 打包输出 |
| `scripts/verify_effective_content.py` | 80% 有效内容占比自动化断言 |
| `scripts/pipeline/card_audit.cjs` | 本流程使用的独立成品静态审计 |
| `scripts/pipeline/`其他工具 | 历史外部工程工具，项目格式与规则不同；不混入新生产必跑链，须迁移适配 |
| `scripts/flow/*` | 骨架读取与正则体检（`skeleton.mjs`、`regex-doctor.mjs`、`gate.mjs`、`key-audit.mjs`） |
| `scripts/sta1n_image.py` / `pack_card_png.py` | STA1N 一键生图上传 / 角色卡 JSON ⇄ PNG 双 tEXt 块互转回读 |

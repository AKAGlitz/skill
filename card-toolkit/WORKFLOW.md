# 制卡统一工作流 v4.2

这是一套由助手执行、文件账本可续接的制卡流程，不是无人值守模型服务器。用户给资料、模板和目标世界书总字数后，助手负责读资料、规划条目、生成任务包、分批写作、审稿和交付。程序处理计数、引用核对、任务状态及装配；内容判断由写手和审稿承担。

## 0. 接单与模式

- **M1 持续制作**：方向已明确或用户已交出取舍时，规划、样稿和验收由助手完成，阶段简短报进度，不逐闸索要确认。只询问真正影响成品且无法从资料确定的缺项。
- **M2 阶段协作**：用户要求先看方案/样稿时，在约定的阶段暂停；不额外增加问卷轮次。
- **M3 局部返修**：只处理指定模块，保留其他内容及已有项目状态。
- 单纯询问能力或审查模板不启动创作。只做规划时不把空槽位发成正式卡。

最小输入：资料位置、采用模板、目标总字数；题材/版本/玩家身份与补写范围从当前指令和资料确定。

**阶段 → 专项索引（每一步先看这张表，别从零开始设计）**

| 阶段 | 必读 | 按需查 |
|---|---|---|
| G0 素材定案 | `rp-worldbook/SKILL.md` 分层思想、`references/workflow/09-materials-and-batches.md` | `references/workflow/12-source-register.md` |
| G1 模板/条目/字数 | `references/workflow/08-template-routing.md`、`templates/entry_recipes.json` | `rp-worldbook-position/SKILL.md`、`references/workflow/10-maid-mother-sample.md` |
| G1 人物条目 | `char-mask/SKILL.md` | `char-narrative-arc/SKILL.md`、`char-scene/SKILL.md` |
| G1 剧情/机制条目 | `char-narrative-arc/SKILL.md` | `rph-card-architecture/references/12-integrated-patterns.md` |
| G1 关键词 | `rph-keyword-review/SKILL.md` | `references/05-关键词错题集.md`、`references/09-可达性深度审核.md` |
| G2 写/审稿 | `char-anti-drift/SKILL.md`、`rp-card-mechanics/SKILL.md` | `rp-pitfalls/SKILL.md`（按症状翻） |
| G4 UI/正则/装配 | `rp-regex/SKILL.md`、`rp-ui/SKILL.md` | `rph-ui-style/SKILL.md`、`rph-version-contract/SKILL.md` |
| G5 交付 | `rph-release-gate/SKILL.md`、`references/workflow/11-host-validation.md` | `rph-toolchain/SKILL.md` |
| 全程 · AI 裁决 | `references/workflow/16-acceptance-gates.md`（策划/检查/判断/验收四角色、四档裁决、G-1–G6 门径） | `templates/acceptance_verdict.example.json` |
| 全程 · 开场白/UI 改造 | `references/workflow/17-opening-and-ui-conversion.md`（模板提取、资源映射、无上下文改造、验收脚本） | `components/opening/` |

遇到不触发、误触发、写了不生效，先停在这张表里找对应专项，不要凭感觉改。[入口缺项表](references/workflow/03-一次性入口问卷.md)只用于找缺项，不能把十四问整块当作每次必填。

## 1. G0 素材和版本定案

1. 查交付最新基线和用户本次范围；原件、外部资料只读。旧版与有效修改入归档，草稿在制作区。
2. 按来源记录版本、路径、文件指纹。文字按章节/场景/行段读；视频先字幕或OCR、再复核疑点；图片只提可见特征。Office/PDF按当前环境对应工具转录，不能直接假定它是UTF-8文本。
3. 形成**素材覆盖表**：每卷/幕/任务的出场人物、地点、事件、能力、后果、原句出处，以及已写/待写/待深修/待查。事实账本防写错，覆盖表防漏写。
4. 原作事实、明确卡内原创、尚待核实分开登记。素材不支持的具体经历不包装成原著事实。

详见[取材与小批写作](references/workflow/09-materials-and-batches.md)。资料稀薄或原创世界从地点扩张时，使用其中“地点驱动扩张”循环：冻结锚点 → 地点 → 人物 → 事件压力测试 → 推导设定 → 回修；事实、假设、候选分开登记。外部整合包只作为方法来源，不另开一条竞争主流程。

**本阶段完成条件**：明确采用的版本与内容范围，拟写条目都能找到素材；未知不是空白填充授权。

## 2. G1 模板、条目和总字数计划

### 2.1 分开三种模板

**结构先于字段与条目数量。** 采用分层导引时，先读[世界书结构示例：分层交错导引结构/树状世界书分支体系](bundle/rp-worldbook/references/28-分层交错导引结构与树状世界书分支体系.md)：定常驻基础认知、各层本级内容与下级基础信息、当前分支展开范围，再设自然入口和扫描时点。RP供给不依赖玩家查资料式提问；人物外貌、语言等出场必需信息不能拆成生僻问句碎条。树状关系不等于宿主同轮递归召回。地点keys方向不对称：父级可选包含子级key联动背景，子级不得包含父级key。

- **分层/字段**：[分层交错预设](templates/layered_interleaved_preset.json)，standard用于多级大世界，compact用于单级箱庭。位置与扫描语义见[位置专项](bundle/rp-worldbook-position/SKILL.md)。
- **内容写法**：[内容模板注册表](templates/entry_recipes.json)与各专项；群像人设统一使用[正统面具](bundle/char-mask/SKILL.md)，不回退六副面具矩阵或心理混色配额。
- **实卡母样**：取[女仆母样提炼说明](references/workflow/10-maid-mother-sample.md)的组织工艺与成稿密度，不复制具体角色、全部玩法或未验证接口。

### 2.2 定量口径

`target_total_chars`默认指最终启用世界书`content`的汉字合计：包括正文、标题和协议；不含JSON字段、UI、英文、数字、标点、开场白或作者注释。另报有效正文量、有效占比、常驻量和场景实际命中量，不能互相代替。用户明确说有效正文目标时，另设`total_effective_min_chars`并留足原始总量，不把两种数字混算。

任务目标按具体条目、素材责任和权重分配，合计恰好目标；默认验收容差±5%。人物有效汉字下限3000不分主配；其他类别取本项目[标准配置](templates/card_standard.example.json)。预算不足先重排条目范围或总目标，不压短人物与剧情凑数。类别下限是有效正文下限，任务原始目标还需容纳标题与少量协议。

### 2.3 建工程与准备任务

以下命令从工具箱根目录执行，所有项目路径显式指定。推荐不生成示例条目，避免示例与真实任务混装。

```bash
python3 -B scripts/init_layered_card.py <工程目录> <卡名> --preset compact --strict-facts --no-sample-entries
python3 -B scripts/plan_card.py prepare --root <工程目录> --intake <已填投料计划.json>
python3 -B scripts/plan_card.py status --root <工程目录>
```

投料结构参考[投料计划样例](templates/production_intake.example.json)。该JSON由助手读素材后填，不要求用户手工列几十条。每条登记`id/comment/category/template_id/scenario/must_facts/source_refs/dependencies/weight`；来源行段真实可读，至少一个人物/剧情/地点代表条目先行校准。规划器不自动理解原文，也不凭空造事实。

**本阶段完成条件**：条目目标总量一致、依赖无环、具体场景和素材四件套齐全、模板选择符合用户要求。

### 2.4 派单脚本的字数纪律

字数不是写手临场发挥，是派单时定死的合同：

- **每个任务包自带预算**：`plan_card.py next` 生成的任务包必须写明本条目标汉字与容差（默认 ±5%），写手不得自行加减；要改预算就回到规划层改，不在写作时改。
- **合计等于总目标**：所有任务包的目标汉字之和必须等于 `target_total_chars`（含容差），派单后打印每包字数清单，数量级异常即拦。
- **口径一致**：任务包字数按「条目 content 汉字」计，含正文、标题与少量协议文字；不含标记、JSON、英文与标点。有效正文另有下限时单独标注，不与原始目标混算。
- **写作顺序先长后短**：人物、剧情这类长条先派，短条后派，避免长条被挤压成摘要。
- **审稿先量字数**：不足先扩写本条，不许拿别的条目挪字；超过上限先查是否灌水，不直接砍内容。


## 3. G2 代表样稿 → 小批写作 → 审稿准入

1. 先写代表人物、剧情、地点，不先铺几十条。M1由助手审定代表稿，M2按约定交用户看。后续同类任务等待代表稿通过。
2. `next`每次最多取两条就绪任务；写手只读当前任务相关原句、事实和邻接接口，不加载整包历史资料。
3. 单次正文建议1500~2500汉字，按实际模型输出预算调整。长人物/长剧情在**同一任务**分两三次写，最后合成完整条目，不能把人物拆成互不相认的碎条。
4. 同一人物/同一连续幕交给固定写手；不同人物可并行，关系条等人物基底稳定后再写。总控审稿，不把所有通过正文再整本改写一遍。
5. 文字交付到`src/entries/<ID>.json`。审稿检查原句依据、原著/原创区分、场景因果、语言区分、三句能直接演的正文句。脚本只验证引用存在和显式字段，不能证明语义完全正确。

```bash
python3 -B scripts/plan_card.py next --root <工程目录> --limit 2
python3 -B scripts/plan_card.py update --root <工程目录> --task <ID> --state writing
python3 -B scripts/validate_wangchuan_entry.py --root <工程目录> --prepare
python3 -B scripts/validate_wangchuan_entry.py --root <工程目录> src/entries/<ID>.json
python3 -B scripts/plan_card.py update --root <工程目录> --task <ID> --state review
python3 -B scripts/plan_card.py update --root <工程目录> --task <ID> --state passed --review <审稿结果.json>
```

审稿JSON至少含：`task_id`、`verdict:"pass"`、`source_checked:true`、`playable_sentences`三句实际存在的正文。`passed`还会执行逐条门禁，并登记文件、引用、评审和审批指纹；写手自报通过不是审稿结果。FAIL只修当前条，不污染已通过稿件。

**本阶段完成条件**：每条有审稿依据和当前指纹；空三要素、空节、占位提示不当正文入账。

## 4. G3 全量、召回和版本交接

```bash
python3 -B scripts/plan_card.py reconcile --root <工程目录>
python3 -B scripts/plan_card.py status --root <工程目录>
python3 -B scripts/validate_wangchuan_entry.py --root <工程目录> --audit --report <工程目录>/audit_report.json
```

- 计划外条目逐条决定，不整目录盲合。正文、键、位置或素材变更会让通过证据失效，并联动下游返修。
- 剧情从**唯一阶段表**生成开场令牌、当前幕键、下一幕接口。终幕不指向不存在的幕；自由态保留主线暂停处。固定三轮只为用户指定项目配置，不作为通用硬锁。
- 同义字段保持一致：`order/insertion_order`、`scanDepth/scan_depth`、`useRegex/use_regex`，不要期待导入器任选一个仍正确。
- 单条触发样例缺失只能记未覆盖。普通键本身的匹配是编译/字面检查，不能冒充自然聊天召回证明。

导出候选卡后，用[多轮召回器](bundle/rph-keyword-review/references/07-回放格式与局限.md)跑正反场景，覆盖开场、相邻幕、旧状态和日常误提：

```bash
node bundle/rph-keyword-review/scripts/structure-audit.mjs <候选卡.json> <回放用例.json>
```

该器测离线候选集合，不证明模型照演或宿主完全等价。

### 4.1 深度可达性查验（逐条）

回放通过只说明候选集合，不说明每条内容在需要时刻有通路。全量阶段再跑一次逐条可达性账本：

```bash
python3 bundle/rph-keyword-review/scripts/reachability_audit.py <候选卡.json> --out <工程目录>/reachability_report.md
```

拿到账本后逐条人工判「未达」：
- 需要时刻是什么，UI / 人 / AI 哪条通路会写出这个键，真正写进消息还是只在静态 HTML。
- 未达不等于死键：玩家自然入口、AI 上层喂词仍可能成立；三条通路都不占才记不可达。
- 链可达查上游：文本提到某键不等于该键会被产出，上游断了下游一起断。
- 修前修后跑同一份账本，对比恢复、丢失与新增误触。

当前top12最大按需条目只作体量估算，实际单轮成本必须加总本轮真实命中的条目，不能拿估算全绿保证不超量。

## 5. G4 UI、媒体和装配

有UI时登记初始态、运行态、schema、隐藏快照、显示位的键名和类型；统一状态写入权。按内容任务选功能，不固定所有卡都带多页大面板。外部的“功能调色盘”可以选模块，不能替换群像面具人设。

正则`replacement/replaceString`同步，显示/提示通道按目标宿主验证；顺序、Protection和旧消息范围不能照搬女仆卡。代码组件与正文解耦，白名单装配，记录每项名称与载荷长度；既有同名组件保留，替换需有明确任务。

媒体默认外链配置，不把母样中的内嵌图像传播到新模板；尊重用户选定模型、画师串和角色视觉来源。生成质量、链接可用性、卡内显示分开验。PNG文本块编码见[封包说明](references/03-卡JSON与PNG互转.md)，需要单`chara`的发布入口与双块原生导入应分别选，不能把本地导入等同实际上传成功。

```bash
python3 -B scripts/validate_wangchuan_entry.py --root <工程目录> --build --out <工程目录>/outputs/<卡名>_vX.Y.json
python3 -B scripts/verify_effective_content.py <工程目录>/outputs/<卡名>_vX.Y.json --standard <工程目录>/card_standard.json
node scripts/pipeline/card_audit.cjs <工程目录>/outputs/<卡名>_vX.Y.json
node scripts/flow/regex-doctor.mjs <工程目录>/outputs/<卡名>_vX.Y.json
```

v4.2统一默认计数器；保留严格证据到成品`extensions.strict_quality`。旧`pipeline/build_card.cjs/verify_card.cjs/content_report.cjs`是另一工程格式，**不作为本流程必跑链**，除非显式迁移适配，不和新门禁争夺标准。

### 5.1 开场白、UI 与正则：强制环节（不做完不算写完）

**判据：下面任何一项缺失，这张卡就是半成品，不许写「已交付」。** 世界书全绿只证明世界书全绿。

参照样本：`外部文件夹/04_完整角色卡_JSON与PNG` 里的原神大世界、崩坏星穹铁道改造版。它们的结构是通用的，照这个走。

**A. 开场白（必须有，且必须是表单式入口）**

1. 结构：封面（进入／致谢）→ 分步向导（身份／人物／起点）→ 档案预览 → 签发。只交一页静态画面不合格。
2. 换页动画：CSS transition + 类切换（`setTimeout`／`requestAnimationFrame` 触发），**不依赖 `animationend`**；入场 200–300ms、`ease-out`。
3. 点击动效：按钮要有 `:active` 反馈（缩放或光晕），不能点了没反应。
4. 去原生高亮：`-webkit-tap-highlight-color: transparent`、自定义 `::selection`、`:focus-visible` 描边、`appearance: none`，不留浏览器默认蓝框。
5. 交付方式：把整理好的档案交给宿主，逐层向上找 `window.triggerSlash`（最多 6 层），由用户按发送；找不到就退回「可全选复制的文本」，不许假装已发送。
6. 零内联事件，全部 `addEventListener`；JS 先过 `node --check`。

**B. UI 终端（必须有）**

7. 至少一个 `rp_hub_ui_templates`：模板 + `initialVariableState` + `variableState` + `variableSchema`。
8. 模板显示位、schema、初始态三处一致；变量契约里没有孤儿变量（隐藏指令要显式标「隐藏」）。
9. 四路字段同步并比对摘要：`data.uiTemplates`／`data.ui_templates`／`extensions.ui_templates`／`extensions.rp_hub_ui_templates`。
10. 每轮由 `<ui_template_updates>` 更新，`id` 与模板 id 逐字一致。

**C. 正则层（必须）**

11. 必备集合：开场白注入、正文容器、对白上色、心理独白渲染、UI 更新块隐藏、数据块兜底隐藏、全局样式注入；清理类（去章号引用、去残留标记、去占位）按需。
12. **正文容器与对白上色是两件事，分开写**：容器负责整段的外壳、排版、字体与留白；对白负责引语上色。不要用一个「包一层容器」的正则代替上色，也不要让上色正则去承担布局。
13. 每条 `replacement == replaceString`；`placement` 按 `1=User`／`2=AI` 选；`markdownOnly` 与 `promptOnly` 不得同真；启用用 `enabled: true`，不只写 `disabled: false`。
14. `regex-doctor.mjs` 必须全过；改键或改正则要做真实卡内容回归，不用手写样例自证。

**D. 视觉**

15. 一套设计令牌（颜色、字体、圆角、边框）由一处生成，开场白、正文容器、UI 终端、预览页共用，不各写一套。

**E. 验收**

16. 交付自检脚本全过：结构平衡、JS 语法、零内联事件、四路一致、变量一致、双件一致、`order` 间隔、无重复键。
17. 真机渲染、点击链路、流式两轮单独记账，没跑就写「未执行」。

**修卡纪律**：卡级层只动 `card_meta.json`（正则 replacement、`ui_templates`、开场白标记），不碰世界书条目；动条目会让全部下游进入返修。两者分开做、分开验。

## 6. G5 实玩与交付

按[宿主与实玩边界](references/workflow/11-host-validation.md)分开记录：静态结构、离线召回、真实宿主读写、真模型正文、站点上传。未执行明确写未执行，不能由字数占比推导高质量，也不能由JavaScript能编译推导按钮可发送。

交付只同步最新版成品和简明验收到项目交付位，HTML放该项目预览目录；旧版入归档。所有阶段日志、任务包、机器报告留制作区。交付的不是空骨架。规则和代码未运行的部分如实列出，不编造绿灯。

**交付前逐项过 [5.1](#51-开场白ui-与正则强制环节不做完不算写完)**：表单式开场白、UI 终端与变量契约、必做正则集合、统一令牌、JSON/PNG 双件、交付自检。缺一项就是半成品，不许写「已交付」。

**双版本交付**：同一个版本号下同时给出两套。
- **自用版**：含本机私有路径、项目名、我方补充与实验内容，放本机 skill 目录。
- **发布版**：由自用版构建，剥掉本机私有路径、账号凭证、项目私有素材与未验证结论，只留可公开的方法、模板与脚本，附 CHANGELOG 与 INSTALL。
两套内容必须来自同一份源，不许手改两份各写各的；发布版构建后再跑一遍链接与占位符检查，确认没有本机路径泄漏。

## 7. 中断、返修与长期维护

- 续接先`reconcile`再`status`，按任务账本取就绪任务，不凭聊天总结猜进度；writing中的任务需核实已有产物后显式续写或返修，不盲重复派单。详见[续接协议](references/workflow/04-resume.md)。
- 资料或用户目标变更先记影响范围和决策，再修依赖链，绝不重置通过账本来掩盖变更。
- 采用新工艺时记来源/版本/适用范围/未验范围；仅一张卡的经验不晋升通用必需项。所有历史资料的数字和过期路由以现行用户要求及此流程为准。

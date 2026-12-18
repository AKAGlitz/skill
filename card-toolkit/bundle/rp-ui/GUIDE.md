---
name: rp-ui
description: RP-Hub 的 UI 做法——**工程机制层**：三种实现方式（变量UI/正则UI/世界书UI）的选择、**变量UI 两条更新链路的信息可见性（世界书只进主模型）**、正则UI 数据块渲染（`<style>` 包裹 + pattern 含尖括号 + 三条正则分工 + minDepth 旧轮清理）、UI 模板变量三处联动、父主题注入与版本化集成、开场白适配、iframe 沙箱与高度同步、字体全层治理、主题切割与对比度。当需要**做状态栏/面板/按钮/选项、写父主题、改卡片外观**、或排查**变量更新失败/面板不更新/变量块报错**时使用。核心是：先分清三种 UI 实现方式再动手，变量增删必须三处联动，写变量约束前先确认走哪条链路（世界书只对主模型生效），父主题必须是版本化运行时集成。含 40 条铁则 + 五份参考文档。⚠️正则语法本身归 rp-regex；**从零设计 UI 的「信息域怎么分、该有几类颜色/切角」等结构决策归 `rph-ui-style`**（本 skill 只管"能不能跑"，不管"该怎么规划"）。触发词（用户真实说法）：UI／界面／面板／状态栏／主题／按钮／交互／变量／变量更新失败／面板不更新／高度／字体／开场白／父主题／外观／点不动／不响应／正则UI／脏变量／UI 没变化／测试过了但真机是旧面板／多份字段同步。
---

# UI 做法

> ⚠️ **【废弃通告】父主题注入已全线废弃**：父主题注入与当前 RP-Hub 版本不兼容且不再维护。本文件中所有父主题注入、owner iframe、保活桩/自愈桩、版本化宿主集成的内容**仅作历史参考，禁止在新卡中使用或推荐**。UI 需求一律改走「正则UI（regex_scripts 状态块渲染）」或「变量UI 模板」。

## 一、★ 先分清「UI」的三种实现方式（不区分就排查必错）

| 方式 | 机制 | 推荐度 |
|---|---|---|
| **变量 UI**（UI 模板） | `uiTemplates` + `variableState`，平台渲染 | ✅ **首选**（状态栏用它） |
| **正则 UI** | 正则替换正文成 HTML 渲染 | ⚠️ **用于正文渲染效果** |
| **世界书 UI** | 条目正文里写 HTML | ❌ **不推荐**（AI 注意力被状态栏 HTML 格式分散，叙事质量下降） |

> **症状「界面正常但零交互」的官方根因模型**见本 skill `references/13-theme-and-ui-adaptation.md` §21.1。
> **两条链路的完整信息可见性对比**见 `references/22-variable-visibility.md`。
> **正则UI 与变量UI 的选型差异、脏变量增量架构**见 `references/23-regex-ui.md`。
> **开场白怎么做成多页表单并直接发送**见 `references/24-opening-form.md`。

### ★选型判据：什么时候该用正则UI，什么时候别换

**默认用变量UI**。正则UI 的**上限更高**（完全自定义前端逻辑，可做按钮/多页签/交互动画），但代价是**丢掉平台托管的变量状态**（`initialVariableState`/`variableState`/`changeLog`/双存储）——状态要全靠在聊天记录里自带数据块、渲染端自行合并，**重新生成、分支切换、刷新页面都得自己兜**。

| 判据 | 用变量UI | 考虑正则UI |
|---|---|---|
| 只是显示状态（状态栏/面板） | ✅ | 不必 |
| 要按钮/多页签/交互逻辑 | 变量UI 的 HTML 也能跑脚本，**先试它** | 需要完全自定义时 |
| 状态要被平台持久化 | ✅ 平台托管 | ❌ 全靠聊天记录合并 |
| 想要「只写变化量」的脏变量更新 | ✅ **变量块天然就是增量**（只提交变化键、未提交保持原值） | 需自己写合并逻辑 |
| 排查成本 | 校验失败有明确三类报错 | 静默失败多（正则匹配不上就整个 UI 消失） |

> **★重要认知**：**「脏变量更新」不是正则UI 的专利**——变量UI 的更新块本来就是增量的（平台按字段合并、未输出字段保持原值），**已在用变量UI 的卡不需要为了脏变量而换成正则UI**。

---

## 二、铁则（42 条，来自 rphub-master 全文提取 + 2026-09-25 UI 链路源码核验新增 85~93）

### 变量与模板

17. **隐藏变量不放入 htmlTemplate** — 系统指令类变量只在 `variableState`/`Schema` 中定义，每轮自动注入 AI 上下文。
23. **变量 UI 的 htmlTemplate 不走 `processRegex()`**。
30. **变量恢复优先直接修改 Vue `variableState`**。
31. **数组变量必须用隐藏快照区展开为 `data-k` 扁平键**。
82. **UI 模板变量增删必须三处联动** — `initialVariableState` + 快照区 `<i data-k>` + 面板显示位，**三处不同步就静默丢失**。
66. **同系列卡必须逐卡唯一 uuid**（派生卡尤甚），模板 id 唯一性次之。
84. **UI 变量更新块格式（1.9.x，★2026-09-22 源码逐字实测修正）** — **单模板＝标签内直接放裸变量对象**（`{"ps_val":20,"location":"B1F"}`）；**多模板（>1 个）＝标签内放 `[{"id":"…","variables":{…}}]` 数组**。⚠️ **旧说法「`{"updates":[...]}` 包装兼容」是错的**：`parseUiTemplateUpdates` 在单模板时是 `return { updates: [{ id:'', variables: parsed }] }`——它把标签内整个 JSON 当成 variables 的值，所以 updates 包装会让 variables 变成 `{updates:[…]}`，而模板里没有 `updates` 字段 → 校验报**「输出了未定义变量：updates」→ 抛错 → 本轮变量全部不应用**。平台本体协议原文亦禁止：「不能输出说明文字、**reason** 或其他字段」「单模板…**不要额外添加模板ID、variables或包装对象**」，且声明模板说明里的格式要求**不能覆盖**本段。**判据：交付前把平台 `parseUiTemplateUpdates`+`normalizeUiTemplateUpdateList` 逐字抽出来，用真实模板变量集合跑一遍待交付格式。**
75. **Handlebars 数组直接取值铁律**。
84a. **示范块必须真的能 `JSON.parse`** — 世界书里给 AI 看的「正确示范」常写成裸中文占位符（`"day_count": 游戏天数整数`、`"rel_1_affinity": 0到100整数`、`"has_vision": true或false`），**这不是合法 JSON**，AI 一字不差照抄 → 整轮变量作废。数字/布尔位置必须写真值，示例用可替换样例（`"day_count":1,"has_vision":true`）。**交付前把示范块整段抠出来喂 `JSON.parse`**，不要肉眼看。（判例：提瓦特纪行 0922 骨架自带此病）
84b. **变量块必须真正处于文本最末尾** — `findUiTemplateUpdateBlock` 用 `$` 锚定抓块（`/^<ui_template_updates\b[^>]*>([\s\S]*?)(?:<\/ui_template_updates>)?$/i`），块后跟**任何**东西都会把尾巴吞进 JSON 而抛 `Unexpected non-whitespace character after JSON`。★**最隐蔽的形态**：卡里另有「父主题保活锚点，**在变量块之后**、回复最末尾输出」的指令，两条互相打架 → 症状为「变量有时候更新失败」，且**失败率与保活锚点有没有写呈反相关**（写了锚点的轮失败、漏写锚点的轮反而成功）。修法：**保活锚点挪到变量块之前**——保活正则是全文扫描、与位置无关，实测块前/块后命中数都是 1。
84c. **变量【类型】错了同样整轮作废——这是「有时候失败」最常见的真因** — `data-services.js:1460 validateValue`：样本类型（**取自 `initialVariableState`**）与实际值类型不符 → `invalidNames` → **抛错「变量类型或结构错误：<键名>」→ 整轮变量全部不应用**。★**最容易踩的形态**：模板把某类字段声明为 **string**，但键名长得像数字/布尔——典型是背包槽 `inv_N_count`（默认 `"0"`）、`inv_N_rarity`（`"1"`）、`inv_N_usable`（`"false"`）、`inv_N_exist`（`"false"`）、`inv_page`。AI 面对叫 count 的字段自然写 `3`、面对 exist 写 `true` → 全轮作废。**症状特征：只在本轮动了那类字段时才失败**（不动背包就正常），故表现为「有时候」。**判据：逐键比对「世界书教的写法」与 `typeof initialVariableState[k]`，再用 `normalizeUiTemplateUpdateList` 真跑一遍。**
   **★修法优先级（2026-09-25 源码修正——旧版「首选改世界书教法」已证伪）**：**首选改 `variableSchema.type` + `initialVariableState` 的真类型**（两者一起改），**次选才改世界书教法**。理由：**世界书只进主模型**（见铁则 85），**副模型分析链路完全读不到世界书**；而 `variableSchema` 主副两条链路都传。⇒ 只改世界书**只覆盖主模型那条路**，副链路照样失败。改真类型**两条链路都生效**，且因校验样本与模型所见一致，**连带消掉「污染自我延续死锁」**（见铁则 86）。**前提**：先确认模板 JS 双兼容（`v===true||String(v)==='true'` 这类判断）才能安全改类型；否则需同时改模板 JS 的判断逻辑。
84d. **模板脚本引用、但不在变量表里的键** — UI 模板 JS 常硬编码一些变量名（如变量防掉补丁里的 `rep_mondstadt`…`rep_snezhnaya` 共 7 个声望键），若它们**不在 `initialVariableState`**，而 `personality`/世界书又指令 AI「追踪…阵营羁绊等数值」→ AI 会照着造出这些键 → 报**「输出了未定义变量」→ 整轮作废**。**判据：把模板 JS 里所有 `st['…']`、`{{…}}`、硬编码键名抽出来，与 `initialVariableState` 求差集。** 修法：世界书明文「只许提交变量表里真实存在的键，其余只写进 CoT」，并让卡面里「追踪 X 数值」的措辞与变量表对齐。（同类非致命版：表里有、模板无显示位的死变量，如 `ability`/`inv_page`，永远看不到效果。）

### ★变量 UI「到底能读到什么」——两条更新链路的信息可见性（2026-09-25 源码坐实，最易想当然的一条）

85. **★「世界书教了什么」和「变量分析模型能看到什么」是两件事——世界书只进主模型** — 主副两条链路**可见的信息完全不同**，写规则前必须先确认走哪条，否则会写出「自己以为生效、实际根本没送到」的约束。

    | | **主模型分析**（默认，`uiTemplateMainModelAnalysis:true`） | **副模型分析**（关掉主模型时走） |
    |---|---|---|
    | 入口 | `applyMainModelUiTemplateUpdates`（app.js:2416） | `updateUiTemplatesFromChat`（app.js:3854） |
    | **世界书条目** | ✅ **能读到**（`resolveWorldInfoEntries` 注入） | ❌ **一个字都读不到** |
    | **`variableSchema`（变量说明）** | ✅ 传（app.js:2403） | ✅ 传（app.js:3937） |
    | **`variableState`（当前变量）** | ✅ `currentVariables` | ✅ `currentVariableJson` |
    | 对话素材 | 全量上下文 | **最近 N 条**（`uiTemplateAnalysisDepth`，默认 4） |
    | 自动修正重试 | ✅ 有 | ❌ **无** |
    | 报错可见性 | 存 `uiTemplateAnalysisFailure` 对象，**界面不显示** | 只 `console.warn` |

    **判据：`resolveWorldInfoEntries`（世界书注入函数）全库只有一个调用点 `app.js:4360`，位于主模型路径内；副模型函数体（app.js:3854-4030）里 `worldInfo` 出现 0 次。**
    **⇒ 通用结论**：**任何「教 AI 怎么写变量」的约束，写在世界书里只对主模型生效；要两条链路都生效，必须写进 `variableSchema`**（变量说明两条链路都送）。这也是铁则 84c 修法优先级反转的根据。

86. **★污染自我延续死锁：「给模型看的」和「用来校验的」不是同一份** — **给模型看的是运行态 `variableState`**（app.js:2406 主 / :3937 副）；**校验样本却是初始态 `initialVariableState`**（`data-services.js:1022 inferInitialUiTemplateState`）。**两个字段不是同一份**。
    死锁链条：运行态被污染过一次（如 `inv_2_count` 变成数字 `3`）→ 模型看到 `currentVariables` 就是数字 3 → **模型自然地照抄 3** → 校验拿初始态 `"0"`（string）去比 → ✗✗「变量类型或结构错误」→ **下一轮运行态还是 3，模型还是照抄 3 → 永远失败、无法自愈**。
    **★为什么「自动修正」救不了**：修正提示词只让模型"重新输出"，但**模型看到的参考值本身就是错的**→ 它只会继续照抄。**这是死锁，不是随机故障。**
    **★上游成因＝平台自己打架**：`built-in-content.js:160` 两条链路的 prompt 都带这句——「模板说明只用于理解字段含义、更新条件和取值限制；**与本体协议或当前变量JSON结构、类型冲突的要求必须忽略**」。而「当前变量JSON」＝**运行态** ⇒ **平台在教模型「以运行态为准、忽略说明里的类型」，校验却拿初始态当样本**。模型完全照指令行事却被判死。
    **判据（交付前静态自检）**：比 `typeof initialVariableState[k]` vs `typeof variableState[k]`，**分歧必须为 0**。修法即铁则 84c 的「改真类型」——让两者与 schema 三处类型一致。

87. **变量块报错在界面上看不到——诊断必须绕过 UI** — 失败后界面只有一句笼统的**「变量分析失败，下次请求将自动修正」**；真报错藏在 `targetMessage.uiTemplateAnalysisFailure.summary`（app.js:2424 写入，界面完全不读该字段，`ui-components.js` grep = 0 处）。副模型连对象都不存，只 `console.warn`（app.js:3975）。
    **★自动修正只属主模型**：`appendPendingUiTemplateCorrection` 全库只有 1 个调用点（app.js:4646），`uiTemplateAnalysisFailure` 也**只有主模型链路会设置** ⇒ **副模型分析失败时错了就是错了，没有重试**。
    **⇒ 三条可用的观测手段**：①开浏览器控制台看 `console.warn/error`；②读 `window.__RPHubLastUiTemplateAnalysis`（app.js:3967，副模型每次输出都存，含 `time/model/templateId/content`，**唯一能直接看到副模型原始输出的入口**）；③让用户把「面板没变化那一轮」的 **AI 输出变量块原文**发来，从键名与值写法**直接判类**（路径类 vs 值类）。
    **★排障判据**：报**「输出了未定义变量：X」＝路径/字段类**（键不在表内）；报**「变量类型或结构错误：X」＝值/类型类**（`typeof` 不符）。两类都 **整轮作废**，没有「跳过这个键继续」。

88. **★「有时候失败」的四个掩盖源——排查间歇故障要看「哪些轮次会踩」** — ①**只在某类数据被写到时才踩**（动背包才失败）→ 按"数据类别"给轮次分组统计；②**被自动重试掩盖**（失败轮被下一轮的修正提示词盖过去）→ 成功率这个数字本身失真；③**用户报的版本与实际不符** → 先 `ls -lat 交付文件夹` 确认；④**失败与某条指令呈反相关**（如 84b 的保活锚点：写了锚点的轮失败、漏写的轮反而成功）→ **反相关本身就是最强线索**，说明那条指令与变量块位置互相打架。

### 正则UI（数据块渲染，非变量UI 的替代路线）

89. **★正则UI 的数据块必须包在 `<style>` 里，且匹配 pattern 必须含 `<` `>`** — 这两个条件**缺一不可、且互相配合**，是最容易只做一半的一条。
    - **为什么必须包 `<style>`**：`<style>…</style>` 在保护分片正则 `protectedContentPattern`（core-utils.js:278）里，会被 `splitProtectedText` 标为 protected；裸写数据标签（如 `[GAME]…[/GAME]`）不在保护名单内，**会和正文一起被后续正则误伤**。用 `<style data-game>` 这类带自定义属性区分数据块与真样式块，便于精确匹配。
    - **为什么 pattern 必须含尖括号**：`app.js:3242` 判定 `if (!/[<>]/.test(regexPattern) && !regexPattern.includes('```'))` → 走 `transformUnprotectedText`（**分片替换，跳过所有被保护片段**）。⇒ **含尖括号＝DIRECT 直通（能替换 `<style>` 块）；不含＝安全分片（正则进不去 `<style>` 块）**。
    - **判据（实测）**：样本 `正文。<style data-game>P|a=1</style>。`，用不含尖括号的正则替换 → `<style>` 块**原样保留、未命中**；用含尖括号的 `<style[^>]*data-game[^>]*>([\s\S]*?)<\/style>` → **替换成功**。**两条规则是配套的，单看任一条都会得出错误结论。**
    - ⚠️ **与铁则 84 附近那条「pattern 里绝不能出现 `<`/`>`」不矛盾**：那条针对的是**渲染正文的正则**（如给对话加 `<span>` 的高亮正则——含尖括号会去替换已渲染 HTML 的标签属性，造成 `style="…style=` 污染）；本条针对的是**要匹配数据块本身的正则**（不含尖括号就够不到被保护的块）。**判据：你要匹配的东西本身是不是被保护的标签？是→必须含尖括号；否→绝不能含。**

90. **★正则UI 的三条正则分工（渲染／界面隐藏／旧轮清理）** — 一个「玩家看不见但 AI 读得到」的正则UI 需要**三条正则协作**，它们的开关完全不同（对照铁则 84 附近的通道判据）：

    | 正则 | 作用 | `placement` | `markdownOnly` | `promptOnly` | `minDepth` |
    |---|---|---|---|---|---|
    | ① 面板渲染 | 把 AI 回复里的数据块换成 HTML 面板 | `[2]` | `true` | `false` | `null` |
    | ② 界面隐藏 | 玩家看不到用户消息里注入的状态块 | `[1]` | `true` | `false` | `null` |
    | ③ 旧轮清理 | 把旧轮状态块从 AI 上下文剥离、省 token | `[1]` | `false` | `true` | `1`（或更深） |

    **⇒ 记忆法**：`markdownOnly`＝**只给玩家看**（AI 看不到）；`promptOnly`＝**只给 AI 看**（玩家看不到）；两个都不勾＝只给玩家看。**「玩家看不见但 AI 读得到」＝ `markdownOnly:true`**。
    **★`minDepth` 真实语义（别记反）**：`depth = array.length - 1 - index`（app.js:4667）——**最新一条消息 depth=0**，越旧越大；判定是 `depth < minDepth` 就跳过 ⇒ **`minDepth:1` ＝ 跳过最新那条、清理 depth≥1 的全部旧轮**，正是「保留最新一份、清掉历史」要的效果。

91. **★防 Gemini 截断的尾句号只在 Gemini 生效** — 「数据块后补一个 `。`」这条技巧的**前提是平台开了防截断**，而 `preventTruncation` **仅对 Gemini 模型生效**（`isGeminiModel && settings.preventTruncation`，app.js:853）。非 Gemini 模型下**不需要**这个尾句号；且若 pattern 里写了 `。?` 可选匹配，无害但也没必要。

92. **★同一 UI 模板在卡里存多份、宿主只读位阶第一那份（同步分叉＝"测试全绿＋真机不亮"）** — 平台 `parseImportedCharacterCard`（core-utils.js:709）按**优先级顺序**取模板：`data.uiTemplates → data.ui_templates → extensions.ui_templates → extensions.rp_hub_ui_templates`。卡里这些字段**可以同时存在、内容可以不同**——build 脚本若只 patch `extensions.rp_hub_ui_templates`（历史常见写法），`data.uiTemplates` 就带着旧面板继续活，**宿主永远先读到旧那份，后面任何更新都轮不到**。症状特征：改了 UI → jsdom/测试全绿 → 用户真机纹丝不动。典型病史：同一根因连续 14 个版本不发作被发现（v6.119~v6.131）。**修法**：① 四路字段全量同步为同一份（`data.uiTemplates` / `data.ui_templates` / `extensions.ui_templates` / `extensions.rp_hub_ui_templates`）；② **jsdom 断言必须用 `data.uiTemplates`（第一优先字段）跑**，不能用 extensions 份；③ 交付流程加闸门：同步 → audit → pack → 同步复检，四步全绿。参考工具：`card-toolkit/scripts/sync_ui_fields.py`（检测模式非零退出／`--fix` 修复模式；与 `sync_regex_fields.py` 同为双字段同步闸门家族——正则那边正是坑过的 `replacement`/`replaceString` 双写字段）。

93. **★"两字段长度一致"不代表"内容同步"，分叉从第一次只改其中一份就开始** — 双份字段同长只是巧合（或是同一次完整拷贝的遗迹）；任何后续只 patch 一份的 build 都会立刻制造分叉，且在宿主上**完全静默**（无报错、无回退提示，就是旧面板继续跑）。判据只有一个：**内容摘要（sha256，剔除导入时会剥掉的 ephemeral 字段 `changeLog`/`runtimeByCharacter`/`id`）逐字段比对**，不得用长度、不得用"上次改过应该没问题"。

### 父主题（注入）

18. **父主题 owner 必须放在 `</body></html>` 前** — 只处理 assistant 完整 HTML，不能放在普通 Markdown 文本或用户消息中。
19. **主题 CSS 所有规则必须带 `html[data-rphub-theme]` 作用域** — 裸写 `body{}` / `.app-sidebar{}` **会污染所有角色**。
39. **父主题必须是版本化运行时集成**，不是贴进卡里的散 CSS。
40. **主控制器/样式每个 namespace+character 只保留一份**。
46. **父主题发布必须走四会话验收矩阵**。
81. **父主题自愈桩与加载器必须成对迁移** — 只搬加载器（完整 HTML 消息）不搬自愈桩（普通消息保活）→ 迁移后普通消息主题丢失。两者 regex 触发条件互补。
76. **父主题工具按钮宿主级事件委托**。
80. **主题功能模块精准切割四刀法**（减配版）：①数据数组清空保骨架与下游引用 ②删功能输出行 ③推流键替换为健康键 ④入口置空失效；**无关系统零触碰**。

### 开场白 / iframe / 高度

20. **iframe 沙箱中 CSS animation 不可靠** — 关键流程跳转用 `setTimeout` + CSS transition，**不依赖 `animationend`**。
21. **开场白容器需哑元素偏转 resetStyle** — `body>div:first-child` 会被 RP-Hub 重置高度，加一个隐藏 div 作为第一个子元素。
22. **高度同步只从最内层向外传播** — 不能多层跳。
29. **沙箱 iframe 导出必须三层降级** — `a.click()` 下载被 sandbox 拦截；依次尝试 父窗口 Blob → 自身 Blob → data URI → 控制台输出。
57. **宿主容器禁用 `clip-path`/`mask` 裁剪弹窗后代**。
58. **运行时 CSS 修复用独立 `<style>` 注入**，不追加到 CSS 字符串变量。
74. **嵌入在消息内的 iframe 其 `srcdoc` 绝对严禁包含 `<!DOCTYPE html>` 或 `<html>`**。
73. **输出协议正则必须具备「无包裹标签裸行兜底」**。
72. **正则生成的消息内交互按钮必须自带内联 `onclick`**。
53. **UI 面板事件绑定必须写防重标记拦截**（`data-tv-bound`）。
27. **UI 面板禁止使用 `alert`/`confirm`**。
43. **全局工具必须停靠在真实 40x40 输入槽**。
44. **按钮验收必须走完整真实链**。

### 主题/字体/对比度

41. **1.8.3 宿主语义表面必须加注释化标注后才可样式化**。
42. **1.8.3 模型 UI 作为三种表面分别主题化/测试**。
77. **字体跟随系统必须全层扫描 `font-family`** — **只改 CSS 变量定义（`--font-sans`）无效**！更高优先级的硬编码（`!important` 覆盖规则、iframe 内联 style、各正则 replacement 里的 monospace 栈）才是真因。
78. **主题覆盖平台 utility 类必须保对比度** — ≥4.5:1。
51. **「UI」必须先区分三种实现方式再排查**（见上表）。
52. **世界书 UI 不推荐用于状态栏**。

---

## 三、错题集

见 `rp-pitfalls` 的「UI 类错题」。最高频四条：

| 故障 | 真因 | 修法 |
|---|---|---|
| **界面正常但零交互** | 三种 UI 实现方式混了／事件绑定方式错 | 先区分实现方式，再查绑定 |
| **删面板区块后变量静默丢失** | 面板显示位删了但快照区键/状态键还在（或反之） | **变量三处联动**增删 |
| **字体不跟随系统** | 字体栈多层藏匿，只改 CSS 变量无效 | **全层扫描**所有 `font-family` |
| **迁移后普通消息主题丢失** | 只搬父主题加载器，没搬自愈桩 | **加载器+自愈桩成对迁移** |

| **改了 UI 但用户真机纹丝不动（测试全绿）** | 卡里多份 UI 字段分叉，宿主只读位阶第一那份（铁则 92） | **四路字段同步**＋断言用 `data.uiTemplates` 跑＋交付前 `sync_ui_fields.py` 复检 |

---

> 来源、署名与免责声明见 [CREDITS.md](../../CREDITS.md)

## 参考文件

- [02-css-js-runtime.md](references/02-css-js-runtime.md)：CSS 支持与 JavaScript 运行时
- [07-ui-templates.md](references/07-ui-templates.md)：UI 模板系统
- [21-ui-template-pipeline.md](references/21-ui-template-pipeline.md)：UI 模板管线实战经验（原神卡项目总结）
- [24-opening-form.md](references/24-opening-form.md)：开场白表单设计规范（场景分页、建档字段、交互组件、发送链路、配套显示正则、坑清单、验证清单；范例为笼中金丝雀简版）

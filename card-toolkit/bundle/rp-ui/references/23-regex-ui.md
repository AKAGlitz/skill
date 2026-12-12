# 正则UI：数据块渲染路线（源码核验 · 2026-09-25）

> 本文讲**不用变量UI（uiTemplates）**、改用正则把 AI 输出的数据块渲染成 HTML 面板这条路线的机制与判据。
> 全部结论基于 RP-Hub 1.9.7 源码核验 + 平台真函数实测。
> **★本文只写机制，不写配色**——配色是每张卡自己的设计决策，本 skill 不预设任何色值。

---

## 〇、先判断：你该不该换成正则UI

**默认别换。** 先读这张表：

| 判据 | 变量UI（uiTemplates） | 正则UI |
|---|---|---|
| 只是显示状态（状态栏/面板） | ✅ **首选** | 不必换 |
| 要按钮/多页签/交互逻辑 | 变量UI 的 HTML **也能跑脚本**，先试它 | 需要完全自定义前端时 |
| **状态是否被平台持久化** | ✅ 平台托管 `initialVariableState`/`variableState`/`changeLog` | ❌ **全靠聊天记录自带数据块、渲染端自行合并** |
| 重新生成 / 分支切换 | 平台自动处理 | **要自己兜**（数据必须跟着聊天记录走） |
| **脏变量更新（只写变化量）** | ✅ **变量块天然就是增量**（平台按字段合并、未输出字段保持原值） | 需自写合并逻辑 |
| 失败可诊断性 | 有明确三类报错（路径/类型/格式） | **静默失败多**（正则匹配不上 → UI 整个消失） |
| 变量校验 | 三重校验（格式/类型/表内），任一不过整轮作废 | **无校验**（正则匹配到就能渲染） |

### ★两条重要认知

1. **「脏变量更新」不是正则UI 的专利** — 变量UI 的更新块本来就是增量的。**已经在用变量UI 的卡，不需要为了脏变量而换成正则UI。**
2. **正则UI 解决不了变量UI 的校验失败问题** — 如果你的痛点是「变量块报类型错误」，换渲染方式毫无帮助（那是校验层的事）；**换过去反而丢掉平台的校验与持久化。**

**⇒ 只有当你需要「完全自定义的前端交互」时才值得换，且要接受自己管状态。**

---

## 一、核心机制：`<style>` 包裹 + pattern 必须含尖括号

**这两个条件缺一不可、且互相配合。** 单看任一条都会得出错误结论。

### 1. 为什么数据块必须包在 `<style>` 里

平台有一个**保护分片**机制（`core-utils.js:278`）：

```javascript
const protectedContentPattern = /(<!DOCTYPE html>[\s\S]*?<\/html>|<html\b[^>]*>[\s\S]*?<\/html>|<script\b[^>]*>[\s\S]*?<\/script>|<style\b[^>]*>[\s\S]*?<\/style>|…|<ui_template_updates\b[^>]*>[\s\S]*?(?:<\/ui_template_updates>|$)|<!--[\s\S]*?(?:-->|$)|```[\s\S]*?```|`[^`]+`|<\/?[a-zA-Z][\w:-]*(?:[^"'<>]|"[^"]*"|'[^']*')*>)/gi;
```

`splitProtectedText` 把文本切成 `{text, protected}` 片段。**`<style>…</style>` 整块被标为 protected。**

⇒ **裸写数据标签（如 `[GAME]…[/GAME]`、`@@DATA…@@`）不在保护名单内，会和正文一起被后续正则误伤。**

**建议用带自定义属性的 `<style>`**，与真正的样式块区分、便于精确匹配：

```
<style data-game>P|name=白允|feel=+2</style>
<style data-state>…状态快照…</style>
<style data-dice>…骰包…</style>
```

### 2. 为什么匹配 pattern 必须含 `<` 或 `>`

`app.js:3242` 的分支判定：

```javascript
if (!/[<>]/.test(regexPattern) && !regexPattern.includes('```')) {
    // → transformUnprotectedText：分片替换，跳过所有 protected 片段
} else {
    // → DIRECT 直通：直接 result.replace(re, replacement)
}
```

**⇒ 含尖括号 = DIRECT 直通（够得到 `<style>` 块）；不含 = 安全分片（正则进不去 `<style>` 块）。**

### 3. 实测对照（决定性）

样本：`"正文叙述内容。\n<style data-game>\nP|name=白允|feel=+2\n</style>\n。"`

分片结果：

```
[0] protected=false  "正文叙述内容。\n"
[1] protected=true   "<style data-game>\nP|name=白允|feel=+2\n</style>"
[2] protected=false  "\n。"
```

| 用的 pattern | 走哪条路 | 结果 |
|---|---|---|
| `([^"\n]+)`（不含尖括号） | transformUnprotectedText | `<style>` 块**原样保留、未命中**；只有块外的正文被改 |
| `<style[^>]*data-game[^>]*>\s*([\s\S]*?)\s*<\/style>` | DIRECT | **替换成功**，整块变成面板 HTML |

**⇒ 结论：要匹配被保护的标签，pattern 必须含尖括号。**

### 4. ⚠️ 与「pattern 里绝不能出现尖括号」不矛盾

skill 里另有一条相反的规定，**两者针对的对象不同**：

| 场景 | 该怎么做 | 原因 |
|---|---|---|
| **渲染正文**的正则（如给对话加 `<span>` 高亮） | ❌ **绝不能含尖括号** | 含了会去替换**已渲染 HTML 的标签属性** → 造成 `style="…style=` 嵌套污染、误伤前面正则写下的属性 |
| **匹配数据块本身**的正则 | ✅ **必须含尖括号** | 不含就够不到被 `protectedContentPattern` 保护的块 |

**★一句话判据：你要匹配的东西本身是不是被保护的标签？**
**是 → 必须含尖括号（走 DIRECT）。否 → 绝不能含（走安全分片）。**

---

## 二、三条正则分工（渲染 / 界面隐藏 / 旧轮清理）

一个「玩家看不见但 AI 读得到」的正则UI 需要**三条正则协作**，开关完全不同：

| # | 名称 | 作用 | `placement` | `markdownOnly` | `promptOnly` | `minDepth` |
|---|---|---|---|---|---|---|
| ① | 面板渲染 | AI 回复里的数据块 → HTML 面板 | `[2]` | `true` | `false` | `null` |
| ② | 界面隐藏 | 玩家看不到用户消息里注入的状态块 | `[1]` | `true` | `false` | `null` |
| ③ | 旧轮清理 | 旧轮状态块从 AI 上下文剥离、省 token | `[1]` | `false` | `true` | `1`（或更深） |

### 开关语义（`app.js:3206-3208`）

```javascript
const userOnly = script.markdownOnly || (!script.markdownOnly && !script.promptOnly);
if (isDisplay && script.promptOnly) return;   // 显示模式下跳过「仅AI可见」的正则
if (isPrompt  && userOnly) return;            // 发给AI前跳过「仅用户可见」的正则
```

| `markdownOnly` | `promptOnly` | 效果 |
|---|---|---|
| `true` | `false` | **只给玩家看**（AI 看不到） |
| `false` | `true` | **只给 AI 看**（玩家看不到） |
| `false` | `false` | 同第一行——**两个都不勾 = 只给玩家看** |
| `true` | `true` | 都不生效 |

**⇒ 「玩家看不见但 AI 读得到」= `markdownOnly: true`。**（这是 `userOnly` 表达式的含义：`markdownOnly` 为真就归入 userOnly，发送时被跳过。）

### `placement` 语义

| 值 | 含义 |
|---|---|
| `[1]` | 只作用于**用户**消息 |
| `[2]` | 只作用于 **AI** 消息 |
| `[1,2]` | 两者都作用（placement 未定义时默认此值，兼容旧数据） |

### ★`minDepth` 真实语义（别记反）

`app.js:4667`：`depth = array.length - 1 - index`

**最新一条消息 depth = 0，越旧越大。** 判定是 `depth < minDepth` 就 `return`（跳过）：

| `minDepth` | 实际效果 |
|---|---|
| `1` | **跳过 depth=0（最新那条）、清理 depth≥1 的全部旧轮** ← **「保留最新一份、清掉历史」要的就是这个** |
| `4` | 只清理第 5 轮及更早的 |
| `null` | 不按深度过滤 |

**⇒ 要「只留最新一份」用 `minDepth: 1`，不是 `minDepth: 0`。**

---

## 三、状态来源：数据跟着聊天记录走

### 三条不变量

```
用户发消息时 → 前端把完整状态注入用户消息（<style data-state>）
AI 回复时    → 只输出本轮变化量（<style data-game>）
前端渲染时   → 读两边数据合并出最新状态
```

### 为什么不需要 IndexedDB

**每轮用户消息里都有完整状态快照**，真相源始终是聊天记录本身：

| 场景 | 为什么自动正确 |
|---|---|
| 重新生成 | 用户消息里的状态快照没变，AI 新回复的增量重新合并 |
| 分支切换 | 平台把聊天记录整个换成那个分支的，快照自然跟着换 |
| 刷新页面 | 重新渲染 → 重新读取 → 重新合并 |

**⇒ 数据跟着聊天记录走，不需要额外持久化存储。** 这也正是它相对变量UI 的**代价**所在——状态所有权从平台转移到了聊天记录，你必须保证**每一轮用户消息都带完整快照**，否则一旦某轮缺失就断链。

### 分层输出策略（省 token）

| 层 | 行 | 何时输出 |
|---|---|---|
| **每轮必须** | 在场角色变化 / 玩家数值 / 本轮事件摘要 / 时间地点快照 | 每轮 |
| **按需** | NPC 详情 / 商店 / 装备 / 换装 | 仅首次出场或状态显著变化时 |

---

## 四、防截断：尾句号（★仅 Gemini 生效）

**这条技巧有前提，别当通则。**

```javascript
// app.js:852-853
const isGeminiModel        = computed(() => /gemini/i.test(String(settings.model || '')));
const isTruncationEnabled  = computed(() => isGeminiModel.value && settings.preventTruncation);
```

**⇒ `preventTruncation` 只对 Gemini 模型生效。** 抗截断时在数据块后补一个 `。` 作为合法结束标点；pattern 里写 `。?` 可选匹配把它吃掉。

**非 Gemini 模型下不需要这个尾句号。**（pattern 里留着 `。?` 无害，但不要以为它在起防截断作用。）

---

## 五、两条容易误信的「外部说法」（核验结论）

社区文档常引两条，**核验后是半对半错**，照抄会踩坑：

| 外部说法 | 核验结论 |
|---|---|
| 「`pattern` 必须包含 `<` 和 `>`，否则 `<style>` 块会被保护、正则进不去」 | ✅ **成立**（实测见上文第 3 节） |
| 「平台用 `stripVectorMemoryCode` 函数剥离 `<style>` 块内容、防向量记忆污染」 | ❌ **该函数在源码里不存在**（全库 grep = 0）。真实的文本清理是 `filterBlockedStyleText`（**文风过滤**，删的是「不容置疑/微微泛/极其/一抹/指尖发白」等**固定句式黑名单**，与标签无关）。**`<style>` 确实在保护分片内**，所以"不被误伤"的结论方向对，但**机制名是编的** |

**★通用纪律：外来资料要连函数名一起核。** 把声称的函数名拿去源码 grep，不存在就直接判为不可信，再重新推导机制。

---

## 六、iframe 触发的真实条件

**产物必须是「可执行 HTML 文档」，不是普通 HTML 片段。**

`runtime-services.js:46`（`contentUsesHtmlFrame` 主判定）：

```javascript
usesFrame = /(<!doctype html>|<html\b[^>]*>|^\s*<(style|script)\b)/i.test(trimmed);
```

**⇒ 文本（trim 后）以以下之一开头才会被包进 iframe：**
- `<!DOCTYPE html>`
- `<html …>`
- **行首的 `<style>` 或 `<script>`**

**⚠️ 常见误解：「外层 div 的 class 必须包含 `panel` 字样」**——这条**不是主判定**。真实情况是有三条并行通道：

| 通道 | 位置 | 条件 |
|---|---|---|
| ① **主判定** | runtime-services.js:46 | 开头是 `<!DOCTYPE html>` / `<html>` / 行首 `<style>`/`<script>` |
| ② 转义 HTML 段落 | :79-90 | `<p>` 里是转义过的 HTML，且以 `div/span/style/script/table/img` 等开头 |
| ③ `replaceScriptedPanels` | :92-100 | `div[class*="panel"]`（也含 `div[style*="position"]`、`div[style*="background"]`）**且内部有 `<script>`** |

**⇒ 只写 `class="game-panel"` 而开头不是 `<style>`/`<script>`/`<!DOCTYPE html>`，走不到通道①；通道③还要求 div 内含 `<script>`。最稳的写法是让产物以 `<!DOCTYPE html>` 或行首 `<style>` 开头。**

---

## 七、检查清单（正则UI 交付前）

- [ ] 数据块用 `<style data-xxx>` 包裹（**不是裸标签**）
- [ ] 渲染正则的 pattern **含 `<` `>`**（走 DIRECT 才能匹配到被保护的块）
- [ ] 渲染正文的正则 pattern **不含 `<` `>`**（避免污染已渲染 HTML 属性）
- [ ] 三条正则的 `placement` / `markdownOnly` / `promptOnly` 按上表配好
- [ ] 旧轮清理用 `minDepth: 1`（**不是 0**）
- [ ] 产物以 `<!DOCTYPE html>` 或行首 `<style>` 开头（否则不包 iframe、脚本不执行）
- [ ] **每一轮用户消息都带完整状态快照**（否则断链，合并会丢状态）
- [ ] 若用「尾句号防截断」——确认当前模型是 Gemini
- [ ] **没有硬编码任何配色**——色值从本卡自己的视觉基调取

---

## 八、UI 叫号法：目录 + 稳定 id + 单一发送函数

交互面板不要把「显示的文字」和「发送的文字」各写一份。做法：

1. 面板维护一份目录（catalog）：角色、地点、姿态、玩法各一组，每项 `{id,label,...}`。
2. 渲染时只从目录取 `label`，每个 chip 带 `data-id`。
3. 发送时用 `labelOf(group,id)` 从同一份目录取原文，不手拼字符串。

这样新增/改名只改目录一处，显示与发送不会漂移；模型也不负责拼 UI。

配套的三条实战判据：
- **普通消息里的 `<iframe>` 会被 DOMPurify 过滤**：消息内交互面板用纯行内 HTML + `onclick`；只有整段 HTML 文档（如开场白）才走 iframe。
- **令牌会被更早的对白正则吃掉**：例如 `『任务抽取中……！』` 会先被双角引号规则匹配；要么给对白正则加负向前瞻，要么把面板正则放到对白正则之后。
- **面板内文用 `textContent` / `data-*`，不要用 `innerHTML` 拼中文**：避免引号转义和开场白的 CJK 审计。

---

> 本文行号基于 RP-Hub **1.9.7**；换版本以源码为准（仓库见 [CREDITS.md](../../../CREDITS.md)）。
> **本 skill 不提供配色方案、不预设色值。**

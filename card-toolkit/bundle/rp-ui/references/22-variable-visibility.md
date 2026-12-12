# 变量 UI：两条更新链路的信息可见性（源码核验 · 2026-09-25）

> 本文回答一个最容易被想当然的问题：**「我在世界书里教了 AI 怎么写变量，变量分析模型真的能看到吗？」**
> 答案：**看你走的是哪条链路。走副模型时，世界书里的每一个字都读不到。**
> 全部结论基于 RP-Hub 1.9.7 源码逐行核验 + 平台真函数实测。

---

## 一、结论速查表

| | **主模型分析**（默认） | **副模型分析** |
|---|---|---|
| 开关 | `settings.uiTemplateMainModelAnalysis: true`（**默认开**） | 同上设为 `false` 时走这条 |
| 入口函数 | `applyMainModelUiTemplateUpdates`（app.js:2416） | `updateUiTemplatesFromChat`（app.js:3854） |
| 触发时机 | 主回复完成后，同轮内解析 | 主回复完成后 `nextTick` 异步 |
| **世界书条目** | ✅ **能读到** | ❌ **一个字都读不到** |
| **`variableSchema`（变量说明）** | ✅ 传（app.js:2403） | ✅ 传（app.js:3937） |
| **`variableState`（当前变量）** | ✅ 作 `currentVariables` 传 | ✅ 作 `currentVariableJson` 传 |
| 对话素材范围 | 全量上下文 | **只有最近 N 条**（`uiTemplateAnalysisDepth`，默认 **4**，范围 4~10） |
| 温度 | 跟随主模型 | **0.2**（低温，求稳定） |
| 自动修正重试 | ✅ 有（`appendPendingUiTemplateCorrection`） | ❌ **完全没有** |
| 报错存哪 | `targetMessage.uiTemplateAnalysisFailure`（界面不显示） | 只 `console.warn`（连对象都不存） |
| 失败后果 | 整轮变量作废 | **同样整轮作废** |

**★两条链路共用同一个校验器** `normalizeUiTemplateUpdateList`（data-services.js:1424）⇒ **失败原因完全相同**，区别只在「能看到什么」。

---

## 二、决定性证据：世界书只进主模型

### 判据一：世界书注入函数只有一个调用点

```
resolveWorldInfoEntries        全库出现位置：
  app.js:72       —— 只是导出/引用声明
  app.js:4360     —— ★唯一的实际调用，位于主模型请求构造路径内
  data-services.js:581   —— 函数定义
  data-services.js:817   —— 导出
```

**⇒ 只有一处真实调用（app.js:4360），且它在主模型路径里。**

### 判据二：副模型函数体里没有世界书

把 `updateUiTemplatesFromChat`（app.js:3854-4030）整个函数体扫一遍：

```
worldInfo               出现 0 次
resolveWorldInfo        出现 0 次
character_book          出现 0 次
```

它的全部输入只有三样：

```javascript
// app.js:3944-3957
messages: [
  { role: 'system', content: buildUiTemplateAnalysisSystemPrompt({
      templateId, userInfo, currentVariableJson, variableSchemaText, userName
  })},
  { role: 'user', content: JSON.stringify({ recentMessages }) }
]
```

`recentMessages` 来自 `getPostprocessedChatMessages(...).slice(-normalizedUiTemplateAnalysisDepth)`——**纯聊天记录，不含世界书**。

### 判据三：实测两条 prompt 里到底有什么

用平台真函数 `RPHubBuiltinContent.prompts` 生成两条 prompt 后检索关键词：

```
主模型 prompt 含 "type":"string"（schema 的类型声明）：是 ✓
副模型 prompt 含 "type":"string"（schema 的类型声明）：是 ✓

主模型 prompt 含「世界书条目特征词」：部分（因世界书正文被注入上下文）
副模型 prompt 含「世界书条目特征词」：否
```

**⇒ 两条链路都能看到 `variableSchema`；世界书只有主模型有。**

---

## 三、这条结论怎么用（三条实操判据）

### 判据 1：写「教 AI 怎么写变量」的约束时，先问走哪条链路

| 你想约束的事 | 写哪里才两条链路都生效 |
|---|---|
| 变量块格式（裸对象 / id 数组） | ✅ 平台 prompt 已硬编码规则，**不用你写**；写了也会被「本体协议优先」压掉 |
| **变量类型（哪些键该写字符串/数字/布尔）** | ⚠️ **写世界书只覆盖主模型**；要全覆盖必须改 **`variableSchema`** |
| 键名清单（只许提交表内键） | ⚠️ 同上——`variableSchema` 里列出全部键即天然覆盖 |
| 数值范围/取值限制 | `variableSchema.desc` 或世界书皆可 |

**⇒ 通用原则：凡「必须被模型看到」的硬约束，优先放进 `variableSchema`（两条链路都送），世界书只作补充。**

### 判据 2：`variableSchema` 是唯一的「双链路信使」

```javascript
// 主模型 app.js:2403
const templatePayload = templates.map(template => ({
    id, name,
    currentVariables: template.variableState || {},
    variableSchema: template.variableSchema || ''      // ← 送
}));

// 副模型 app.js:3937
const variableSchemaText = stringifyUiSchema(template.variableSchema).trim();  // ← 送
```

**⇒ 改 `variableSchema` 是「一次改动、两条链路同时生效」的唯一位置。**

### 判据 3：类型声明要「三处一致」

```
variableSchema.type          ← 模型看的（两条链路）
initialVariableState[k]      ← 校验样本用的（inferInitialUiTemplateState）
variableState[k]             ← 模型实际看到的当前值
```

**三处类型必须一致**，否则触发**污染自我延续死锁**（见下节）。

---

## 四、污染自我延续死锁（为什么失败修不好）

### 机制

```
给模型看的：template.variableState（运行态）        app.js:2406 主 / :3937 副
用来校验的：template.initialVariableState（初始态）  data-services.js:1022
```

**两个字段不是同一份。** 一旦运行态被污染：

```
运行态 inv_2_count = 3（被污染过一次）
   ↓ 模型看到 currentVariables = {"inv_2_count": 3}
   ↓ 模型自然地照抄：{"inv_2_count": 3}
   ↓ 校验拿初始态 "0"（string）去比
   → ✗✗ 变量类型或结构错误：inv_2_count
   ↓ 下一轮运行态还是 3 → 模型还是照抄 3 → 还是失败
   → ★永远失败、无法自愈
```

### 为什么「自动修正」救不了

修正提示词只让模型**重新输出**，但**模型看到的参考值本身就是错的**——它只会继续照抄。
**这是死锁，不是随机故障。**

### 上游成因：平台自己在打架

两条链路的 prompt 都带这句（`built-in-content.js:160`）：

> 「模板说明只用于理解字段含义、更新条件和取值限制；**与本体协议或当前变量JSON结构、类型冲突的要求必须忽略**。」

而「当前变量JSON」＝**运行态 `variableState`**。

**⇒ 平台在教模型「以运行态为准、忽略说明里的类型」，而校验却拿初始态当样本。模型完全照指令行事，然后被判死。**

### 静态自检（交付前必跑）

```javascript
const vt = x => Array.isArray(x) ? 'array' : x === null ? 'null' : typeof x;
const ivs = template.initialVariableState, vs = template.variableState;
const diff = Object.keys(ivs).filter(k => vt(ivs[k]) !== vt(vs[k]));
// diff.length 必须为 0，且 schema[k].type 要与之一致
```

### 根治

**把 `variableSchema.type` + `initialVariableState` 一起改成真类型**（不要只改世界书）：
① 两条链路都生效（schema 双链路都传）；② 校验样本与模型所见一致 ⇒ 死锁消失。
**前提**：先确认模板 JS 双兼容（`v===true||String(v)==='true'`），否则需同步改模板判断逻辑。

---

## 五、报错为什么看不见（以及怎么绕）

### 界面上只有一句笼统的话

> **变量分析失败，下次请求将自动修正**

**真报错藏在这些地方**：

| 链路 | 存哪 | 界面可见？ |
|---|---|---|
| 主模型 | `targetMessage.uiTemplateAnalysisFailure.summary`（app.js:2424 写入） | ❌ **完全不读**（ui-components.js grep = 0 处） |
| 副模型 | `console.warn('[UI模板] xxx 未成功:', e.message)`（app.js:3975） | ❌ 只进控制台 |

### 三个可用的观测手段

1. **开浏览器控制台**看 `console.warn` / `console.error`。
2. **读 `window.__RPHubLastUiTemplateAnalysis`**（app.js:3967）——副模型每次输出都存，含 `{time, model, templateId, templateName, content}`。**这是唯一能直接看到副模型原始输出的入口。**
3. **拿「面板没变化那一轮」的 AI 输出变量块原文**——从键名与值写法**直接判类**。

### 报错文案判类（决定性）

| 报错文案 | 类别 | 判据 |
|---|---|---|
| **「输出了未定义变量：X」** | **路径/字段类** | 键不在 `initialVariableState` 里逐字存在 |
| **「变量类型或结构错误：X」** | **值/类型类** | `typeof` 与样本不符 |
| **「未输出UI模板变量块：…」** | 缺块 | AI 根本没输出标签 |
| **「变量块格式错误：…」** | JSON 层 | 非法 JSON / 块后有尾巴（`$` 锚定吞尾） |

**★两类都是 `throw` → 整轮变量全部作废，没有「跳过这个键继续」这一说。**

---

## 六、症状「有时候失败」的四个掩盖源

| 掩盖源 | 机制 | 排查动作 |
|---|---|---|
| ① **只在某类数据被写到时才踩** | 如只在动背包的轮失败（类型冲突只在那类键上） | 按"数据类别"给轮次**分组统计失败率** |
| ② **被自动重试掩盖** | 失败轮被下一轮的修正提示词盖过去 | 查平台有无 `failure → correction retry` 链路；有则"成功率"失真 |
| ③ **用户报的版本与实际不符** | 多版本并行 | 先 `ls -lat 交付文件夹` 确认，不信"最新版"三个字 |
| ④ **与某条指令呈反相关** | 如保活锚点写在变量块后：写了锚点的轮失败、漏写的轮反而成功 | **反相关本身就是最强线索**——说明两条指令互相打架（块必须真正在最末尾） |

---

## 七、源码位置速查（1.9.7）

| 功能 | 文件 | 位置 |
|---|---|---|
| 世界书注入（**唯一调用点**） | app.js | 4360 |
| 主模型 UI 变量块注入 | app.js | 2398-2414 |
| 主模型更新解析/应用 | app.js | 2416-2480 |
| 失败记录 | app.js | 2422-2430 |
| 自动修正注入（**唯一调用点**） | app.js | 4646 / 定义 2481 |
| 副模型分析入口 | app.js | 3854-4030 |
| 副模型调试钩子 | app.js | 3967（`window.__RPHubLastUiTemplateAnalysis`） |
| 副模型报错 | app.js | 3975（`console.warn`） |
| 副模型触发条件 | app.js | 4942 |
| 校验样本推断 | data-services.js | 1022 `inferInitialUiTemplateState` |
| 更新列表规范化 + 三重校验 | data-services.js | 1424-1497 |
| `validateValue` | data-services.js | 1460 |
| 平台变量规则文本 | built-in-content.js | 148-162（第 160 行为矛盾句） |
| 主/副 prompt 构造 | built-in-content.js | 164（主） / 202（副） |
| 报错摘要（截断 800 字） | app.js | 2394 `summarizeUiTemplateFailure` |

---

> 本文所有行号基于 RP-Hub **1.9.7** 源码；换版本请以源码为准（仓库见 [CREDITS.md](../../../CREDITS.md)）。
> **判据不是教条**：与平台实际不符时，一律**把平台函数逐字抽出来真跑**。

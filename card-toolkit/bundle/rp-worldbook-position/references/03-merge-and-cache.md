# 消息合并 · 消息预设 · 扫描深度 · 排序号

> 2026-10-05 源码 + 探针实测。

## 一、排序号 `order`：组内序号

### 1.1 两处排序，方向相反，只有一处生效

```javascript
// data-services.js:618  —— 第一次排序：constant 优先，其余 order 降序
const resolvedEntries = [...triggerMap.keys()].sort((a, b) => {
    if (a.constant && !b.constant) return -1;
    if (!a.constant && b.constant) return 1;
    return (b.order || 0) - (a.order || 0);        // ← 降序
});
// ……分 7 组……
Object.values(groups).forEach(group =>
    group.sort((a, b) => (a.order || 0) - (b.order || 0))  // ← :637 升序，决定落位
);
```

⚠️ **`resolvedEntries` 的唯一消费点是 `buildContextViewerState`（上下文查看器 UI）**，**不影响注入**。真正决定落位的是 `groups`（在 `:637` 被**升序**重排）。

> 旧文档「order 降序、order 大=更早出现」正是**误读 `:618`**。

### 1.2 实测与三个边界

**同 `at_depth`、同 `depth=2`，order 分别 10/50/90**：

| order | 10 | 50 | 90 |
|---|---|---|---|
| 落点索引 | 9 | 10 | 11 |

**索引越大 = 越靠后 = 越贴近本轮输入** ⇒ **组内升序，order 大者更贴本轮。**

**三个边界**：
1. **跨组失效**——先比 `position`，order=100 的角色设定前排在 order=5 的角色设定后**前面**
2. **不参与激活**——触发只看 enabled／constant／keys／scanDepth／probability
3. **常驻不保证最先**——`:618` 的 constant 优先只体现在查看器；落位时经 `:637` 升序重排

**实测**：`constant(o999)`、`constant(o10)`、`keyed(o90)` 同处按深度插入 depth=0 ⇒ 最终 `[o10] → [o90] → [o999]`。

### 1.3 order 区间的真实用途

**不是优先级，是「防撞号的记账法」。**

如果各分级分放**不同 position**，那它们的 order 值**彼此毫无关系**——区间只是好看。
**唯一要求**：**同一 position 内不撞号，间隔留 20。**

---

## 二、消息预设 `messagePresets`

```javascript
// app.js:4458-4478
let safeTargetLimit = 1;                          // ① 初始 1（保住 system 位）
messagePresets.forEach(preset => {
    messages.push({ role: preset.role, content: preset.content });  // ② 每轮 push 一条
});
safeTargetLimit += messagePresets.length;         // ③ 预设有几条就 +几
if (characterPreludePrompt) { ...; safeTargetLimit += 1; }  // ④ 角色前言再 +1
```

**四个判据**：
1. **每轮都注入**——因为每轮都要重新组装 `messages`（注入是临时的，不写回聊天记录：实测 `injectContextMessages` 不改原数组，传入 12 条返回 13 条）
2. **它是「固定前缀消息」，不是「伪装成历史」**——位置在**系统提示词之后、真实聊天记录之前**，即"对话的最开头"，**不是历史中间**
3. **不是"同一份被注入多次"**——而是**每个预设各 push 一条**
4. **★条数会推动 `safeTargetLimit`** ⇒ **直接决定越界/饱和的世界书条目落在哪** ⇒ **换预设或增删消息预设，会让你的条目位置自己变化**

⚠️ **合并风险**：消息预设是 user/assistant 消息，**会参与合并**。若最后一个预设是 `user`，它会与紧随其后的**角色前言（也是 `role:'user'`）合并成一条**。

---

## 三、消息合并（`postprocessContextMessages`）

**时序**：**先注入、后合并**（`app.js:4661` 注入 → `:4664` 合并）。

**四个触发条件**（`data-services.js:451-455`，必须同时满足）：

| # | 条件 | 实测 |
|---|---|---|
| ① | **两条必须相邻** | `[u,u,a,u]` → 3 条（前两条并了）；`[u,a,u]` → **3 条不合并** |
| ② | **role 属于 `user`/`assistant`** | `[sys,sys,u]` → **3 条，system 不参与合并** |
| ③ | **role 必须字面完全相同** | `user` ≠ `assistant`，永不合并 |
| ④ | **双方都没标 `_preventContextMerge:true`** | 带该字段的消息两边都挡住；**一旦隔断就断链**（`[u, u豁免, u]` → 3 条全不合并） |

**连接方式**：`[previous.content, next.content].filter(Boolean).join('\n\n')` —— **双换行**。

**★重要推论（顺序不被改变）**：

> **合并只把「多条消息」变成「一条消息」，不改变顺序。** 合并前 order 排好的先后（升序）被**原样保留**在长串内：order 小的在前部（距末尾远、易被忽略），order 大的在尾部（紧贴玩家输入、recency 最强）。

**★哪些位置天然免疫合并**：`system_top`/`global_note` 拼进 **system 消息内部**、`before_char`/`after_char` 拼进**同一条角色前言消息** ⇒ **它们不产生独立消息，压根没有"多条"可合并**。这是这两个位置除「U 型优势」外的**第三个好处**。

**⚠️ 常见合并场景**：`消息预设(user)` + `角色前言(user)`；多条 `at_depth`；`at_depth` + `user_top` + `玩家输入`（**最常见，三者并一条**）；`assistant_top` + 上一轮 AI 回复。

⚠️ **制卡者无法关闭合并**：`_preventContextMerge` 是平台内部字段，世界书条目没有对应开关。

---

## 四、扫描深度 `scanDepth`

```javascript
// worldInfoSettings (app.js 行 1596-1599)
{ scanDepth: 2, maxDepth: 0 }  // maxDepth=0 表示不限制

// 每条目可覆盖全局值
entryScanDepth = maxScanDepth > 0
    ? Math.min(rawScanDepth, maxScanDepth)
    : rawScanDepth;
```

### 4.1 三个易错点

**① 它是「往回找多远」的查找窗口，不是「保持几轮」的记忆开关。**

**决定性实验**（关键词只在最早一条消息出现，之后全不含）：

| scanDepth | 1 | 2 | 4 | 8 | 100 |
|---|---|---|---|---|---|
| 是否召回 | 否 | 否 | 否 | 否 | **是** |

**"能否多持续一轮"实验**：

| scanDepth | 含关键词那轮 | 关键词消失的下一轮 |
|---|---|---|
| 2 | 否 | 否 |
| 10 | 是 | **否，立即停止** |

⇒ **键一从最近 `scanDepth` 条消息里消失，条目当轮就不再触发。**

**② 单位是「消息条数」，不是「回合数」。**

扫描源是 `postprocessedChatHistory`（user/assistant **已合并**）⇒ **`scanDepth=2` ≈ 1 轮对话**，不是 2 轮。想覆盖 2 轮要写 ~4。
⇒ 这解释了"配了大量条目却不触发"——**默认 2 太窄**。

**③ 提高 `scanDepth` 不等于"保存内容"。**

内容**从来没被存在任何地方**——注入是每轮临时生成的（不写回聊天记录）。`scanDepth` 只是把查找窗口开大，**开多大都留不住已经消失的键**。

### 4.2 想"一直在场" vs 想"保持几轮"

| 目标 | 正确工具 |
|---|---|
| **一直在场** | **`constant: true`（常驻）** |
| **触发后保持 N 轮** | **平台没有这个机制** → 只能靠**输出契约**：指令 AI 每轮回写一个令牌，下轮用该令牌当键 |
| 覆盖更长的历史 | 提高 `scanDepth`（但它只是窗口，不是保存） |

### 4.3 三个「永远不激活」的闸门

```javascript
if (scanDepth === 0 || keys.length === 0 || !passesProbability(entry)) return;
```

1. **`scanDepth=0`** = 不扫描
2. **键列表为空**（非常驻条目 ⇒ 永远沉默）
3. **`constant=true`** ⇒ **前三者全部失效，无条件注入**

### 4.4 开场白也是聊天记录（会参与关键词扫描）

`first_mes` 不是系统外的东西：RP-Hub 初始化聊天时把它作为**第一条 assistant 消息**写进 chatHistory（`app.js:6865 createInitialChatHistory`），世界书扫描的是 `postprocessedChatHistory`（`app.js:4412` → `data-services.js:635` 的 `chatMessages.slice(-scanDepth)`）。所以：

- **开场白里的名字、地点、令牌、专名都会参与第一轮的关键词匹配。** 开场白写得越信息密集，第一轮被拉起的条目越多，这是正常现象，不是误触发。
- **scanDepth=2 时，开场白只在最初一两轮处于窗口内。** 聊几轮后它被挤出最近 N 条消息，里面的键不再触发；它不是永久常驻。
- **想让开场白里的规则一直生效**：把规则放进 `constant:true` 的条目，或让 AI 每轮输出一个令牌、下轮用令牌当键；不要指望提高 scanDepth 把开场白留住。
- **开场白也会被上下文预算截断/压缩**：留在聊天记录里，不等于永远完整可见。

---

## 五、源码坐标速查

| 功能 | 位置 |
|---|---|
| 激活判定 + 两次排序 | `data-services.js:585-637` |
| 第一次排序（降序，只喂 UI） | `data-services.js:618-622` |
| 分 7 组 | `data-services.js:623-635` |
| 第二次排序（升序，**决定落位**） | `data-services.js:637` |
| 深度插入 | `data-services.js:754-772` `findDepthIndex` |
| 落位装配 | `data-services.js:742-800` `injectContextMessages` |
| **消息合并** | `data-services.js:437-490` `mergeConsecutiveRoleMessages` |
| 消息预设 + safeTargetLimit | `app.js:4458-4478` |
| 注入→合并时序 | `app.js:4661` → `:4664` |
| Gemini nonce 防缓存 | `app.js:4364-4371` |

**★行号引用会漂移，一律以函数名为准。**

**复现方法**：`node + vm.createContext` 加载 `built-in-content.js` + `data-services.js`，取 `window.RPHubContextUtils` 跑真函数——**不必启浏览器**。

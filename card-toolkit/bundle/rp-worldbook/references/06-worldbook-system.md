# 世界书系统

## 概述

世界书（World Info / Lorebook）是 RP-Hub 角色卡的核心系统，负责在对话过程中动态注入上下文信息。通过关键词触发或常驻注入，控制 AI 的知识范围和行为规范。

## 数据结构

### 内部格式（normWI 归一化后）

```javascript
{
    uid: null,                        // 唯一标识（数字或 null，导入时自动赋值）
    keys: ["关键词1", "关键词2"],      // 触发关键词（2-4个精准词）
    keyInput: "关键词1, 关键词2",      // 关键词输入框文本（、自动替换为 , ）
    name: "",                          // 条目名
    content: "条目内容",               // 必须详尽，严禁省略
    comment: "中文标识",               // 简短标识（回退到 name）
    enabled: true,                     // 启用（disable/disabled 取反）
    constant: false,                   // 常驻触发（每轮自动注入）
    selective: true,                   // 选择性触发（默认 true）
    order: 100,                        // 排序值（回退 insertion_order → priority）
    position: "after_char",            // 插入位置（归一化后）
    depth: 0,                          // 深度（仅 at_depth 有效，默认 0）
    probability: 100,                  // 触发概率（0-100）
    useProbability: true,              // 启用概率（回退 use_probability）
    useRegex: false,                   // 正则关键词（回退 use_regex）
    scanDepth: 2,                      // 关键词扫描深度（回退 scan_depth，默认 2）
    group: "",                         // 分组名（留空即可）
    contextPercent: 100,               // 上下文百分比（0-100，回退 context_percent）
    budgetCap: 0,                      // 预算上限（0=不限，回退 budget_cap）
    overflowAlert: false,              // 溢出警报（回退 overflow_alert）
    scope: "character"                 // 作用域（character=角色级）
}
```

### 工坊扩展字段（角色卡工坊 Canary 新增）

以下字段由角色卡工坊 Canary 版本引入，用于精细控制世界书条目的上下文预算与作用域：

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `contextPercent` | number(0-100) | 100 | 上下文百分比，控制该条目占用上下文的比例 |
| `budgetCap` | number | 0 | 预算上限（token），0 表示不限制 |
| `overflowAlert` | boolean | false | 溢出警报，超出预算时提示 |
| `scope` | string | "character" | 作用域，`character`=角色级，可扩展为全局级 |
| `selective` | boolean | true | 选择性触发，配合多关键词的逻辑组合 |
| `uid` | number\|null | null | 唯一标识，导入时自动赋值为数组索引 |
| `keyInput` | string | - | 关键词输入框文本，`、` 自动替换为 `, ` |

**关键**：`contextPercent`、`budgetCap`、`overflowAlert` 在 Diff 修改时必须保留，`mergePreserveWI` 会强制保护这些元数据不被覆盖。

### 字段名双写体系

normWI 同时兼容 camelCase 与 snake_case 两种字段名，归一化时统一转为 camelCase：

| camelCase（内部） | snake_case（ST兼容） | 说明 |
|-------------------|----------------------|------|
| `useProbability` | `use_probability` | 启用概率 |
| `useRegex` | `use_regex` | 正则匹配 |
| `scanDepth` | `scan_depth` | 扫描深度 |
| `contextPercent` | `context_percent` | 上下文百分比 |
| `budgetCap` | `budget_cap` | 预算上限 |
| `overflowAlert` | `overflow_alert` | 溢出警报 |

### 有效性判定（isValidWI）

```javascript
// 条目只需满足以下任一条件即有效，否则被过滤
function isValidWI(e) {
    return (e.content && e.content.trim())    // 有内容
        || (e.keys && e.keys.length > 0)      // 有关键词
        || (e.comment && e.comment.trim());   // 有标识
}
```

## 7种插入位置（★已拆分，见 rp-worldbook-position）

> **本节完整正文已移至独立专项 `rp-worldbook-position`（2026-10-05 拆分）。** 本文件只保留**激活规则**（属于条目侧）；**位置去向、深度、合并、缓存**一律读那里。

### 激活规则（resolveWorldInfoEntries，人话）

1. `enabled=false` 直接出局。
2. `constant=true`：**无条件激活**——键、scanDepth、probability 全部无效，永远注入。
3. 非 constant：**`scanDepth=0` 或键列表为空 → 永不激活**（sd=0 是"不扫描"，不是"不限制"！空键条目除非常驻否则永远沉默）。
4. `scanDepth=null/未配` → 用全局设置，**平台默认 2（不是 ST 的全楼扫描！）**——只扫最近 2 条消息。全局 maxDepth>0 时取 `min(自身, maxDepth)`。**这是"配了大量条目却不触发"的头号隐性根因。**
5. 扫描窗 = 最近 N 条**聊天记录**（postprocessedChatHistory，所有角色），**不含本轮世界书注入物**——注入内容不进聊天记录，不会自我延续；下一轮能否触发只看玩家/AI 写了什么（AI 复述条目词是唯一延续通道）。
6. 键匹配：默认**大小写不敏感子串**（includes）；`useRegex=true` 时键为正则（失败即该键作废，console 告警）。
7. `probability`：`useProbability=false` 或 ≥100 直通；否则**每次请求摇一次号**（同条目多键共享同一次摇号）。
8. 激活排序**分两步**：**先按 position 归 7 组（组间顺序完全由 position 决定），再在组内按 order 升序**（order 小的在前=离本轮远，order 大的在后=**更贴近本轮输入**）。⚠️ **order 跨 position 组无效**；order 也**不参与激活判定**。（两处排序方向相反的疑点已在 `rp-worldbook-position` 说清：`:618` 降序只喂上下文查看器 UI。）

**⇒ 位置去向对照表、插入深度、扫描深度、消息合并、消息预设、缓存代价 → 全部读 `rp-worldbook-position`。**


## 概率触发

```javascript
// app.js 行 5079-5088
function passesWorldInfoProbability(entry) {
    if (entry.useProbability !== false && entry.probability < 100) {
        // 每个条目每轮只 roll 一次
        // evaluatedProbability Map 缓存结果
        return Math.random() * 100 < entry.probability;
    }
    return true;
}
```

概率判定在关键词匹配**之前**执行，未通过则即使关键词匹配也不触发。

## 正则关键词

### 普通关键词 vs 正则关键词

```
普通关键词: text.toLowerCase().includes(key.toLowerCase())
正则关键词: regex.test(text)
```

### 平台编译行为（app.js 行 5045-5060）

```javascript
function createWorldInfoRegex(rawKey) {
    // 支持 /pattern/flags 字面量格式
    // flags 验证: /^[dgimsuvy]*$/
    // 强制移除 g flag（只需 test 判断）
    // 强制添加 i flag（大小写始终不敏感）
    // 检测 \p{ 自动追加 u flag
    // 正则语法错误时静默跳过该 key
}
```

### 6类典型用法模板

```javascript
// 1. 场景调查（动作+目标）
keys: ["(调查|查看|检查|打开|翻找).{0,10}(门|窗|桌子|柜子|手机)"]

// 2. 选项执行（防单字符误触发）
keys: ["(选择|选|点击|决定).{0,8}(A|B|C|D|1|2|3|4|左边|右边)"]

// 3. 数值变化（识别结算格式）
keys: ["(金币|体力|生命|好感).{0,8}([+\\-]\\d+|\\d+→\\d+)"]

// 4. 阶段推进
keys: ["第[一二三四五六七八九十\\d]+(章|幕|天|日|回合)|Day\\s*\\d+"]

// 5. 危险行为
keys: ["(偷|抢|打晕|威胁|闯入).{0,12}(房间|仓库|保险箱|门锁)"]

// 6. 隐藏事件标签
keys: ["<event:(battle_end|day_change|death_found|bond_up)>"]
```

### 正则语法速查

| 语法 | 含义 |
|------|------|
| `.` | 任意单字符（换行符除外） |
| `.{0,N}` | 0到N个任意字符——控制两词最大间隔 |
| `(词A\|词B\|词C)` | 分组匹配任意一个 |
| `\d` / `\d+` | 数字 / 一个或多个数字 |
| `\s` / `\s*` | 空白字符 / 零或多个 |
| `[字符组]` | 方括号内任意字符 |
| `[+\-]` | 加号或减号（减号需转义） |

### 什么时候不该用正则

- 单个精确词（如 "手机"）
- 不需要模式匹配的简单触发
- 正则语法不熟练时（语法错误静默跳过）

## 扫描深度（★详细版见 rp-worldbook-position）

```javascript
// worldInfoSettings (app.js 行 1596-1599)
{ scanDepth: 2, maxDepth: 0 }  // maxDepth=0 表示不限制

// 每条目可覆盖全局值
entryScanDepth = maxScanDepth > 0
    ? Math.min(rawScanDepth, maxScanDepth)
    : rawScanDepth;

// scanDepth=0 表示不扫描关键词（仅 constant=true 的条目应设为0）
// 平台将最近 scanDepth 条消息的 content 用换行拼接成扫描文本
```

**★三条易错点（完整实测见 `rp-worldbook-position/references/03-merge-and-cache.md`）**：
1. 它是**查找窗口，不是记忆开关**——键一从最近 N 条消息消失，当轮即停止触发；**提高它留不住内容**。
2. 单位是**消息条数**（源已合并 ⇒ 2 ≈ 1 轮），不是回合数。
3. 想「一直在场」用 **`constant:true`**；想「保持几轮」**平台无此机制**，只能靠输出契约。


## 上下文注入顺序

```
[系统提示词 system]
  ├─ 破限Preset
  ├─ WI: system_top
  ├─ WI: global_note
  ├─ 其他Preset
  ├─ [Style Priority]注入
  ├─ user prompt
  ├─ activeToolPrompt
  └─ uiTemplateContextPrompt

[消息预设 user/assistant]（★2026-10-05 补：每轮都注入，位置在历史之前）
  └─ role 由预设自己决定（user 或 assistant）

[角色预备区 user]（独立user消息）
  ├─ WI: before_char
  ├─ 角色定义（name/personality/scenario/mes_example）
  └─ WI: after_char

[开场白 assistant]

[聊天记录 user/assistant 交替]
  ├─ WI: at_depth（按depth值从最新消息倒推插入）
  ├─ 向量记忆分片（也按depth值倒推插入）
  ├─ WI: user_top（注入到最新user消息开头）
  └─ WI: assistant_top（改写最新assistant消息：内容前置）

→ AI 从这里开始生成
```

### ★消息预设 / 消息合并 / 位置术语对照 → 见 rp-worldbook-position

> 这三节的完整正文已移至 `rp-worldbook-position`（2026-10-05 拆分），本文件不再重复：
> - **消息预设**（每轮注入、位置在历史之前、条数推动 safeTargetLimit）→ `03-merge-and-cache.md` 第二节
> - **消息合并**（四条件、只改条数不改顺序、四个位置天然免疫、时序）→ `03-merge-and-cache.md` 第三节
> - **插入位置术语对照**（UI 文案 ↔ 字段值 ↔ 实际落点 ↔ 是否读 depth）→ `01-seven-positions.md` 第二节

**本文件只保留「注入顺序总图」**（条目侧编排时对照用）：

```
[系统提示词 system]
  ├─ 破限Preset
  ├─ WI: system_top        ← 世界书能进的最高位
  ├─ WI: global_note
  ├─ 其他 Preset / 用户信息 / 工具提示 / UI 模板提示
  └─ COT 预设              ← 系统消息末尾

[消息预设 user/assistant]   ← 每轮注入，位置在真实历史之前

[角色预备区 user]（独立 user 消息）
  ├─ WI: before_char
  ├─ 角色定义（name/personality/scenario/mes_example）
  └─ WI: after_char

[开场白 assistant]

[聊天记录 user/assistant 交替]
  ├─ WI: at_depth（按 depth 倒推插入）
  ├─ WI: user_top（注入到最新 user 消息开头）
  └─ WI: assistant_top（改写最新 assistant 消息）

→ AI 从这里开始生成
```


## 阶段跳转机制

### span 标签跳转

```html
<!-- 当前条目末尾隐藏下一阶段编号 -->
</magia_data><span style="display:none;">S35</span>
```

AI 输出包含该 span 后，下一轮 S35 条目的关键词被扫描到，触发新阶段。

### 命名规范

| 前缀 | 含义 | 示例 |
|------|------|------|
| S | 主线剧情 | S01, S22, S33 |
| ST | 支线/特殊 | ST03, ST07a |
| E | 结局 | E01, E09 |
| F | 特殊事件 | F01, F24 |

**关键**：keys 只含阶段编号（如 `["S35"]`），禁止描述性关键词防止误触发。ST 前缀防止与 S 子串碰撞（S03 不会匹配 ST03）。

### STAGE_ORDER 推进

```javascript
// 在 id=52 的世界书条目中定义
var STAGE_ORDER = [
    "S01", "S02", "S03", ..., "S33", "E01"
];
// 控制主线推进顺序
```

## 质量检查（15类）

```javascript
// CC协作台 wsCheckRun 函数
// 1. 空内容 — content 为空或纯空白 (s=3严重)
// 2. 无关键词 — 非常驻但 keys 为空 (s=3)
// 3. 重复关键词 — 同一关键词在多个条目中出现 (s=2警告)
// 4. order重复 — 多个条目共用同一 order 值 (s=2)
// 5. 概率越界 — probability < 0 或 > 100 (s=2)
// 6. 常驻过多 — constant 占比 > 70%（当总数 > 10）(s=1提示)
// 7. 内容过短 — content < 10 字符 (s=1)
// 8-15. 样式规范检查等
```

## 分组体系

| 分组 | 说明 | 典型 order 范围 |
|------|------|----------------|
| 剧情条目 | 主线/支线/结局 | 100-200 |
| 系统规则 | 核心约束/文风/输出格式 | 300-400 |
| 角色卡 | 角色设定/关系 | 200-300 |
| 地理 | 地点/地图信息 | 50-100 |
| 系统数值 | PS/TS/WLD 等数值 | 400-500 |

## 外部 ST 位置映射

```javascript
// app.js 行 9396-9441
0: 'before_char'
1: 'after_char'
2: 'global_note'
3: 'global_note'
4: 'at_depth'
before_character/character_top/before_examples → 'before_char'
after_character/character_bottom/after_examples → 'after_char'
an_top/author_note/an_bottom → 'global_note'
```

## 导出格式（双字段名 —— CC协作台/工坊侧）

> ⚠️ **来源归属（2026-09-15 函数级复核）**：`exportWIEntry`/`applyWISortPreference`/`mergePreserveWI`/`extractCardWorldEntries`/`makeGenPrompt`/`makeDiffPrompt` 均为 **CC协作台/角色卡工坊侧函数，RP-Hub 平台源码中不存在**。
> **RP-Hub 平台本体（1.9.x）**：`core-utils.js toWorldInfoExportEntry` 只写**单规范字段名**：
> ```javascript
> { comment, content, enabled, scope, keys[], useRegex, constant,
>   position /* 'at_depth' 默认 */, order, depth /* 4 默认 */, scanDepth,
>   probability /* 100 */, useProbability }
> ```
> **读取侧（normalizeWIEntry）兼容别名**：`key↔keys`、`insertion_order↔order`、`scan_depth↔scanDepth`、`use_regex↔useRegex`、`disable/disabled`（反向）；位置别名：数字 0-4、`before_character/character_top/before_examples→before_char`、`after_character/character_bottom/after_examples→after_char`、`an_top/author_note/an_bottom→global_note`；`selective`/`secondary_keys` 不再被处理（keys+useRegex+constant+probability 才是判定链）。
> 迁移设计原则：**面向读取侧兼容写字段**（双写无害），导出交付以平台单字段名为准。

```javascript
// exportWIEntry —— 导出时同时输出 camelCase + snake_case 双字段名
function exportWIEntry(e, i) {
    return {
        uid: i,
        key: e.keys,              // ST 格式
        keysecondary: [],          // ST 格式（保留空数组）
        keys: e.keys,              // RP-Hub 格式
        comment: e.comment,
        content: e.content,
        enabled: e.enabled !== false,
        constant: !!e.constant,
        selective: !!e.selective,
        order: order,              // 回退 insertion_order → priority
        position: e.position,      // 归一化后的位置
        disable: e.enabled === false,  // ST 反向字段
        probability: toN(e.probability, 100),
        useProbability: e.useProbability !== false,
        use_probability: e.useProbability !== false,   // snake_case
        depth: depth,
        scanDepth: scanDepth,
        scan_depth: scanDepth,     // snake_case
        group: e.group || "",
        useRegex: !!e.useRegex,
        use_regex: !!e.useRegex,   // snake_case
        contextPercent: toN(e.contextPercent, 100),
        context_percent: toN(e.contextPercent, 100),   // snake_case
        budgetCap: toN(e.budgetCap, 0),
        budget_cap: toN(e.budgetCap, 0),   // snake_case
        overflowAlert: !!e.overflowAlert,
        overflow_alert: !!e.overflowAlert,   // snake_case
        scope: e.scope || "character"
    };
}
```

**关键**：导出时 `key` 与 `keys` 同时输出，`disable` 是 `enabled` 的反向字段（ST 兼容）。

## 排序偏好（applyWISortPreference —— CC工坊侧）

```javascript
// 工坊设置中的 wiSortPreference 选项
var pref = S.opt.wiSortPreference;  // "none" | "order-to-idx" | "idx-to-order"

// "none"（默认）: 保持原始顺序不变
// "order-to-idx": 按 order 值升序重排条目（order 相同时保持原序）
// "idx-to-order": 将 order 重写为 (i+1)*10（即 10,20,30...），强制顺序化
```

**使用场景**：
- `order-to-idx`：导入外部世界书后按 order 排序查看
- `idx-to-order`：批量重排 order，消除间隔不均的问题

## Diff 合并保留（mergePreserveWI —— CC工坊侧）

```javascript
// Diff 修改世界书时，强制保留以下元数据字段不被覆盖
function mergePreserveWI(oldEntry, newEntry) {
    var merged = Object.assign({}, oldEntry, newEntry);
    // 强制保护的字段列表
    ["order","depth","scanDepth","group","contextPercent",
     "budgetCap","overflowAlert","scope","enabled","constant",
     "selective","useRegex","useProbability","probability","position"
    ].forEach(function(k) {
        copyIfMissing(merged, oldEntry, k);  // 新值缺失时从旧值补回
    });
    // snake_case 别名也做保护
    if (!hasOwn(newEntry, "scanDepth") && !hasOwn(newEntry, "scan_depth"))
        copyIfMissing(merged, oldEntry, "scanDepth");
    // ... contextPercent / budgetCap / overflowAlert 同理
    return normWI(merged);
}
```

**关键**：Diff 补丁中只需提供要修改的字段，其余元数据自动从原条目保留。若替换整个对象，新对象必须包含原对象的全部字段。

## 多源提取（extractCardWorldEntries）

```javascript
// 从各种卡片格式中提取世界书条目，按优先级查找
function extractCardWorldEntries(raw) {
    if (Array.isArray(raw)) return raw.filter(Boolean);
    var sources = [];
    cardVariants(raw).forEach(function(d) {
        if (!d) return;
        sources.push(d.character_book && d.character_book.entries);  // ST v2 嵌套
        sources.push(d.characterBook && d.characterBook.entries);     // camelCase 变体
        sources.push(d.worldInfo);     // RP-Hub 原生
        sources.push(d.world_info);    // snake_case
        sources.push(d.entries);       // 裸数组
    });
    return firstArrayEntrySource(sources);  // 返回第一个非空源
}
```

**提取顺序**：`character_book.entries` → `characterBook.entries` → `worldInfo` → `world_info` → `entries`，取第一个非空。

```javascript
// 对象格式自动转数组（ST v2 的 entries 可能是对象）
function normWIArr(entries) {
    if (Array.isArray(entries))
        return applyWISortPreference(entries.filter(Boolean).map(normWI));
    if (entries && typeof entries === "object")
        // 按 key 排序，uid 赋值为 key
        return applyWISortPreference(
            Object.keys(entries).sort(function(a,b){return a-b})
                .map(function(k){ var e=entries[k]; if(e.uid==null) e.uid=k; return e; })
                .filter(Boolean).map(normWI)
        );
    return [];
}
```

## AI 生成规范（角色卡工坊 makeGenPrompt / makeDiffPrompt）

角色卡工坊内置的生成提示词对世界书有明确的字段要求与内容规范。

### World Info 字段输出要求

```
### World Info
(世界书条目，必须是合法的 JSON 数组格式。包含字段：
- keys (字符串数组): 触发词
- content (字符串): 内容（必须详细，禁止省略）
- comment (字符串): 简略易懂的描述，中文，作为条目标识
- constant (布尔): 是否常驻
- selective (布尔): 是否选择性触发
- useRegex (布尔): 是否使用正则匹配关键词
- position (字符串): 插入位置，必须是以下值之一：
  - "before_char": 角色详情前补充前置世界背景
  - "after_char": 角色详情后的设定补充或格式定义
  - "system_top": 最高优先级系统约束
  - "global_note": 全局提示或作者备注
  - "at_depth": (默认) 对话中动态触发的剧情分支
  - "user_top": 强加给用户的行为约束
  - "assistant_top": 强加给AI的行为指导
- order (数字, 1-99): 插入顺序，不允许重复，不要使用 0
- probability (数字 0-100): 触发概率
- useProbability (布尔): 是否启用概率；只影响非常驻条目
- depth (数字): 插入深度，仅 at_depth 有效，建议 0-4
- scanDepth (数字): 关键词触发时向上扫描的对话深度
- group (字符串): 分组名（留空即可）
)
```

**兼容要求**：World Info 必须输出 `order` / `depth` / `scanDepth` / `useRegex` / `useProbability`；`depth` 与 `scanDepth` 语义不同。

### 世界书生成规范（必填条目）

| 条目名 | position | constant | 要求 |
|--------|----------|----------|------|
| 样式规范 | after_char | true | 指示心理活动用圆括号（）包裹，对话用『』包裹 |
| 世界观 | - | - | 详细描述世界背景、社会结构，**最少1000字** |
| XX的设定 | - | - | 详细描述角色具体设定，多个角色可有多条 |

**关键规则**：
- 格式规范类常驻条目**不要使用 at_depth**（按深度位置）
- `constant=true` 表示不依赖关键词触发，始终插入
- `useProbability` 只影响非常驻条目的关键词/正则触发
- JSON 内容中的双引号**必须**用 `\"` 转义，否则解析失败
- 所有条目**禁止填入分组名**，group 留空即可

### Diff 修改时的字段保留

```
World Info 对象不得省略以下已有元数据：
order / depth / scanDepth / group / contextPercent /
budgetCap / overflowAlert / useRegex / useProbability
```

- **推荐**：优先定位到具体的 `"key": "value"` 行进行修改
- 若替换整个对象 `{ ... }`，新对象必须包含原对象的全部字段
- 务必保证修改后的 JSON 语法合法（逗号、括号闭合）

## 编辑器 UI 字段

角色卡工坊的世界书条目编辑器提供以下字段：

| UI 字段 | 对应属性 | 说明 |
|---------|----------|------|
| 启用此条目 | `enabled` | toggle 开关 |
| 条目标题 | `comment` | 文本输入 |
| 触发关键词 | `keys` / `keyInput` | 逗号分隔，支持预览 |
| 内容 | `content` | 多行文本 |
| 常驻 | `constant` | checkbox |
| 选择性触发 | `selective` | checkbox |
| 正则匹配 | `useRegex` | checkbox |
| 插入位置 | `position` | 下拉选择（7种） |
| 排序 | `order` | 数字输入 |
| 概率% | `probability` | 数字输入 |
| 深度 | `depth` | 数字输入（仅 at_depth 显示） |
| 扫描深度 | `scanDepth` | 数字输入 |
| 分组 | `group` | 文本输入 |
| 上下文百分比% | `contextPercent` | 数字输入 (0-100) |
| 预算上限 | `budgetCap` | 数字输入 (0=不限) |
| 溢出警报 | `overflowAlert` | checkbox |

### 插入位置下拉选项

```javascript
// 编辑器中的位置选项与对应值
"system_top"    → 系统顶部
"global_note"   → 全局备注
0               → 角色前 (before_char)
1 (默认)         → 角色后 (after_char)
4               → 按深度 (at_depth)
"user_top"      → 用户消息顶部
"assistant_top" → AI消息顶部
```

## 世界书过滤与分页

```javascript
// 工坊状态中的世界书相关分页与过滤
S.wiPage = 1;           // 当前页码
S.wiPageSize = 40;      // 每页显示条目数
S.wiFilter = {
    top: [],             // 顶部过滤条件
    position: []          // 按位置过滤
};
S.editWI = -1;          // 当前编辑条目索引
S.wiDetailIdx = -1;     // 详情面板显示的条目索引
```

### 过滤维度

- **按位置过滤**：可多选 before_char / after_char / at_depth / system_top / global_note / user_top / assistant_top
- **按分组过滤**：基于条目的 group 字段
- **分页加载**：超过 40 条时自动分页，底部"加载更多"按钮

## 世界书导入导出

### 导入

```javascript
// 从外部卡片导入世界书时
var wiRaw = extractCardWorldEntries(data);  // 多源提取
var wiE = normWIArr(wiRaw).filter(isValidWI);  // 归一化 + 过滤空条目
// 过滤提示：已过滤 N 条空世界书条目
c.worldInfo = applyWISortPreference(wiE.slice());  // 应用排序偏好
```

**单独导入**：支持"只导入世界书"操作，将外部条目追加到当前角色卡。

### 导出

```javascript
// 导出时使用 exportWIEntry 生成双字段名格式
var exported = c.worldInfo.map(function(e, i) { return exportWIEntry(e, i); });
// 输出为 JSON 数组，兼容 ST / RP-Hub 双格式
```

## 世界书在 Diff 流程中的上下文构建

```javascript
// buildCanaryDiffVectorQuery 中世界书的上下文构建
// 选中模式：输出选中条目的 comment + keys + content
S.diffSel.wi.forEach(function(i) {
    var e = c.worldInfo[i];
    if (e) parts.push("世界书：" + compact(
        [e.comment, (e.keys || []).join("、"), e.content]
            .filter(Boolean).join(" "), 320));
});

// 未选中模式：输出前6条条目的摘要
(c.worldInfo || []).slice(0, 6).forEach(function(e) {
    parts.push("世界书：" + compact(
        [e.comment, (e.keys || []).join("、"), e.content]
            .filter(Boolean).join(" "), 220));
});
```

### Diff 应用时的世界书合并

```javascript
// 字段级 Diff（isFieldLevel=true）
if (d.field === "worldInfo" && d.itemIndex != null) {
    // 定向修改单条条目
    c.worldInfo[d.itemIndex] = mergePreserveWI(c.worldInfo[d.itemIndex], newEntry);
}
// 整体替换
if (d.field === "worldInfo") {
    c.worldInfo = Array.isArray(parsed)
        ? mergePreserveWIArray(c.worldInfo, parsed)  // 逐条合并保留
        : c.worldInfo;
}
```

**关键**：Diff 应用时 JSON 无效的条目会提示"世界书 #N JSON无效"并跳过，不影响其他条目。

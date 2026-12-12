# 插入深度：算法、四坑、饱和曲线

> 2026-10-05 源码 + node 探针实测。**`depth` 只对「按深度插入」`at_depth` 生效。**

## 一、基础语义

**统一公式：`depth=N` = 插到「倒数第 N+1 条 user/assistant 消息」之前。**
（只数 user/assistant，system 不计）

| depth | 0 | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| 紧邻其后的消息 | `U6本轮` | `A5` | `U5` | `A4` | `U4` | `A3` | `U1` |

**★方向总则：depth 越小 = 落点越靠后 = 越贴近本轮输入 = 越强。**

⚠️ **本文件旧版曾写「depth=1 → 在最新的 1 条消息之前、depth=4 → 在最新的 4 条消息之前」——N≥2 时全错**（那是"最新的 N 条之前"，真实语义是"**倒数第 N 条之前**"）。

---

## 二、插入算法（`data-services.js:754-772`，函数 `findDepthIndex`）

```javascript
const reversedHistory = [...finalMessages].reverse();
let countdown = depth;        // 默认 4
let targetIndex = -1;
for (let i = 0; i < reversedHistory.length; i++) {
    if (reversedHistory[i].role === 'user' || reversedHistory[i].role === 'assistant') {
        countdown--;
    }
    if (countdown < 0) {
        targetIndex = reversedHistory.length - 1 - i;
        break;
    }
}
// safeTargetLimit 保护破限多轮不被破坏
if (targetIndex < safeTargetLimit) targetIndex = safeTargetLimit;
finalMessages.splice(targetIndex, 0, {
    role: 'user', content, _worldInfoEntries: [entry]
});
```

**关键**：只计算 `user`/`assistant` 作为「turn」，system 不计入深度。
⚠️ 旧文档标注为「app.js 行 5451-5481」——**该行号在现版源码已失效**（该区间现为 `selectEnhancedMemories`）。**行号引用一律以函数名为准。**

---

## 三、四个坑

### 坑 1 · 饱和——不是报错，是丧失控制权

倒计数走完仍 >0 ⇒ `targetIndex=-1` 被兜底成 `safeTargetLimit`。

**饱和点 = 「user/assistant 消息总条数」**，是**动态值**（对话越长越大）。

实测（system 1 条 + user/assistant 11 条）：

| depth | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | **11** | 12 | 999 | 100000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 落点索引 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | **1** | **1** | **1** | **1** |

**饱和后落点由 `safeTargetLimit` 决定**（实测 `safeTargetLimit`=1/2/3/5 → 落点 1/2/3/5），而：

```javascript
safeTargetLimit = 1 + 消息预设数 + 角色前言(有则1)
```

⇒ **换预设、增删消息预设，它就自己挪了。**

**这才是"别写大 depth"的真正理由**：不是"太高会出错"，而是"**高过饱和点后你失去了控制权**"；且饱和点随对话增长而变，**无法预先知道该写多少**。

### 坑 2 · `at_depth` 是 user 消息，会被合并

`postprocessContextMessages` 把相邻 user 消息用 `'\n\n'` 拼接。实测 `depth=0` 与 `user_top` 并成同一条，顺序 `[depth0] → [user_top] → 玩家输入`。
⇒ **`depth=0` 不是最强，`user_top` 比它更贴本轮。**

### 坑 3 · 同一位置堆多条 = 后面的把前面的推进「洼地」

实测 4 条同位置条目**合并成一条 444 字符的消息**：

| 内容 | 条目A(order 1) | 条目B(order 2) | 条目C(order 3) | user_top(order 4) | 玩家输入 |
|---|---|---|---|---|---|
| **距末尾字符数** | **438** | 330 | 222 | 110 | 8 |

**order 最小的被推到最前（离本轮最远）**，正好落进 U 型洼地。
⇒ **重要内容要么单放，要么放该位置 order 最大。**

### 坑 4 · 中段 depth 破坏提示词缓存前缀

`at_depth` 按「距末尾的距离」定位，而**历史逐轮增长** ⇒ 绝对位置每轮后移（实测第 6→7 轮从索引 9 挪到 11），前缀缓存断在注入点。

**实测逐轮可复用前缀**（相邻两轮最长公共前缀）：

| 位置 | 可复用 / 总数 | 代价 |
|---|---|---|
| `system_top` / `user_top` | 13/14 | **零** |
| `depth=0` | 13/15 | **零** |
| **`depth=4`** | **9/15** | 每轮废 4 条 |
| **`depth=10`** | **3/15** | 每轮废 10 条 |

⇒ **损失 ≈ 注入点距末尾的消息条数。** 易变内容放末尾（`user_top`），稳定规则放开头（`system_top`）——**两者都零缓存代价**。

⚠️ **缓存是前缀式的**——不是全废。注入点**之前**的照常复用，只作废**之后**的部分。

⚠️ **平台自己不做缓存管理**（无 `cache_control` 标记，grep 0 命中），只统计上游返回的 `cached_tokens`。⇒ **缓存行为取决于 API 提供方。**
佐证：`app.js:4364-4371` 在 Gemini 模型下**给 system 预设前缀加每轮随机 nonce**，主动规避上游缓存。

---

## 四、`depth` 只对「按深度插入」生效（决定性证据）

实测**其余 6 个位置**（最顶层/全局备注/角色设定前/角色设定后/用户消息顶部/助手消息顶部）在 `depth=0` 与 `depth=100000` 下**输出逐字节完全相同**。

⇒ **选了非「按深度插入」的位置，`depth` 框里填什么都没用。**

---

## 五、新建条目默认值

`app.js:8441` `createWorldInfo` 默认：`position:'global_note'`、**`depth:4`**、`order:100`、`scanDepth:2`、`probability:100`。

⇒ **默认 depth=4 在中段**（会破坏缓存前缀），新建后应主动改。

---

## 六、一句话

> **`depth` 写 0~1（贴本轮）；要"放开头"就用「最顶层」，绝不要靠"写个大数字"；中段只用于确实需要的前情铺垫，并接受缓存代价。**

---
name: rph-version-contract
description: 管 RP-Hub 1.8.1、1.8.3 与 1.9.x 的平台版本边界、宿主契约、三槽位模型选择器、源码漂移判定与跨版本迁移；在版本不匹配、升级后不对、模型选择器结构变了、字段变了或需要确认某套父主题/卡片集成能否继续使用时使用；⚠️平台渲染正则管线归 rp-regex，UI 实现与视觉归 rp-ui，世界书结构归 rp-worldbook，角色内容归 char-*，故障复盘归 rp-pitfalls，本 skill 不替它们写正文；触发词（用户真实说法）：版本不匹配／1.8.3／1.9.x／模型选择器／换了版本就坏了／契约／字段变了／升级后不对。
---

# RP-Hub 版本契约

本 skill 只回答一个问题：**当前宿主到底是哪一代、哪些行为可以沿用、哪些绝不能混用、升级时应如何重新取证。**它是版本边界与兼容性闸门，不是通用 UI 教程，也不是角色卡内容规范。

## 一、版本边界表

| 维度 | 1.8.1（遗留） | 1.8.3（默认审计画像） | 1.9.x（当前主线画像） |
|---|---|---|---|
| 模型选择器 | 静态 `quality / balanced / fast` 三模式按钮；旧选择器按文字或旧结构定位 | 三个**可配置槽位**：`qualityModel / balancedModel / fastModel`；聊天弹窗、设置入口、`quickModels` 完整弹窗三种表面 | 仍以三槽位 `chatModelSlots` 为主线；必须重新核对实际 DOM、状态代理与源码，不得直接套 1.8.3 标记 |
| 槽位语义 | 模式按钮本身就是选择目标 | 槽位索引固定为 1/2/3；空槽 `未配置`、原生 `disabled`、不可改状态；有效点击写入 `modelMode` 与 `settings.model` | 以当前构建的状态契约为准；若结构或数量不符，判为漂移而不是用旧选择器兜底 |
| 推理/温度 | 旧宿主契约中没有 1.8.3 三槽位的完整断言 | 推理：`0..5`、`step=1`、`none/low/medium/high/xhigh/空串`；温度：`0..1`、`step=0.01`、显示两位小数 | 重新读取当前组件与映射；不可因“看起来一样”复用旧范围断言 |
| 完整模型弹窗 | 不得假定存在 `quickModels` 三槽位草稿带 | `modelSelectionTarget === 'quickModels'` 时有三列草稿槽位；每次选择立即回写三个槽位；聊天活动槽与弹窗编辑目标槽是两套状态 | 继续区分“当前生成槽”与“编辑目标槽”；字段、组件、模态结构须按 1.9.x 源码复核 |
| 渲染/HTML边界 | 旧版 iframe/srcdoc、`allow-scripts allow-same-origin` 与旧高度链路按遗留契约审计 | 同源 iframe、宿主注入的按钮桥与高度管理；模型 UI 需要运行时注释化标记 | 主线使用 `applyDisplayRegex → renderMarkdown`；`doctype/html`（且不在代码围栏中）进 iframe，`div/table/section/style/script`（且不在代码围栏中）走 DOMPurify；含代码围栏不走这两条独立分支 |
| 文件拓扑 | 旧版脚本/归一化路径按本地 1.8.1 源码确认 | 审计画像含 `built-in-content.js → core-utils.js → data-services.js → runtime-services.js → ui-components.js → app.js` | `card-utils.js` 已并入 `core-utils.js`；另有 `api-utils.js`、`runtime-services.js`、`data-services.js`、`ui-components.js`、`built-in-content.js`、`update-check.js` 等分工 |
| 主题挂接 | 旧宿主语义面需按 1.8.1 重新核对 | 父页面、消息可执行 iframe、变量 UI iframe 三文档分层；父主题必须根属性与 namespace 作用域 | 先找当前宿主的语义表面与生命周期入口；不要把 1.8.3 的 marker 名当成永久 API |
| 版本判断 | 只在目标明确为 1.8.1 时使用 | 默认父主题契约；关键文件指纹或运行时签名不符即停止 | 以实际源码/运行时签名为准；只改版本号不算迁移 |

**不可混用的硬边界：**

- 1.8.1 的“按 `quality/balanced/fast` 文本找按钮”与 1.8.3/1.9.x 三槽位结构不可混写；兼容两套选择器不是向后兼容，而是歧义源。
- 1.8.3 的 `chatModelSlots`、空槽 `disabled`、`quickModels` 草稿回写、`data-rphub183-*` 标记不可倒灌到 1.8.1。
- 1.8.3 的 iframe/按钮/高度假设不能未经审计带入 1.9.x；1.9.x 的渲染分支也不能反推 1.8.x。
- 版本字符串、外层 ZIP 哈希、截图或“按钮看起来一样”都不能单独证明兼容；关键文件指纹、运行时签名、结构计数与行为断言优先。

## 二、1.8.3 模型选择器契约

### 2.1 三槽位是固定结构，不是三种文案

宿主代理上的槽位数组按固定顺序表达：

```js
[
  { mode: 'quality',  model: settings.qualityModel },
  { mode: 'balanced', model: settings.balancedModel },
  { mode: 'fast',     model: settings.fastModel }
]
```

- 聊天弹窗活动态：`proxy.modelMode === slot.mode && slot.model` 非空。
- 空槽：显示 `未配置`、保留原生 `disabled`、点击不得改变模型状态。
- 有效槽点击：宿主自身完成 `currentModelMode = slot.mode` 与 `settings.model = slot.model`。
- 有效槽点击后弹窗**保持打开**；不要用主题 CSS、控制器或事件代理主动关闭。
- 槽位身份来自结构索引，不来自模型名；模型名可截断，但已配置时应保留完整值到 `title`。

### 2.2 两个滑杆的契约

- 推理强度必须通过精确范围识别：`input[type="range"][aria-label="推理强度"][min="0"][max="5"][step="1"]`。
- 推理索引映射：`0=none/关闭`、`1=low/低`、`2=medium/中`、`3=high/高`、`4=xhigh/超高`、`5=空串/默认`；默认空串在索引 5，不是索引 0。
- 温度必须通过 `min=0, max=1, step=0.01` 识别，显示值两位小数，默认值为 `1.0`。
- 不要使用 `.compact-range` 这类跨页面复用类名作唯一定位；范围必须在对应模型分组内断言。

### 2.3 三种宿主表面

1. **聊天快捷弹窗**：一个模型切换按钮、一个弹窗、一个直接面板、三行槽位、推理与温度两个范围；弹窗内点击不关闭，点聊天容器才关闭。
2. **设置入口**：活动 `.management-view` 中标签规范化文本为 `聊天模型`，入口文本形如 `已配置 N / 3 个槽位`；设置页的两个范围必须在各自标签组内识别。
3. **完整模型弹窗**：通用模态可服务其他模型目标；只有 `modelSelectionTarget === 'quickModels'` 时才要求三列草稿槽位、搜索、标签带与模型列表的三槽位规则。

**关键区分：**聊天弹窗的活动槽 = 当前生成模式；完整弹窗的活动槽 = 接收模型点击的草稿目标。两者不能共用一个“active slot”状态或一个 CSS 标记。

### 2.4 如何改：只做标记与主题，不改宿主语义

推荐的最小改法是：先做结构断言，再用 namespace 化的 data marker 让 CSS 有稳定语义面。核心函数职责如下：

- `normalizedText(node)`：只用于文本规范化，不把展示文案当槽位主键。
- `isRange(input, min, max, step)`、`isReasoningRange(input)`、`isTemperatureRange(input)`：做精确范围断言。
- `directPanelFor(outer, descendant)`：确认范围属于弹窗的直接面板，而不是页面其他范围。
- `getRootProxy(doc)`：从 `#app.__vue_app__._instance.proxy` 取实时状态；代理缺失时阻断标记。
- `setAttrIfChanged(node, name, value)`：只在值变化时写属性，避免 MutationObserver 自激循环。
- `markOwned(node, marker, namespace)`：拒绝接管其他 namespace，拒绝未拥有的同名标记。
- `annotateRphub183ModelUi(doc, namespace)`：只做结构验证、状态读取与 namespace marker；不得写 `settings.model`、模拟点击或替换草稿数组。
- `clearRphub183ModelUiMarks(doc, namespace)`：销毁时只移除本 namespace 拥有的 marker，再释放控制器。

刷新机制采用一个保留的 `MutationObserver` 加一个 `requestAnimationFrame` 闸门；等待 Vue tick 与过渡 settle 后再把“打开但找不到”列为阻断。每次刷新必须有界，observer 在一次跟随刷新后稳定。1.9.x 若仍需要注释化标记，应重做同等结构审计；不要把 `data-rphub183-*` 当成跨大版本永久接口。

### 2.5 CSS 只给契约骨架，不预设视觉

本 skill **不提供具体配色、色值、色板、阴影或视觉风格**。主题实现只能使用变量占位，例如：

```css
html[data-rphub-theme="<namespace>"] {
  --rph-contract-panel: <从本卡自己的视觉基调取值>;
  --rph-contract-text: <从本卡自己的视觉基调取值>;
  --rph-contract-border: <从本卡自己的视觉基调取值>;
  --rph-contract-accent: <从本卡自己的视觉基调取值>;
  --rph-contract-disabled: <从本卡自己的视觉基调取值>;
}
```

所有父主题规则必须挂在根属性与 namespace 下；不要裸写 `body`、`button`、`.bg-white`、`.text-gray-*` 或 `body *`。具体色值从本卡自己的视觉基调取，不由本 skill 预设。

## 三、跨版本迁移的正确姿势

### 3.1 先识别宿主，再决定能否复用

按以下顺序取证：

- 读取实际运行的本地源码/构建产物与当前卡输出；不要以文件名或版本字符串单独判断。
- 1.8.3 优先比对关键文件指纹；外层 ZIP 可因重压缩变化，抽取后的关键文件指纹优先。
- 无源码时，至少验证运行时签名：`#app`、Vue root proxy、`.app-main`、`.chat-view-root`、`window.triggerSlash`；打开对应表面后再做条件节点断言。
- 一旦出现槽位数量、选择器、sandbox、按钮桥、消息索引或模态结构矛盾，立刻归类为 host drift，停止生产式修改。

### 3.2 1.8.1 → 1.8.3

- 把静态三模式按钮迁移为固定三槽位：读取 `settings.qualityModel / balancedModel / fastModel`，验证空槽原生禁用。
- 删除按按钮文案寻找 `quality/balanced/fast` 的旧选择器；改为结构索引与经验证的 marker。
- 加入聊天弹窗、设置入口、`quickModels` 完整模态三套断言；把“聊天活动槽”和“草稿编辑槽”分离。
- 重做推理/温度滑杆映射与默认值验收；特别检查空推理值落在索引 5。
- 重做父页面、消息 iframe、变量 UI iframe 的责任边界；验证 `allow-scripts` 与 `allow-same-origin` 同时存在，缺任一项就停止并重设计。
- 重新跑 JSON/PNG parity、唯一 controller/runtime、镜像数组深比较与真实浏览器行为验收。

### 3.3 1.8.3 → 1.9.x

- 不做“只把版本号改成 1.9.x”；建立新的 host profile 或至少新的审计记录。
- 更新源码坐标：旧 `card-utils.js` 的逻辑已进入 `core-utils.js`；API、运行时、数据服务与 UI 组件的职责需要重新定位。
- 重新确认渲染分支：`applyDisplayRegex` 后进入 `renderMarkdown`；独立 HTML、块级 HTML、代码围栏与普通 Markdown 的路径不可按 1.8.x 经验推断。
- 重新确认模型 UI 的 DOM、代理字段、模态目标与 marker 生命周期；1.8.3 marker 仅作迁移线索，不作永久 API。
- 重新跑 iframe/sandbox、按钮桥、消息身份、父主题 owner 生命周期、流式输出与移动端尺寸验收。
- 源码矛盾时以当前函数行为与真实浏览器测试为准；旧契约保留作历史复现，不覆盖新构建事实。

### 3.4 卡数据与生成物迁移

- canonical source 放在 JSON/PNG 之外，JSON 与 PNG 视为生成物；同步必须可重复、可 dry-run、可回读。
- 若卡有镜像数组，要求深相等：条数相同远远不够，顺序、enabled、flags、元数据、正则、替换文本都要相同。
- 1.8.3 导入优先级：`source.data` 存在时先取它；正则从 `character.extensions.regex_scripts → source.extensions.regex_scripts → character.regex_scripts → source.regex_scripts` 解析；UI 模板按兼容路径归一化；世界书从 `character.character_book` 再到 `source.character_book`。
- PNG 验收必须读取 `chara` 文本块、base64 解码并与最终 JSON 比对，再分别导入 JSON 与 PNG；PNG 成功生成不等于 payload 等价。
- 测试使用本地 `/models` 与 `/chat/completions` fixture 或路由拦截；任何 API key、Authorization、Cookie、私有模型列表、真实请求/响应体都不得进入卡、报告、截图或 skill。

## 四、关键铁则

1. **先判版本，后改代码** — 版本号、截图和相似按钮都不足以证明契约；先以源码指纹、运行时签名、结构计数和行为断言定宿主。
2. **1.8.1 静态模式与 1.8.3+ 三槽位不可混用** — 旧文字选择器、旧按钮假设和新 `chatModelSlots`/`quickModels` 不得同时进入一套主题。
3. **1.8.3 槽位身份来自索引** — 槽位 1/2/3 是结构契约，不能从模型名、颜色类或页面上“第几个圆按钮”猜测。
4. **空槽必须保持原生禁用** — `未配置`、`disabled`、不可改模型状态三者必须同时成立；主题不得用视觉装饰替代原生语义。
5. **有效槽点击后弹窗不自动关闭** — 关闭行为属于宿主事件链；主题与父控制器不得偷偷改写。
6. **聊天活动槽与弹窗编辑槽分离** — 一个表示当前生成模式，一个表示草稿写入目标；不得共用 active 状态。
7. **推理默认空值是索引 5** — 不得把空串误判成“关闭”索引 0；六档映射必须逐项验收。
8. **范围控件必须精确识别** — 推理与温度按 `min/max/step/aria-label` 断言；不能用跨页面通用类名单独定位。
9. **先结构断言，后加 marker** — 节点缺失、重复或歧义时阻断；不要用宽松 fallback 把漂移宿主伪装成通过。
10. **marker 必须 namespace 化且可逆** — `markOwned` 拒绝他人所有权，`setAttrIfChanged` 防 churn，销毁时只清理自己的标记。
11. **主题只能改变呈现，不得改模型语义** — 不模拟点击、不写 `settings.model`、不移除 `disabled`、不替换草稿数组、不新增模型列表。
12. **父主题必须根作用域化** — 所有规则都挂在宿主根属性与 namespace 下；禁止裸 `body`、`button`、通用颜色工具类覆盖全站。
13. **不预设 UI 视觉** — 本 skill 不提供色值、配色、色板或阴影推荐；只提供 CSS 变量占位，实际色值从本卡自己的视觉基调取。
14. **升级不是改版本号** — 1.8.1→1.8.3、1.8.3→1.9.x 都必须按新宿主重新取证、迁移、同步、验收。
15. **源码漂移必须停产归档** — 关键 hash、sandbox、按钮桥、模型表面、消息身份或结构计数矛盾时，建立新的版本画像，不削弱断言迎合旧主题。
16. **canonical source 优先于生成物** — 先改外部维护源，再 deterministic sync；JSON/PNG 只作生成结果，不把生成物当唯一编辑面。
17. **镜像字段要求深相等** — 正则/UI 镜像不仅要同条数，还要同顺序、值、启用状态、flags、元数据、模式与替换文本。
18. **JSON 与 PNG 必须双端 parity** — 读取 PNG `chara` payload、解码、比对最终 JSON，并分别导入干净会话；不能用文件能导入或图片能打开代替一致性证明。
19. **测试隔离真实凭据** — 模型选择器与父主题行为用本地模型 ID、fixture 或拦截验证；禁止持久化密钥、Cookie、私有模型清单与真实响应。
20. **行为证据优先于截图** — 截图只能证明外观；槽位回写、fallback、全空保留旧模型、弹窗开关、disabled 交互与流式按钮链必须有状态或事件证据。

## 五、源码坐标（函数名优先）

> 行号是对应版本参考文件的辅助坐标，随构建漂移；引用行号时必须连同版本写出，不得把旧行号当永久 API。

### 1.8.3

- `getRphub183Proxy(doc)`、`assertRphub183Base(doc, win)`：`rphub-183-contract.md:103/108（1.8.3）`，用于根代理与基础运行时签名。
- `window.triggerSlash(text)` 与宿主生成链：`rphub-183-contract.md:326-347（1.8.3）`；空命令返回、生成中拒绝、写入 `chatHistory`、next tick 后进入 `generateResponse`。
- `setAttrIfChanged(node,name,value)`：`rphub-183-model-selector.md:303（1.8.3）`；`markOwned(node,marker,namespace)`：`:308（1.8.3）`。
- `isReasoningRange(input)`、`isTemperatureRange(input)`、`directPanelFor(outer,descendant)`：`rphub-183-model-selector.md:329/334/338（1.8.3）`。
- `getRootProxy(doc)`、`annotateRphub183ModelUi(doc,namespace)`、`clearRphub183ModelUiMarks(doc,namespace)`：`rphub-183-model-selector.md:346/350/589（1.8.3）`。
- `RPH183_MODEL_ATTRS`：`rphub-183-model-selector.md:264-288（1.8.3）`；只作本版本注释命名参考，不能跨版本硬编码为宿主公共 API。

### 1.8.1

- `window.triggerSlash(text)`：`rphub-181-contract.md:141（1.8.1）`；验证 iframe 到 parent 的按钮桥，不代表 1.8.3/1.9.x 的完整实现相同。
- `currentCharacter`、`chatHistory`、`data-chat-index` 的身份核验：`rphub-181-contract.md:162-195（1.8.1）`。
- 旧版宿主升级审计入口：`rphub-181-contract.md:301-328（1.8.1）`；脚本顺序、归一化、sanitizer、iframe、height observer、`triggerSlash`、`isGenerating`、`generateResponse`、消息索引与 owner 生命周期都要重审。

### 1.9.x

- `applyDisplayRegex` → `renderMarkdown`：`runtime-services.js`（1.9.x 主线）；用于重新确认独立 HTML、块级 HTML、代码围栏与普通 Markdown 的分支，不沿用 1.8.x 的 `startsWithBlockHtml` 假设。
- `normalizeRegexScript`、`normalizeWorldInfoEntry`：`core-utils.js`（1.9.x 主线）；旧 `card-utils.js` 逻辑已并入此文件。
- `resolveWorldInfoEntries`、`buildContext`：`data-services.js`（1.9.x 主线）；世界书注入位置、深度与消息角色必须按当前实现复核。
- `generateResponse`、`parseCot`：`api-utils.js`/`runtime-services.js`（1.9.x 主线，按当前构建定位）；生成与流式 CoT/正文解析不可由旧版按钮链推断。
- `worldInfoKeyMatchesText(text,key)`：`data-services.js:568（1.9.x，2026-09 实测坐标）`；其扫描面与正则成本属于当前主线行为，具体行号随构建漂移。
- `score` 计算与 order 排序：`data-services.js:614/618（1.9.x，2026-09 实测坐标）`；只把函数行为当契约，行号仅作版本化注脚。

## 六、最小验收闸门

- [ ] 目标版本由源码或运行时签名证明，而不是只看版本文字。
- [ ] 1.8.1 不残留在 1.8.3/1.9.x 活跃主题中；1.8.3 marker 不被当成 1.9.x 永久 API。
- [ ] 聊天弹窗、设置入口、完整模型弹窗分别验证；聊天活动槽与草稿编辑槽不混淆。
- [ ] 空槽原生 disabled、有效槽回写、弹窗保持打开、全空保留旧模型均有状态证据。
- [ ] 父页面、消息 iframe、变量 UI iframe 分层定位；sandbox、按钮桥、高度与 owner 生命周期通过。
- [ ] 父主题根作用域 + namespace 作用域完整；没有预设色值，CSS 只引用本卡变量。
- [ ] canonical source、JSON、PNG 三端同步；镜像字段深相等，`chara` payload parity 通过。
- [ ] 使用本地 fixture；无凭据、私有模型列表、真实响应体残留。
- [ ] 任一关键结构漂移都停止生产并建立新版本契约。

> 来源、署名与免责声明见 [CREDITS.md](../../CREDITS.md)
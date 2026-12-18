---
name: rph-release-gate
description: RP-Hub 角色卡交付前的正向门禁：管结构、字段、世界书、正则、UI、父主题、开场白、按钮、生命周期与流式验收；在卡刚做完、准备交付、上线或发出去之前使用。⚠️本 skill 不负责已经坏了之后按症状找根因：那是 rp-pitfalls 的横切错题索引；本 skill 面向还没坏/刚做完的主动逐项验收。触发词（用户真实说法）：交付前／验收／检查清单／上线／发出去之前／按钮点不动／流式／加载顺序／怎么验。
---

# RP-Hub 交付门禁

## 0. 使用边界

这不是制卡教程，也不是故障复盘表。默认对象是“刚做完、尚未交付”的卡；目标是把“看起来完成”变成“结构、渲染、交互、运行期与证据都通过”。

- **主动门禁**：按块逐项验证，发现问题就阻断交付；不要用截图观感代替结构与运行期证据。
- **故障分流**：已经出现具体坏相（空白、主题冲突、变量不更新、按钮无响应、流式闪烁等）时，先去 `rp-pitfalls` 按症状找根因；修完再回到本 skill 重跑门禁。
- **实现分流**：正则语法细节归 `rp-regex`，世界书架构归 `rp-worldbook`，机制是否生效归 `rp-card-mechanics`，UI实现归 `rp-ui`，工具链与批量重建归 `rph-toolchain`，版本契约归 `rph-version-contract`。
- **视觉边界**：本 skill 不预设 UI 样式、配色、色值或色板。所有视觉值只能写成 CSS 变量占位，例如 `var(--card-panel-bg)`、`var(--card-text)`、`var(--card-accent)`；变量的实际值必须从本卡自己的视觉基调取，并在目标宿主的最终合成背景上验收。

## 1. 交付前自动化门禁与反向警示

> **先跑脚本，不靠嘴说**：交付前先执行 `validate_wangchuan_entry.py --card 成品.json`、`verify_effective_content.py`（有效内容 ≥80%）与 `scripts/pipeline/card_audit.cjs` / `scripts/flow/regex-doctor.mjs`；单轮触发量以 **110,000 汉字** 为硬拒绝线（常驻按卡需求弹性设定）。下方各条仅作**反向警示判据（踩到即打回）**，不作为空转自检表。

### 1.1 结构门禁

- [ ] 已记录源文件、维护源、上次交付件与本次候选件的路径、版本、哈希；本次改动写在维护源，不只写进 JSON 产物。
- [ ] UI 模板多字段同步校验：四路字段（`data.uiTemplates` / `data.ui_templates` / `extensions.ui_templates` / `extensions.rp_hub_ui_templates`）内容摘要一致；jsdom 断言用第一优先字段构造。
- [ ] 已确认目标宿主版本与运行时指纹；不要混用 1.8.1、1.8.3、1.9.x 的选择器、渲染分支或注入假设。
- [ ] 卡的顶层结构符合目标规范：`spec`、`spec_version`、`data`、`extensions` 关系完整；JSON/HTML/JS/CSS 可解析。
- [ ] 需要同步的镜像已深度一致：正则 `replacement/replaceString`、UI 模板镜像、JSON/PNG `chara` payload、源模块与生成产物。
- [ ] 没有旧 namespace、global key、style id、root attribute、运行时版本或重复 loader 继续 active；兼容残留若必须保留，必须明确 disabled/no-op。
- [ ] 交付目录只放最终件，不混入日志、截图、源码、密钥、测试报告或临时文件；JSON/PNG 同名成对。
- [ ] 交付前重跑检查，而不是复用制作中间态的“已通过”结论。

### 1.2 字段门禁

- [ ] 正则脚本字段完整且语义正确：`enabled`、`placement`、`markdownOnly`、`promptOnly`、`regex`、`replacement`；禁用使用 `enabled: false`，不要只写 `disabled: true`。
- [ ] `replacement == replaceString`；修改后同步两字段、重新封装 PNG，并回读 PNG 内嵌 JSON。验收三查：双字段一致、本轮新指纹存在、旧内容指纹为零。
- [ ] `placement` 按 RP-Hub 约定验收：`1=User`、`2=AI`；检查模式与脚本实际目标一致。
- [ ] `markdownOnly` 与 `promptOnly` 不得同时为真；两者均未设时，确认平台默认行为是否符合本卡意图。
- [ ] 世界书条目的 `id` 唯一、`group` 非空、`enabled` 状态正确、`priority/order` 完整；`order` 唯一且保留足够间隔。
- [ ] `position` 使用目标平台合法值；`at_depth` 同时检查 `at_depth/depth`，不要只改位置不补深度。
- [ ] 所有工坊扩展字段、UID、作用域、预算、溢出告警等在 Diff/重建/导出后仍存在；不得因替换整个对象而静默丢失。
- [ ] UI 变量契约三处一致：初始状态、变量 schema/枚举、模板显示位/快照区；删除显示位时同步清理或迁移其数据源。
- [ ] 不把变量名、运行时注释、自指说明塞进普通正文；正文与 `magia_data`、UI 更新块、幕后协议分离。
- [ ] PNG `chara` payload 与交付 JSON 等价；读取侧双字段兼容不可被误当成导出侧可以混写。

### 1.3 世界书门禁

- [ ] 每条按需条目都能回答：AI 在真正需要它之前，触发词是否已经自然出现在扫描窗口？若不能，判定为自指死键。
- [ ] 非 constant 条目检查：键非空、`scanDepth != 0`、扫描窗口足够覆盖触发源；`scanDepth` 未配不等于全楼扫描，确认默认窗口。
- [ ] constant 条目确认不依赖键；位置、顺序与每轮预算符合用途，格式规范类常驻条目不误用深度注入。
- [ ] 键以 AI/玩家会自然写出的短实体、场景词、事件词为主；非专有名词避免长字面短语，正则分支也检查是否拆短。
- [ ] 同一 key 不被多个无关条目重复挂载；角色名、状态名、契约字段名不得形成每轮大扇出或伪常驻。
- [ ] 条目位置、order、深度、概率、正则键与输出契约相互对齐；不要只验证“写进了 JSON”，要验证“会在需要的时刻取用”。
- [ ] 阶段/状态推进链完整：ID 唯一、跳转目标存在、重命名后全部引用同步、链条首尾可达；span 在规定数据块之后。
- [ ] 角色、地理、事件与推进规则不靠“AI 先输出代码、下一轮再触发”的间接链；优先用直接关键词或同级可注入约束。
- [ ] 世界书正文、变量格式、契约槽位值、承接正则的 `$1` 等逐字对齐；不得存在两套互相竞争的变量协议。
- [ ] 对大条目做预算与触发密度抽样；发现每轮拉取过多时先查键扇出、近义键、常驻误配，不以删门禁降标准解决。
- [ ] 内容去重：按 md5 比对条目正文，重复组必须为 0；去重时保留名字最完整的一条并合并 keys。
- [ ] `order` 撞号必须为 0：同位置内 order 唯一、升序、间隔 ≥20；跨类别分带且带间留足余量（条目数 × 10）。
- [ ] `name` 与 `comment` 一致：不一致时以 comment 为准覆盖，并全卡反搜旧名残留。
- [ ] `enabled`、`scanDepth` 显式写：字段缺失会回退宿主默认值（scanDepth 默认仅 2 楼），不允许留 null。
- [ ] 节点码唯一：全卡形如 `[A-Z]{2,5}-\d+` 的键无重复，正文标签、主线条目、状态补丁、开场白选择器四处指向同一个码。
- [ ] 协议级常驻（格式约束、思维链、信息边界、战力裁定）位于 `system_top`；`before_char` 是中段，不放「必须每轮生效」的内容。
- [ ] 卡面元信息与卡一致：`character_version` 最新、`tags` 不堆历史版本号、`description` 里的数量（角色数、条目数）与实物相符、`creator_notes` 最前面记着本版改动。

### 1.4 正则门禁

- [ ] 模式 A 的容器、FB、开场白相关正则都具备整段处理所需的 `(?=>?)` 或等价 DIRECT 条件；模式 B 的标记含 `<>`，避免把两种模式混验。
- [ ] 正则执行顺序明确：容器优先，FB 在完成渲染后注入，NAI 画图脚本留在末端；每个脚本的 `index/placement` 与目标一致。
- [ ] CSS 中 CJK 字符已按平台要求处理，避免高亮正则误匹配类名；不把视觉基调硬编码进门禁文档，具体值从本卡 CSS 变量取。
- [ ] 流式期间标签尚未闭合、Protection 分片尚未完整时，正则不会制造空白容器、重复 iframe 或不可恢复的半截 UI。
- [ ] 脚本中没有平台禁用的内联事件；iframe 高度交给平台已有 shim/单向同步，未手写会互相争夺的 `body/html height`。
- [ ] 未混入 SillyTavern 残留字段或冲突别名；导入别名只在转换层使用，不与规范字段产生双写分裂。
- [ ] 对每个关键正则做真实卡片内容回归，而不是只拿几条手写样例证明“看起来能匹配”；修改触发键时要求零丢失、零新增或有明确授权差异。
- [ ] 脚本抽取后通过语法检查；HTML 实体、srcdoc 双重实体、Unicode 转义均在解码后的形态下复核。

### 1.5 UI 门禁

- [ ] 先标记每个控件是本地控件还是叙事动作：本地 tab/折叠/筛选/关闭不放 `data-slash`；叙事按钮才使用非空、已转义的 `data-slash`。
- [ ] UI 三种实现方式没有混用到无法判断数据源的状态：变量 UI、正则 UI、世界书 UI 各自的更新通道明确。
- [ ] 变量/模板、快照区、初始状态三处联动完整；UI 更新块遵循目标模板数量对应的协议，不能把包装对象误当成变量值。
- [ ] 面板、详情、编辑器、工具、Thinking、管理器、模型选择器等所有可见状态都测到；不能只测当前卡片或默认展开态。
- [ ] 所有交互状态均检查：base、hover、focus-visible、pressed、checked、unchecked、disabled、generating、blocked；文本、图标、边界与控件都在最终合成背景上可辨识。
- [ ] 视觉值只引用本卡变量，例如 `var(--card-panel-bg)`；不在本 skill 中提供默认颜色。实际变量值必须从本卡自己的视觉基调取，并以目标宿主的 computed style 复核。
- [ ] 开场白和变量 UI 的桌面/移动布局都测：内容不被裁切、不依赖不必要的嵌套滚动、长文本可换行、关闭/返回控件保持可达。
- [ ] 无黑屏、白屏、遮罩遮挡、主题串卡、装饰层拦截点击、固定层污染组件截图等现象；若为已有故障，回到 `rp-pitfalls` 诊断后再重跑。

### 1.6 父主题门禁

- [ ] 父主题是版本化运行时集成，不是散落在卡内的无主 CSS；namespace、global key、style id、root attribute、owner marker、工具 key 全部同源。
- [ ] CSS 规则带本卡 namespace/root 作用域；卸载只需移除本卡持有的根属性与 style，不污染其他角色或宿主页面。
- [ ] host discovery 有有限跳数、同源异常保护与目标宿主签名；不假设 immediate parent 就是宿主，也不允许无界 `while(parent)`。
- [ ] 1.8.3 的模型选择器三种表面分别完成结构标注、状态验证与写回验证；不拿 1.8.1 静态选择器或通用类名兜底。
- [ ] owner 由 `claim/release` 管理；变量 UI 关闭只释放自己的 owner，不得提前销毁全局主题；最后一个 owner 消失才完整卸载。
- [ ] 新旧版本、旧注释、旧 style、旧控制器、旧 localStorage key 均已扫描；目标卡只保留一个 active 运行时。
- [ ] 主题、工具、开场白和普通消息的宿主边界清楚；加载器与普通消息自愈桩若成对存在，必须成对迁移与验收。

### 1.7 开场白门禁

- [ ] 开场白 replacement 与 replaceString 同步，修改后用新建聊天验证；旧首条消息缓存不能作为“已更新”的证据。
- [ ] 开场白容器与普通消息容器的匹配边界明确，不会重复注入或把开场白误当普通正文。
- [ ] 开场白 HTML/iframe 的根节点、主内容、关闭/选项控件都能在真实宿主中完成初始化；脚本未执行到绑定点时不算通过。
- [ ] 需要整段 HTML 的开场白满足目标渲染分支；不依赖 CSS animation 结束回调，关键跳转用可验证的时序控制。
- [ ] 首个子元素不会被宿主 resetStyle 误处理；高度由平台/单一所有者传播，未手写多层互相覆盖的高度。
- [ ] 新会话中至少走通一条开场白动作链：点击 → 命令 → 用户触发消息 → 生成开始 → 本地 fixture 响应 → 助手正文完成。

### 1.8 流式门禁

- [ ] 使用本地 loopback completion/SSE fixture；不把真实模型、密钥、Cookie、私有模型列表写入证据。
- [ ] 每轮使用唯一 marker；目标助手消息通过 `marker → chatHistory index → data-chat-index` 精确定位，不用 `.last()` 猜最后一行。
- [ ] 每个流至少有足够可采样的确定性 chunk（默认不少于 8 个），并在同一会话连续跑两轮。
- [ ] 首个内容出现后无空白采样；普通 prose 内无可执行 iframe；目标行、气泡、wrapper、markdown root 不发生未授权替换。
- [ ] 目标消息 iframe 添加/移除数为零，异常高度大幅回落为零；不要用延长 transition 掩盖重建抖动。
- [ ] 生成中工具按契约隐藏，生成结束恢复；第二轮仍能恢复，不能只验证首轮。
- [ ] 中途截图必须证明仍在生成：生成状态、stop 状态、chunk 数小于最终数、marker 与 chat index 均有记录；生成已结束只能标最终态。
- [ ] pageerror、console error、未分类请求、意外外部 API 请求均为零；每条请求都有分类结论。

## 2. 按钮与交互校验

### 2.1 “按钮点不动”验收树

按以下顺序逐层证明，不要直接改 CSS：

1. **最终 DOM 有命令** — 叙事按钮的 `data-slash` 非空、已转义、不是祖先容器上的误挂载；本地控件确认没有 `data-slash`。
2. **点击目标唯一** — `closest('[data-slash]')` 命中的是预期按钮；不存在嵌套按钮与重复事件导致双触发。
3. **子 iframe 桥接一次** — child `triggerSlash` 收到一次准确命令并向 parent 委托；不替换宿主方法。
4. **宿主入口收到一次** — 记录 `triggerSlash` 入参；生成中再次点击被拒绝是预期，不是按钮坏了。
5. **触发消息只出现一次** — `chatHistory` 只新增一条 triggered user message，且带正确 user/self 语义。
6. **生成只开始一次** — `generateResponse` 只调用一次；本地 fixture 只收到一次请求。
7. **响应完成且落到目标行** — 助手正文完成，marker 可定位，不能只凭子页面 console log 宣称通过。
8. **零响应时查绑定前异常** — HTML 显示不等于 script 执行完成；抽取脚本做语法检查，并检查绑定前 DOM/API 调用是否抛错。
9. **几何阻断单独验收** — 检查目标及父级的 `pointer-events`、遮挡元素、实际 `elementFromPoint`、触控热区与 disabled 状态；不要把所有问题归因于 z-index。
10. **旧缓存单独验收** — 修改开场白或 replacement 后创建新聊天；旧消息不自动重建。

### 2.2 流式未闭合与按钮交互

- 流式尚未闭合时，正则只处理已确认的安全片段；不能把半截标签、半截 `data-slash` 或半截 JSON 当成最终 DOM。
- 对按钮命令做动态 payload 测试：引号、尖括号、闭合标签、伪 `data-slash`、脚本样文本、空白命令；命令来自结构化状态，不直接拼接未经转义的 `innerHTML`。
- 事件委托不是证据终点：要证明“委托命中 → shim 转发 → 宿主入口 → 生成 → fixture → 完成”，任一断点缺证据都不放行。
- 若核心导航全部零响应，可用最小原生 `onclick` 做保底以验证链路，但不得继续堆叠重复委托；修复后仍要回到单一事件路径。
- 本地控件与叙事动作必须分离；把 `data-slash` 放在含有本地控件的祖先上，会造成 closest-match 误发叙事命令。

### 2.3 交互验收判据

- **通过**：一次点击对应一次命令、一次触发消息、一次生成、一次本地请求；按钮在预期 blocked/generating 状态下正确不可用；结束后可恢复。
- **阻断**：命令为空/错误、桥接不达宿主、重复触发、点击实际命中遮挡层、脚本在绑定前异常、只在旧消息上看见结果、只证明 UI 显示未证明生成链。

## 3. 运行期生命周期

### 3.1 加载顺序

1. **识别宿主** — 在可执行同源 iframe 内启动；向 parent 查找但设置有限 hop；确认 `document/body/#app` 与目标版本签名。
2. **读取当前角色** — 防御性读取宿主 Vue 代理，生成稳定 `characterKey`；为空则停止，不抢占未知宿主。
3. **协商控制器** — 检查 namespace 对应 global；只有 protocol、namespace、version、characterKey、必需方法全部匹配才复用；未知对象不删除。
4. **登记 owner** — 标记 owner frame 与 character；`claim` 去重，绑定本地 `pagehide/unload` 与 heartbeat。
5. **幂等挂载** — 创建/复用唯一 style、根属性、宿主标记与必要工具节点；刷新不重复创建、不反复替换文本。
6. **受控观察** — MutationObserver 只调度 refresh；ResizeObserver 只观察影响几何决策的最小稳定目标；heartbeat 捕捉断连、切卡、输入槽替换与阻断状态变化。
7. **运行工具与 UI** — 基于状态机决定显示、停靠、隐藏、移除 slot；不要分散写多个互相冲突的 `display:none`。
8. **生成中切换** — `isGenerating=true` 时工具隐藏/slot 移除；生成结束恢复；第二轮重复验证。
9. **卸载** — owner 释放、角色切换或控制器失效时，先停机再清理；只清理自己持有的节点、属性、监听器、观察器、计时器与 global。

### 3.2 生命周期钩子

以函数名为主定位，行号只作为带版本的审计注脚；不要把旧行号当稳定 API。至少核验：

- `locateHost`（1.8.3/1.9.x 目标宿主契约，审计日期 2026-09-22）：有限跳数、同源异常保护、签名命中。
- `characterKey`（目标版本，审计日期 2026-09-22）：优先稳定 UUID/ID，空值拒绝启动，切卡后实时比对。
- `claim` / `release` / `prune`（目标版本，审计日期 2026-09-22）：owner 去重、断连清理、最后 owner 才 destroy。
- `ensureStyle`（目标版本，审计日期 2026-09-22）：单 style、namespace/character 标记、内容不变不重写、作用域根属性。
- `refresh`（目标版本，审计日期 2026-09-22）：先 prune，再核验角色，再确保样式/标记，再标注宿主，再更新工具；不得全页反复大扫描。
- `destroy(removeStyle = true)`（目标版本，审计日期 2026-09-22）：幂等；先 `stopped=true`，再清 observers/timers/tool/slot/markers/style/global；清理后验证 DOM 与 global 均无残留。
- `annotateRphub183ModelUi`（RP-Hub 1.8.3，审计日期 2026-09-22）：三种模型表面结构稳定后再标注，数量错误或歧义视为 host drift，不用宽泛 selector 硬兜底。
- `triggerSlash` / `generateResponse`（RP-Hub 1.8.3/1.9.x，审计日期 2026-09-22）：空命令与生成中拒绝、触发消息入历史、next tick 后生成、fixture 一次请求。
- `parseCot`、`renderMarkdown`、`processRegex`（RP-Hub 1.9.x，审计日期 2026-09-22）：流式拆分、正则处理、正文渲染分支与未闭合容忍；函数名稳定优先，行号必须标明对应版本/审计日期。

### 3.3 状态时序验收

运行期必须记录并验证以下状态，而不是只看最终截图：

```text
稳定 owner       -> controller=1, style=1, owner=1
增加变量 owner   -> 同一 controller, style=1, owner=2
重复 refresh     -> owner=2, style/root mutation 不增长
关闭变量 UI     -> 只释放变量 owner, owner=1, theme 仍在
开始生成         -> tool visible=false, slotPresent=false
生成结束         -> visible=true, docked=true, slotPresent=true, blocked=false
切换角色         -> 旧 controller/style/tool/markers 完整移除
移除最后 owner   -> controller/style/root/slot/listeners/observers/timers 全部不存在
```

阻断面测试至少覆盖：自动图片确认、再生确认、详情/编辑器、记忆/工具设置、API provider、模型快捷弹窗、完整模型 modal、工具自身 overlay。阻断时工具应隐藏且移除 slot；关闭后恢复，不靠提高 z-index 压住宿主。

### 3.4 生命周期通过/阻断

- **通过**：owner 流程 `1 → 2 → 2 → 1 → 0`；style 始终一份；bootstrap 后稳定刷新不产生 style/root churn；切卡与最后 owner 移除均彻底卸载。
- **阻断**：重复 controller/tool、切卡后旧主题残留、变量 UI 一关全局主题消失、observer/timer 随 refresh 增长、生成结束工具不恢复、隐藏残留仍在 DOM/global。

## 4. 常见交付事故与验收判据

| 事故 | 交付前判据 | 不放行条件 |
|---|---|---|
| 改了但导入无变化 | JSON 与 PNG `chara` 回读；两替换字段一致；新指纹存在、旧指纹为零 | 只改了 `replaceString`，或只看本地 JSON |
| 视觉上通过但串卡 | namespace/style/global/root 全局只一套；切卡后旧运行时消失 | 只改版本文案，旧运行时仍 active |
| 变量 UI 关闭后主题消失 | owner 只释放自己；稳定 owner 保留时主题仍在 | 任一 owner 直接全局 destroy |
| 第二轮流式才坏 | 同 session 连续两轮；工具/目标行/iframe/高度指标第二轮仍稳定 | 只跑首轮 |
| 按钮显示但点不动 | 完整链路有一次一一对应的证据 | 只有 console log 或按钮可见截图 |
| 流式半截标签造成空白 | 未闭合阶段无空白采样、无 iframe churn，最终态完整 | 用 transition/opacity 掩盖重建 |
| 开场白改了但旧页面不变 | 新建聊天并回读双字段后验证 | 只在旧聊天里判断 |
| 父主题被宿主污染 | 所有规则带本卡 root/namespace 作用域，卸载后无本卡节点 | 裸 `body`/通用类名接管宿主 |
| 模型选择器看似正常但版本错 | 三种 1.8.3 surface 分别标注、状态、写回、阻断测试 | 使用旧 1.8.1 静态 selector 兜底 |
| 交付目录污染 | 只有同 basename JSON/PNG；payload 与哈希一致 | 目录中混入日志、截图、源码或密钥 |
| 门禁全绿但观感不对 | computed style、最终合成背景、桌面/移动几何与截图双证据 | 只验字符串，不验渲染 |

## 5. 关键铁则

1. **先确认宿主版本，再开始验收** — 1.8.1、1.8.3、1.9.x 的渲染分支、模型表面与生命周期假设不能混用；版本不明或指纹漂移，停止交付。
2. **门禁验收的是交付件，不是制作期中间态** — 交付 JSON/PNG 必须独立回读、重算哈希、重跑结构与运行期检查。
3. **函数名优先，行号必须带版本** — 以 `processRegex`、`renderMarkdown`、`triggerSlash`、`generateResponse` 等函数名定位；任何行号都写明 RP-Hub 版本/审计日期，禁止把漂移行号当契约。
4. **正则双字段必须同源** — `replacement` 与 `replaceString` 不一致时，不管截图多像都不放行；PNG 回读也必须一致。
5. **正文、数据块、UI 更新块分层** — 正文不写变量名和幕后协议；变量状态只从规定通道更新，不能靠“看起来像 JSON”蒙混。
6. **世界书条目必须在需要前可被取用** — AI 需要某词才能生成的产物，不得反过来用该产物词做唯一键；每条按需链都做时序判定。
7. **键的验收以自然命中为准** — 短实体、场景词、事件词优先；长非专名、元词、自指词、角色名扇出都要阻断或给出明确证明。
8. **整段正则必须尊重 Protection 与流式边界** — `(?=>?)`、DIRECT 条件、未闭合容忍、脚本顺序必须在真实内容与流式样本上共同验证。
9. **本地控件不走叙事桥** — tab、折叠、筛选、关闭、详情切换不放 `data-slash`；只有确实要发叙事命令的按钮才进入宿主生成链。
10. **一次点击只能产生一次生成链** — 一个点击、一个命令、一个 triggered user message、一次 `generateResponse`、一次 fixture 请求、一个完成的助手响应；重复即阻断。
11. **稳定 owner 承载运行时** — 不把全局 controller/tool 塞进每个流式普通正文；普通 prose 应保持 display-only，避免每个 chunk 重建 iframe。
12. **owner 归属决定销毁时机** — 释放一个 owner 不得提前全局卸载；只有 prune 后 owner 数为零才 destroy，切卡则无条件卸载旧角色运行时。
13. **观察器只调度，刷新要幂等** — MutationObserver/ResizeObserver 不负责大规模同步改写；refresh 不新增 observer/timer，不制造 style/root churn。
14. **工具阻断靠状态机，不靠层级硬压** — 生成、宿主 modal、详情、编辑器、工具自身 overlay 等阻断面出现时隐藏工具并移除 slot；关闭后按状态恢复。
15. **交互必须证明桥接到宿主** — “按钮显示”或“子 iframe 打了日志”都不够；必须证明 child shim、parent `triggerSlash`、触发消息、生成、fixture、最终正文全链路。
16. **流式必须用唯一 marker 定位** — `chatHistory index` 与 `data-chat-index` 是身份依据；不用 `.last()`、视觉最后一行或猜测行号。
17. **流式未闭合不等于最终态** — 半截标签、半截 JSON、半截命令只做安全容忍处理；不得提前生成可执行 iframe 或破坏正文。
18. **两轮比一轮更接近真实门禁** — 工具、owner、观察器、消息身份与高度在第二轮才暴露的泄漏必须被捕捉。
19. **视觉验收看最终合成背景** — 文本、图标、边界、透明层与状态都在本卡自己的视觉基调和宿主合成结果上测；本 skill 不提供默认颜色，实际值只从本卡 CSS 变量取。
20. **截图与 computed style 是两类证据** — 全宿主截图证明真实叠加关系，组件截图证明细节；computed style/几何/状态记录证明不是偶然观感。
21. **任何未分类请求、错误或密钥候选都阻断** — 先分类并清除/授权；不要把 fixture 环境问题隐藏成“无关噪声”。
22. **新 baseline 不覆盖旧 baseline** — 每次冻结使用新 ID；临时清单先验证再原子落盘，二次创建应明确拒绝覆盖。
23. **交付目录最小化** — 最终目录只保留同 basename 的 JSON/PNG；PNG payload、JSON 哈希与验证目标完全一致。
24. **门禁不能因不方便而删除** — 新问题应新增阻断布尔值与证据，不得为了让结果全绿而删检查项。
25. **时间压力不构成豁免** — 缺桌面/移动任一会话、缺第二轮、缺全链路证据、存在任一阻断项，都不交付。

## 6. 最终放行模板

```text
目标卡/版本：
宿主版本与指纹：
维护源与交付件：
JSON/PNG 哈希：
JSON/PNG payload 一致：是/否
正则双字段一致：是/否
世界书触发/位置/深度/链路：通过/阻断
UI 三处变量契约：通过/阻断
父主题 namespace/owner/lifecycle：通过/阻断
开场白新会话链：通过/阻断
按钮链：1 click -> 1 command -> 1 generation -> 1 fixture request -> 1 response
流式：每会话两轮；marker 定位；空白/iframe churn/大幅回落：
JSON desktop/mobile：
PNG desktop/mobile：
错误/请求/凭据扫描：
阻断问题布尔值：全部 false / 未通过
最终目录：仅 JSON + PNG / 不合格
放行结论：PASS / STOP
```

> 来源、署名与免责声明见 [CREDITS.md](../../CREDITS.md)

## 参考文件

- [11-checklists.md](references/11-checklists.md)：检查清单合集
- [button-and-stream-validation.md](references/button-and-stream-validation.md)：Button and Stream Validation
- [delivery-and-troubleshooting.md](references/delivery-and-troubleshooting.md)：Delivery and Troubleshooting
- [lifecycle-and-runtime.md](references/lifecycle-and-runtime.md)：Lifecycle and Runtime

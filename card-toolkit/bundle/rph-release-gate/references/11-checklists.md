# 检查清单合集

## 概述

本文档汇总 RP-Hub 角色卡开发全链路的检查清单，涵盖上线前检查、调试排查、世界书质量、Python 脚本规范、宣传页发布等场景。每项清单均来自实战踩坑验证。

---

## 一、上线前检查清单

### 模式 A（多脚本渲染）— 13 项

1. ☐ 容器正则有 `(?=>?)` — 绕过 Protection 分片，避免每个碎片各生成容器
2. ☐ FB 正则有 `(?=>?)` — 避免 FB 注入 `<!DOCTYPE>` 在 `<style>` 前，导致渲染判定失败走 marked.parse
3. ☐ 开场白正则有 `(?=>?)`（或标记本身含 `<>`）
4. ☐ CSS 中 CJK 字符已转义为 Unicode（如 `\006A31`）— 防止高亮正则匹配 CSS 类名
5. ☐ 禁用脚本设了 `enabled: false`（不只是 `disabled: true`）— 平台只检查 `enabled === false`
6. ☐ placement 方向正确（1=User, 2=AI）— 与 SillyTavern 相反
7. ☐ 容器脚本是 index 0 — 执行顺序优先
8. ☐ FB 是最后一个脚本 — 在所有渲染完成后注入
9. ☐ 无 `min-height` — 空容器有高度会占位
10. ☐ 无多余字段（`findRegex`/`id`/`scriptName`）— SillyTavern 残留，RP-Hub 不需要
11. ☐ 世界书地理条目用中文关键词（不用代码触发）— 直接触发比间接代码更快更稳
12. ☐ 变量清单统一在一个条目中定义 — 两个条目各定义一套格式会冲突
13. ☐ 正文与 magia_data 完全分离 — 正文中禁止出现变量名
14. ☐（1.8.3）含内联 JS/JSON 的 replacement 以 `<!DOCTYPE html>` 或 `<div>` 开头 — 触发 `isStandaloneRenderedContent` 跳过文风过滤，防止逗号被误删
15. ☐（1.8.3）无 `onload`/`onmouseover` 内联事件 — DOMPurify `FORBID_ATTR` 已禁用，改用 `onclick` 或外部 `<script>`
16. ☐（1.8.3）未手写 `body { height: ... }` — 平台 `scriptShim` 会自动遍历 `body.children` 写 `frameElement.height`
17. ☐ **每个正则脚本 `replacement == replaceString`**（两字段并存时引擎只读 `replacement`，app.js L3249）— 修改后必须同步双字段再重封装 PNG；对 PNG 内嵌 chara JSON 验收三查：双字段一致 / 本轮修改指纹（版本水印、新字体栈等）存在于 replacement / 旧内容指纹（旧注释、`&#x` 实体、旧字体栈）在 replacement 中为 0。症状特征：交付文件逐项验证存在但设备"毫无变化"、换浏览器换设备复现、版本水印不出现。工具：`${DSH_HOME}/工具_正则双字段对齐.py`（详见 03-card-data-model.md 双字段章节）

### 模式 B（自包含应用）— 6 项

1. ☐ 标记字符串含 `<>`（如 `<<<Typhoon>>>`）— 天然 DIRECT 模式，不需要 `(?=>?)`
2. ☐ 应用 HTML 通过 DOMPurify（script/style/div/span 允许）
3. ☐ 应用使用 IIFE 封装 — 避免变量污染父页面
4. ☐ localStorage key 唯一 — 避免与其他卡片冲突
5. ☐ 应用内变量解析后从显示文本剔除 — 不能把变量原文显示给用户
6. ☐ 场景切换用直接关键词 — 不用间接代码触发

---

## 二、踩坑全记录（24 条）

| # | 问题 | 根因 | 解决 |
|---|---|---|---|
| 1 | 多个空白容器 | Protection 分片，每个碎片各生成容器 | 正则加 `(?=>?)` |
| 2 | 容器只有顶部一小块 | FB 注入 `<!DOCTYPE>` 在 `<style>` 前，渲染判定失败走 marked.parse | FB 正则也加 `(?=>?)` |
| 3 | 高亮破坏 CSS | 高亮正则匹配 CSS 类名中的 CJK 字符 | CSS 用 Unicode 转义 `\006A31` |
| 4 | disabled 不生效 | 平台只检查 `enabled`，不检查 `disabled`（normalizeRegexScript 反转后 delete） | 改用 `enabled: false` |
| 5 | Placement 方向反 | RP-Hub 1=User 2=AI（与 SillyTavern 相反） | 注意方向 |
| 6 | 空容器有高度 | CSS 设了 min-height | 移除 min-height |
| 7 | 多余字段干扰 | SillyTavern 格式残留 findRegex/id/scriptName | 移除多余字段 |
| 8 | 地理更新延迟 | 间接代码触发机制（AI 输出代码 → 代码触发子条目） | 改为直接关键词触发 |
| 9 | 变量格式冲突 | 两个条目各定义一套 magia_data 格式 | 合并为统一变量清单 |
| 10 | 开场白不套容器 | 容器正则未排除开场白标记 | 加 `(?!...akaglitz)` 负向断言 |
| 11 | FB 重复注入 | 缺少去重机制 | 正则负向断言 + 运行时 DOM 清理 |
| 12 | 选项无法点击 | onclick 绑定方式不对 | 使用 `window.triggerSlash` + textarea 降级 |
| 13 | NAI 画图正则执行太早 | 未排在最后 | processRegex 自动 sort 到末尾，确认 scriptName 为"NAI画图正则" |
| 14 | markdownOnly/promptOnly 冲突 | 两者皆 true | 互斥：强制 promptOnly=false；都未勾默认 userOnly=true |
| 15 | **修改正则后设备上毫无变化（乱码/旧UI依旧，换浏览器换设备复现）** | **双字段分裂**：卡内同时存在 `replacement` 与 `replaceString`，引擎 `hasOwnProperty('replacement')` 恒真 → 永远读旧的 `replacement`，修改者只改了 `replaceString`（实战实锤：旧 replacement 残留数百处 HTML 实体） | 修改后强制 `replacement = replaceString` 并重封装 PNG；对 PNG 内嵌 JSON 验收三查（一致/新指纹在/旧指纹灭）；工具 `${DSH_HOME}/工具_正则双字段对齐.py` |
| 16 | **正文字体不跟随系统设置** | **字体栈多层藏匿**：只改 UI 模板 CSS 变量定义（`--font-sans`）无效——更高优先级的硬编码 `font-family`（`!important` 覆盖规则、iframe 内联 style、各正则脚本 replacement 里的 monospace/Share Tech Mono/Georgia/-apple-system 栈）才是真因 | 全层扫描：UI 模板 + 全部正则脚本的所有 `font-family` 声明，头部统一 `system-ui`/`ui-monospace`/`var()`/`inherit` 白名单；改完双字段同步 + PNG 回读字体头部验收 |
| 17 | 选中态/高亮文字白字看不清 | 主题覆盖平台 utility 类（`.bg-primary-500` 等）时用了低对比组合（金底白字 ≈1.9:1） | 覆盖平台类必须保正文对比度 ≥4.5:1，选中态实测验收 |
| 18 | 删功能条目组时删错/删漏 | 按内容关键词搜索删除：keys 正则里的字面词（剧情语境）会**误命中**无关条目；混名区会**漏删**；`insertion_order` 多语义区共存（同段 order 承载多类条目） | 按 comment 前缀精确匹配增删；删后验证相邻区条目数不变 |
| 19 | 减配版（健康版）切出逻辑断裂/代码石山 | 直接大删大改正题脚本，破坏无关系统引用 | **精准切割四刀法**：①数据数组清空保骨架与下游引用 ②删功能输出行 ③推流键替换为健康键 ④入口置空失效；无关系统（登录动画/发送链/父主题注入）零触碰 |
| 20 | 迁移进化基线后普通消息主题丢失 | 只搬父主题加载器（完整HTML消息），没搬自愈桩（普通消息保活） | 加载器+自愈桩**成对迁移**（regex 触发条件互补：前者带捕获回填、后者负向断言） |
| 21 | 深度注入条目不生效 | 只改 position 未给深度值，或缺双字段 | `position=at_depth` + `at_depth/depth` 双字段同值 + 保留 selective 蓝灯触发 |
| 22 | 删 UI 面板区块后变量静默丢失/推流告警 | 面板显示位删了但快照区键/状态键还在（或反之）——三处不同步 | 变量三处联动增删：`initialVariableState` + 快照区 `<i data-k>` + 面板显示位 |
| 23 | 改了 UI 模板但用户真机纹丝不动（本地测试全绿） | 卡内多份 UI 模板字段分叉，宿主按位阶短路只读 `data.uiTemplates`（第一优先），extensions 份永远轮不到——build 只 patch 一份即分叉，十四版本静默不发作（笼中金丝雀 v6.119~131 实案） | 四路字段同步（`data.uiTemplates`/`data.ui_templates`/`extensions.ui_templates`/`extensions.rp_hub_ui_templates`）＋断言用第一优先字段跑＋交付前内容摘要复检（禁用长度判断，同长≠同内容），参考 `sync_ui_fields.py` |
| 23 | node --check 误报脚本语法错 | 脚本内嵌 HTML 实体（`&quot;` 等）未解码；iframe srcdoc 是双重实体 | 先 `html.unescape`（srcdoc 双重解码）再校验 |
| 24 | 文本扫描"0 命中"但功能实际存在 | 中文文案在 JS 里以 `\uXXXX` 转义存在（如 `\u751F\u6548`=生效），字面搜索漏检 | 解码后扫描或双形态（字面+unicode转义）搜索 |

---

## 三、黑屏问题排查清单

| 症状 | 原因 | 诊断 | 修复 |
|------|------|------|------|
| 页面全黑/半透明遮罩 | 装饰层 z-index:9999 | `getComputedStyle()` 检查装饰层 z-index | z-index 降为 1，加 `pointer-events:none` |
| 某页面 DOM 有内容但视觉空白 | 子页面设了 `position:relative`，覆盖 .page 的 absolute | `getBoundingClientRect()` 返回 `top=633` | 删除子页面的 `position:relative` |
| 两个页面同时显示/卡在半透明 | 快速连点导致动画未完成就切换 | 检查 `isTransitioning` 变量 | 加 `isTransitioning` 锁 |
| 修改 CSS 后无变化 | `file://` 协议缓存严重 | 改用 HTTP 服务器 | URL 加 `?v=N` 强制刷新 |

---

## 四、按钮不可点击排查清单

1. **pointer-events** — 检查元素及所有父级是否设了 `pointer-events: none`
2. **z-index 层级** — 交互元素 z-index 必须高于装饰层（装饰:1, 控件:300, 浮层:400）
3. **触控目标过小** — `min-height: 44px`，小圆点用 `padding:8px; margin:-8px` 扩大热区
4. **disabled 状态** — `btn.disabled` 检查，disabled 必须设 `pointer-events: none`
5. **移动端蓝色高亮** — `-webkit-tap-highlight-color: transparent` + `touch-action: manipulation`
6. **元素被遮挡** — `elementFromPoint(x, y)` 检查实际接收点击的元素
7. **主脚本是否执行到绑定点** — HTML 能显示不代表 `<script>` 已完整执行；抽取脚本做语法检查，并检查绑定前的 DOM/API 调用是否可能抛错
8. **开场白双字段是否一致** — 同时存在 `replacement` / `replaceString` 时必须强一致，否则会出现“改了但导入无变化”
9. **是否依赖单一事件委托** — 若启动页与所有按钮零响应，为核心导航增加最小原生 `onclick` 保底，不要继续堆叠 body/document 委托
10. **是否测试了旧消息缓存** — 开场白 replacement 修改后必须创建全新聊天；旧首条消息不会自动重建

---

## 五、世界书条目检查清单

### keys 格式

- ☐ 只含阶段编号格式（Sxx/STxx/Exx/Fxx）
- ☐ 无描述性关键词（如角色名、剧情名词等）
- ☐ 同一角色名不在多个条目的 keys 中
- ☐ 同一 key 不出现在多个条目中（防误触发）

### span 跳转

- ☐ 每个条目末尾有 `<span style="display:none;">下一阶段</span>`
- ☐ span 目标指向正确的下一阶段
- ☐ 重命名后所有指向旧名称的 span 已同步更新
- ☐ span 标签在 `</magia_data>` 之后
- ☐ span 跳转链完整无断裂（从头到尾可贯通）

### ID 与分组

- ☐ id 唯一（新增 = max + 1）
- ☐ group 不为空，归类正确
- ☐ enabled 为 true
- ☐ priority 统一（如 40）
- ☐ order 建议唯一且间隔 ≥ 20（新增取中间值；源码不校验，属维护性建议）

### 内容

- ☐ 无视角相关内容（"第三人称叙事"等已清除）
- ☐ 无多余空行（连续空行压缩为单个）
- ☐ 条目内容以 `【单元：` 开头（剧情类）
- ☐ 重要对白/判词用引号保留原文
- ☐ 正文与 magia_data 完全分离

### 推进规则

- ☐ 新案件已追加到推进规则条目的 STAGE_ORDER
- ☐ STAGE_ORDER 顺序与剧情时间线一致
- ☐ at_depth 深度值合理（system 消息不参与计数）

### 位置与深度

- ☐ position 使用合法值（system_top/global_note/before_char/after_char/at_depth/user_top/assistant_top）
- ☐ at_depth 位置有 depth 字段
- ☐ constant 条目不需要 keys（每轮自动注入）
- ☐ 非 constant 条目：键非空 且 scanDepth≠0（**sd=0=永不激活**；sd 未配=全局默认 2，确认够覆盖触发源楼层）
- ☐ 契约枚举值与键名逐字对齐；承接正则 replaceString 保留 $1
- ☐ probability 为 0-100 整数
- ☐ useProbability 与 probability 配合使用

---

## 六、Python 脚本检查清单

### 重命名操作

- ☐ 逆序处理（从最大编号开始）— 避免链式覆盖
- ☐ 用上下文标记精确定位 span（`display:none;">` 前缀）
- ☐ 不直接 replace 阶段编号（会误伤正文）
- ☐ 处理后验证 span 跳转链完整

### JSON 写入

- ☐ `ensure_ascii=False`（保留中文）
- ☐ `indent=2`（美化输出）
- ☐ 写入前备份（时间戳或描述性后缀）
- ☐ 写入后读回验证条目数
- ☐ 编码为 UTF-8

### 条目操作

- ☐ 新增条目 id = max(existing) + 1
- ☐ 批量新增时 id 递增不重复
- ☐ 补全所有必填字段（enabled/priority/position/depth/probability）
- ☐ 删除条目后检查无其他条目引用其 keys

---

## 七、宣传页发布前检查

### 功能

- ☐ 所有页面可正常切换（NEXT/PREV/圆点/TOC）
- ☐ 首页 PREV 禁用，末页 NEXT 禁用
- ☐ TOC 浮层可打开/关闭，点击条目跳转正确
- ☐ 快速连点不会导致状态错乱（isTransitioning 锁生效）

### 视觉

- ☐ 无黑屏/白屏
- ☐ 装饰层不遮挡内容（z-index:1 + pointer-events:none）
- ☐ 按钮可点击（无遮挡）
- ☐ 移动端无蓝色高亮
- ☐ 页面切换动画流畅

### 性能

- ☐ 动画流畅（1200ms 总时长）
- ☐ 无内存泄漏（页面切换不累积 DOM）
- ☐ 图片/字体加载完成
- ☐ 无 console 错误

---

## 八、CC 协作台检查清单

### 卡片数据

- ☐ extensions.rp_hub_watermark = "rp-hub"
- ☐ depth_prompt.depth 合理（默认 4）
- ☐ depth_prompt.role = "system"
- ☐ workspaceChats 7个工作区完整
- ☐ chatSettings.contextMessageLimit 合理（默认 50）

### CC_PATCH 操作

- ☐ PATCH 使用内部名（worldInfo 而非 character_book）
- ☐ op 类型合法（set/add/delete/findReplace/replaceAll）
- ☐ target.field 使用正确的内部字段名
- ☐ add 操作的 value 含完整条目结构
- ☐ findReplace 的 find 字符串精确（不误伤）

### 正则实验室

- ☐ 测试文本覆盖 user/assistant 两种角色
- ☐ 检查 Protection 分片行为是否与平台一致
- ☐ 验证 placement 过滤（1=User, 2=AI）
- ☐ 确认 NAI 画图正则排在最后

---

## 九、API 与生成检查清单

- ☐ API 端点为 OpenAI 兼容格式（`/v1/chat/completions`）
- ☐ temperature 合理（平台默认 1.0）
- ☐ stream 为 true 时处理 SSE 流式响应
- ☐ stream_options.include_usage = true（获取 token 用量）
- ☐ 预设破限配置正确（Jailbreak_Preset）
- ☐ abortController 可正常中断生成
- ☐ parseCot 正确分离 `<think>`/`<cot>` 与正文
- ☐ `<ui_template_updates>` 块格式正确（JSON 可解析）

---

## 十、角色专属生图视觉锚点检查清单

### 平台边界

- ☐ 已确认平台默认生图世界书是否存在及是否由用户手动开关。
- ☐ 未复制、改写或覆盖平台默认生图世界书。
- ☐ 未在角色专属条目中修改自动生图开关、每轮图片张数或 `image###...###` 格式。
- ☐ 外部生图预设模式下，角色卡没有主动生图指令。
- ☐ 角色专属条目与角色核心、角色事件、变量 UI 和消息正则分离。

### 用户资料

- ☐ 用户提供了角色名、作品、官方英文身份 Tag。
- ☐ 用户提供了画风、模型、预设，或明确声明沿用平台预设。
- ☐ 用户提供了基础外观、默认服装、默认构图和防漂移方向。
- ☐ 骨相体态、神态姿态和面部识别点来自用户资料或用户指定来源。
- ☐ 资料不足时没有自行补造 Tag、服装、体型、物种、武器或形态。

### 视觉稳定性

- ☐ 官方身份 Tag 位于角色提示块第一项。
- ☐ 骨相、体态和神态已转译为可见信息，不是抽象人格词。
- ☐ 核心识别点最多 2 项额外加权，未堆叠过多花括号。
- ☐ 默认表情是范围，不是永久极端情绪。
- ☐ 背面、远景、遮挡和局部构图不会强写不可见特征。
- ☐ 视觉来源白名单与当前剧情动态覆盖边界明确。
- ☐ 换装、觉醒、伪装、机械本体和皮肤按整套形态切换，不零件混穿。
- ☐ 多角色同图分别保留完整身份和视觉块，不互串属性。
- ☐ 连续图片继承未改变的外观、服装、形态、道具、地点和光线。

### 世界书工程

- ☐ 条目命名为 `【生图专用】角色名` 或同等清晰名称。
- ☐ `key/keys` 同源，`useRegex/use_regex` 同步。
- ☐ 触发匹配式只负责召回，不负责消息替换或输出生图格式。
- ☐ 已确认默认生图世界书的文本是否进入世界书扫描链，再决定触发关键词。
- ☐ 角色专属条目不会因全量常驻造成上下文预算失控。

## 十一、快速决策表

| 需求 | 推荐方案 | 关键技术 |
|---|---|---|
| 正文渲染容器 | 模式 A | `<style>` + 双层 div + `(?=>?)` |
| 对话气泡 | 模式 A | `【角色名：内容】` 正则 + CSS Unicode 转义 |
| 关键词高亮 | 模式 A | `(?<!["\>=])...(?!<["\/])` 负向断言 |
| 可点击选项 | 模式 A | `<act>` 正则 + onclick triggerSlash |
| 悬浮球面板 | 模式 A | FB 脚本 + `rp-parent-float-owner-v2` 去重 |
| 平台变量面板 | 模式 A | `rp_hub_ui_templates` + variableSchema |
| 复杂 GalGame UI | 模式 B | 单标记替换 + sandbox iframe + 应用直连 API |
| 独立状态管理 | 模式 B | localStorage + 应用内 state 对象 |
| 多场景背景切换 | 两种均可 | A: 关键词世界书 / B: `[scene:名]` 应用解析 |
| 角色专属生图视觉锚点 | 世界书资料层 | 保留平台默认生图世界书，仅增加用户提供的身份 Tag、骨相体态、神态姿态、构图和防漂移 |

---

## 十二、关键正则技巧速查

| 技巧 | 写法 | 用途 |
|---|---|---|
| 绕过 Protection | `(?=>?)` | 让正则"包含" `>`，触发 DIRECT 模式 |
| 排除开场白 | `(?!...akaglitz)` | 开场白不套容器 |
| 排除已有 FB | `(?!...rp-parent-float-owner-v2)` | 已有 FB 标记不重复注入 |
| 避免匹配 HTML 内 | `(?<!["\>=])...(?!<["\/])` | 高亮只作用于正文 |
| CSS CJK 转义 | `\006A31` | 防止高亮匹配 CSS 类名 |
| 禁用脚本 | `enabled: false` | 平台只认 enabled，不认 disabled |
| NAI 排序 | scriptName = "NAI画图正则" | processRegex 自动排到末尾 |

---

## 十三、渲染管线速查

```
正则替换 → 文风过滤(filterBlockedStyleText, isStandaloneRenderedContent 判定)
  ├─ 独立渲染 (<!DOCTYPE>/<html> 开头) → 独立 iframe 沙箱 (保真, 不经 DOMPurify)
  ├─ 块级 HTML (<div>/<style> 开头) → DOMPurify (HTML 保留)
  └─ 纯文本/其他 → marked.parse → DOMPurify (HTML 破坏)
```

### DOMPurify 白名单

| 能力 | 支持 |
|---|---|
| `<script>` 标签 | 允许（JavaScript 可执行） |
| `<style>` 标签 | 允许（CSS 可注入） |
| `onclick` 属性 | 允许（内联事件可绑定） |
| `class` / `id` | 允许 |
| `data-*` 属性 | 允许 |
| 内联 SVG | 允许 |
| FORCE_BODY | true |
| **`onload`** | **禁止**（1.8.3 `FORBID_ATTR`，须改用 `onclick` 或外部 `<script>`） |
| **`onmouseover`** | **禁止**（同上） |

### Placement 速查

| 值 | 含义 | SillyTavern 对应 |
|---|---|---|
| 1 | User 输入 | AI 输出（相反） |
| 2 | AI 输出 | User 输入（相反） |
| [1,2] | 双向 | 双向 |
| 未定义 | 默认 [1,2] | — |

---

## 十四、世界书 7 种位置速查（1.9.x；权威详情见 references/06）

| position | 激活后去哪 | 备注 |
|---|---|---|
| system_top | 系统提示词第 2 段 | system 消息内 |
| global_note | 系统提示词第 3 段 | system 消息内 |
| before_char | 角色定义**之前** | 与角色定义合成**一条 role:'user' 前言消息**（非 system） |
| after_char | 角色定义+示例**之后** | 同一条前言消息内 |
| at_depth | 独立 user 消息，depth 倒计数（只数 user/assistant） | 带 [条目名] 头 |
| user_top | **改写**最后一条 user 消息（内容前置） | — |
| assistant_top | **改写**最后一条 assistant 消息（内容前置） | 非"system 追加末尾" |

**激活三闸门**：非 constant 条目——键非空、sd≠0（**sd=null=全局默认 2，非全楼**）、probability 摇号。constant 无条件激活。注入物不进聊天记录、不自我延续。
## 世界书生成与批量作业铁律 (Iron Law WB-1)

在生成或重构世界书（Character Book）条目时，必须严格执行**分流裁定与反敷衍准则**：

### 1. 任务性质前置裁定（批量通用 vs 个性定制）
在动笔或编写脚本前，必须先分析待生成内容的本质：
- **批量通用型（规则/图谱/常量类）**：如果属于同一体系、共享上下文或规则型内容（如：战力等级表、元素反应矩阵、通用世界观常识），**优先合并为一个结构严密的总条目**，避免拆碎成几十个浅薄词条浪费检索开销。
- **个性定制型（角色核心/好感度差分/专属战法类）**：如果涉及不同独立角色的性格深度、行为动线、专属台词与好感度阶梯，**绝对禁止使用任何通用模板、抽象套话或批处理脚本机械拼接**！每一个角色都必须结合其生平经历、专属动作与独特心理层进行一对一深度创作。

### 2. 严禁模板化敷衍（反套话红线）
以下行为直接判定为废品并严厉禁止：
- 严禁在数十个角色条目末尾复制粘贴相同的抽象三句式（如“以原有经历为依据.../受到压力时强化防御...”）。
- 严禁使用毫无区分度的通用好感度模板（如“陌生：以正式称呼相待 / 挚友：偶尔直呼其名”），必须写出专属于该角色的具象化举动（如：特定邀约、专属秘密、称谓变化、破防瞬间与信物托付）。

### 3. 生成后必须闭环自检并向用户报告
每次完成世界书批量生成或重构后，Agent 必须执行自检并在最终回复中主动报告：
1. **生成方式说明**：明确汇报本次是采用了「聚合总条目」还是「逐个个性化深度定制」。
2. **去模板化自检结论**：确认无任何机械复制套话残留，确认无游戏元数据/代码黑话残留。
3. **关键细节抽样展示**：主动抽样展示 2~3 个最具代表性的角色具体内容与差分表现。

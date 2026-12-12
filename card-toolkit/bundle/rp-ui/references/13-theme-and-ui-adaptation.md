# 主题注入与 UI 窗口适配规范

## 概述

本规范覆盖 RP-Hub 1.8.x 中两个最容易出问题的 UI 层面：

1. **全局主题渲染** — 从 iframe 内向 RP-Hub 父页面注入 CSS，修改侧栏、聊天区、管理页等宿主外观
2. **开场白 UI 适配** — 首条消息中的动画、菜单、交互按钮在 RP-Hub iframe 沙箱中的可靠渲染与高度同步

> **宿主事实 vs 生产协议**：本规范明确区分 RP-Hub 源码已核对的行为（宿主事实）和为批量生产定义的约定（生产协议）。升级宿主后必须重新审计宿主事实部分。

> **1.8.3 关键变化**：
> - **文风过滤**（`filterBlockedStyleText`）：对非独立渲染内容做标点清洗，内联 JS JSON 会被误删逗号。须用 `isStandaloneRenderedContent` 保护（以 `<!DOCTYPE`/`<html>`/`<div>` 等开头）。
> - **`scriptShim` 高度同步**：1.8.3 平台注入的 `scriptShim` 会遍历 iframe `body.children` 写 `frameElement.height`。**不要手写 body/html 高度**，否则与 scriptShim 竞争导致高度抖动。
> - **DOMPurify `FORBID_ATTR`**：`onload`、`onmouseover` 被禁用；`onclick` 允许。内联事件依赖 `onload` 的代码会失效，须改用 `onclick` 或外部 `<script>` 标签。
> - **三槽位模型选择器**：1.8.3 使用三槽位 chat model 选择器（非 1.8.1 的静态 quality/balanced/fast 弹窗），详见 `rphub-183-model-selector.md`。

---

## 第一部分：全局主题渲染

### 1. 三层 document 模型

RP-Hub 的交互式 UI 不是单一 DOM，至少存在三层：

```text
RP-Hub 父页面 document
└─ assistant 消息
   └─ RP-Hub 创建的完整 HTML iframe (srcdoc, sandbox="allow-scripts allow-same-origin")
      ├─ 消息 UI 的 HTML/CSS/JS
      └─ 隐藏 owner iframe
         └─ 父主题控制器脚本
```

变量 UI 多一层：

```text
RP-Hub 父页面 document
└─ UI 模板 iframe
   └─ 模板完整 HTML
      └─ 隐藏 owner iframe
         └─ 父主题控制器脚本
```

**关键宿主事实**（app.js:2843-2980）：
- 完整 HTML iframe 同时允许 `allow-scripts` 与 `allow-same-origin`
- iframe 内建立 `window.triggerSlash`，点击 `[data-slash]` 后转发给父页
- UI 模板的 `htmlTemplate` 直接渲染为 iframe，**不走消息 processRegex()**

### 2. 父主题注入原理

iframe 内的普通 CSS 无法向上选择父 document。父页面主题必须通过同源脚本进入父页后注入 `<style>`。

```text
消息显示正则生成完整 HTML
→ 父主题加载器正则在 </body></html> 前插入 owner
→ RP-Hub 识别完整 HTML，创建 srcdoc iframe
→ owner iframe 中的控制器脚本进入父页
→ 控制器在父页注入 <style> 和侧栏签名
→ 主题生效
```

**不能修改父页的路径**：
- 普通 Markdown 文本（不是完整 HTML）
- 用户消息（placement 只能是 `[2]`，即 assistant）
- 世界书正文、角色描述、开场白、提示词层
- 跨域 iframe 内部页面

### 3. Owner iframe 结构

```html
<!-- RPHUB_PARENT_THEME_OWNER_START:aurora-theme -->
<div
  class="rphub-parent-owner--aurora-theme"
  data-rphub-parent-theme-owner="aurora-theme"
  aria-hidden="true"
  style="position:absolute;left:-99999px;top:0;width:1px;height:1px;min-width:1px;min-height:1px;overflow:hidden;pointer-events:none;opacity:0"
>
  <iframe
    title="Aurora Theme parent theme loader"
    data-rphub-theme-loader="aurora-theme"
    sandbox="allow-scripts allow-same-origin"
    scrolling="no"
    style="display:block;width:1px;height:1px;border:0;background:transparent"
    srcdoc="<!doctype html>...控制器脚本..."
  ></iframe>
</div>
<!-- RPHUB_PARENT_THEME_OWNER_END:aurora-theme -->
```

**结构要点**：
- 起止注释让构建器能确定性替换旧 owner，而非用脆弱的 HTML 正则猜位置
- wrapper class 和 data 属性由 namespace 派生，用于去重和人工排查
- 绝对移出视口、1x1、透明、无 pointer event，不占正常布局也不截获点击
- 嵌套 iframe 只申请 `allow-scripts` + `allow-same-origin` 两项权限
- `srcdoc` 中的 `& " < >` 必须按双引号属性上下文转义
- 控制器源码中的 `</script` 必须改写为 `<\/script`
- owner 内若出现 `$`，写入正则 replacement 前必须变成 `$$`（防止 JS 替换特殊引用）

### 4. 控制器生命周期

```text
新 owner 加载
→ 向上最多查找 5 层定位宿主（检测 .app-sidebar / .app-main / #app.__vue_app__）
→ 读取当前角色 Key（uuid → id → _id → name 优先级）
→ 检查共享全局键 window.__RPHUB_PARENT_THEME__
  ├─ 已有同 namespace + 同 version + 同角色 Key 的控制器 → claim(owner) 加入 owner 列表
  ├─ 已有不同 namespace 的控制器 → 先 destroy(true) 旧控制器，再创建新的
  └─ 无现有控制器 → 创建新控制器
→ 注入 <style id="rphubParentThemeStyle">、设置 html[data-rphub-theme]
→ 创建侧栏签名节点（可选）
→ 绑定 MutationObserver + 250ms heartbeat 双重存活检查
```

**卸载条件**（任一触发即完整卸载）：
- 最后一个 owner 从 DOM 消失（`isConnected === false`）
- 切换角色（`currentCharacterKey() !== ownerCharacterKey`）
- 新主题接管（不同 namespace 的控制器调用 `destroy(true)`）

**卸载动作**：
- 断开 MutationObserver
- 移除侧栏签名节点（仅当 namespace 匹配）
- 移除 `<style>`（仅当 namespace 匹配）
- 移除 `html[data-rphub-theme]` 和 `html[data-rphub-theme-owner]` 属性
- 删除 `window.__RPHUB_PARENT_THEME__`

### 5. CSS 作用域规则

**所有规则必须从主题根属性开始**：

```css
/* ✅ 正确：带作用域前缀 */
html[data-rphub-theme="aurora-theme"] .app-sidebar {
  background: var(--theme-panel) !important;
}

/* ❌ 错误：裸写会污染所有角色 */
body { background: black; }
.app-sidebar { background: black; }
[class*="bg-white"] { background: black !important; }
```

**CSS 变量定义在根属性上**：

```css
/* ⚠️ 以下色值只是"变量该怎么组织"的骨架示范，**不是推荐配色**——
   每张卡的主题色请从该卡自己的视觉基调里取，不要照抄这里的色值。 */
html[data-rphub-theme="aurora-theme"] {
  color-scheme: dark;
  --theme-bg: var(--card-bg);
  --theme-panel: var(--card-panel);
  --theme-text: var(--card-text);
  --theme-accent: var(--card-accent);
  --theme-line: var(--card-line);
  --theme-radius: 8px;
  --theme-shadow: var(--card-shadow);
}
```

**必须覆盖的父页表面**：
- 侧栏（`.app-sidebar`）、导航按钮（`.sidebar-nav-button`）
- 聊天区背景（`.app-main`）
- 表单控件（`input, textarea, select`）
- 弹窗/下拉框（`[role="dialog"], [role="listbox"]`）
- 焦点样式（`:focus-visible`）
- 移动端适配（`@media max-width: 768px`）
- 减弱动画（`@media prefers-reduced-motion: reduce`）

### 6. 父主题正则对象

```json
{
  "name": "父主题加载器｜Aurora Theme",
  "regex": "^(?![\\s\\S]*RPHUB_PARENT_THEME_OWNER_START:aurora-theme)(?=[\\s\\S]*(?:<!doctype\\s+html\\b|<html\\b))([\\s\\S]*?)(<\\/body>\\s*<\\/html>)\\s*$",
  "flags": "gi",
  "replacement": "$1\n<!-- owner block -->\n$2",
  "placement": [2],
  "disabled": false,
  "enabled": true,
  "markdownOnly": true,
  "promptOnly": false,
  "runOnEdit": false,
  "minDepth": null,
  "maxDepth": null,
  "scope": "character"
}
```

**字段说明**：
- `placement: [2]` — 只处理 assistant 消息
- `markdownOnly: true` — 只改变显示层，不发给模型
- 正则前置 `(?![\s\S]*MARKER)` — 防重复注入
- 正则前置 `(?=[\s\S]*(?:<!doctype|<html))` — 只匹配完整 HTML
- 要求 `</html>` 后只能有空白 — 失败保护，不贪婪兜底

### 7. 变量 UI 嵌入

RP-Hub 1.8.x 的 UI 模板 `htmlTemplate` 直接渲染为 iframe，**不走 processRegex()**。因此变量 UI 若要维持父主题，构建时必须直接嵌入 owner block。

```javascript
// 构建器逻辑
function injectOwnerIntoHtml(html) {
  // 1. 如果已有旧 owner block，确定性替换
  if (blockPattern.test(source)) {
    return source.replace(blockPattern, () => ownerBlock);
  }
  // 2. 在 </body></html> 前插入
  const closingPattern = /(<\/body>\s*<\/html>)\s*$/i;
  return source.replace(closingPattern, (_whole, closingTags) => {
    return `${ownerBlock}\n${closingTags}`;
  });
}
```

**注意**：`uiTemplateNames` 使用模板**名称**而非 ID，因为 RP-Hub 导入时会为 UI 模板重新生成 ID，旧 ID 不能作为跨导入的稳定定位键。

### 8. 批量生产协议

**共享键（多套主题之间共享）**：

| 共享项 | 值 | 原因 |
|--------|-----|------|
| `window.__RPHUB_PARENT_THEME__` | 全局控制器键 | 新主题发现旧控制器时先 destroy 再接管 |
| `rphubParentThemeStyle` | 父页 style ID | 同一时刻只有一套主题 |
| `rphubParentThemeSignature` | 侧栏签名 ID | 统一管理 |
| `data-rphub-theme` | 根属性名 | 通用卸载和检查 |
| `data-rphub-theme-owner` | owner 属性名 | owner 管理 |

**每套主题唯一**：

| 唯一项 | 如何得到 | 写错后果 |
|--------|----------|----------|
| `themeSlug` | 人工填写（小写英文+连字符） | 两套被当成同一 namespace |
| owner 起止标记 | 工厂由 themeSlug 派生 | 正则误判 |
| CSS 根属性值 | 等于 themeSlug | 两套 CSS 同时命中 |
| 正则显示名 | 工厂由 themeLabel 派生 | 管理页难识别 |
| 角色 Key | 运行时读取（禁止硬编码） | 跨卡污染 |

### 9. 安全边界

**允许**：
- 读取当前角色最小身份字段
- 注入/更新/删除自己协议下的唯一 `<style>`
- 添加/删除自己的侧栏装饰节点
- 观察 DOM 变化确认 owner 有效性

**禁止**：
- 读写 API Key、Cookie、Authorization
- 修改用户 API 地址、模型选择、全局设置
- 改写聊天、世界书、正则或变量值
- 删除未知 style、节点或全局对象
- 自动下载、弹窗、表单提交或导航

**停止注入条件**（任一触发）：
- sandbox 不再同时包含 `allow-scripts` 与 `allow-same-origin`
- 访问上层 document 抛出跨域异常
- 无法取得当前角色 Key
- 共享全局键被协议不匹配的对象占用
- 宿主 CSP 阻止内联 style 或 srcdoc 脚本

---

## 第二部分：开场白 UI 适配

### 10. RP-Hub iframe 沙箱的 CSS 动画不可靠性

**实战发现**：在 RP-Hub 的 `srcdoc` iframe 沙箱中，CSS `@keyframes` 动画和 `animationend` 事件存在不可靠行为：

- CSS 动画可能不自动播放（iframe 加载时序问题）
- `animationend` 事件可能不触发，导致回调永远不执行
- `DOMContentLoaded` 事件在 iframe 内可能已被触发，`addEventListener` 来不及注册

**解决方案**：用 **JS 控制的 CSS transition** 替代 CSS animation

```javascript
// ❌ 不可靠：CSS animation + animationend
.boot-title { animation: titleIn 1s ease-out forwards; }
boot.addEventListener('animationend', showMenu); // 可能永远不触发

// ✅ 可靠：JS setTimeout + CSS transition
.boot { opacity: 1; transition: opacity 0.8s ease-out; }
.boot.fading { opacity: 0; }

function fadeOutBoot() {
  if (bootDone) return;
  bootDone = true;
  boot.classList.add('fading');
  setTimeout(function() {
    boot.style.display = 'none';
    menu.style.display = 'flex';
    menu.style.opacity = '0';
    menu.style.transition = 'opacity 0.4s ease-out';
    setTimeout(function() { menu.style.opacity = '1'; }, 50);
  }, 800);
}
// 2秒后自动淡出
setTimeout(fadeOutBoot, 2000);
// 点击跳过
boot.addEventListener('click', fadeOutBoot);
```

**核心原则**：
- 不依赖 `animationend` / `transitionend` 事件做关键流程跳转
- 用 `setTimeout` 控制时序，时间与 CSS transition duration 对齐
- 代码放在 `<body>` 末尾直接执行，不依赖 `DOMContentLoaded`

### 11. resetStyle 选择器冲突

**实战发现**：RP-Hub 在渲染 iframe 时会注入 `resetStyle`，其中包含：

```css
body > div:first-child {
  min-height: 0 !important;
  height: auto !important;
}
```

这会覆盖开场白容器的 `min-height: 520px`，导致页面"缩成一条缝"。

**解决方案**：哑元素偏转技术

```html
<body>
  <!-- 哑元素：成为 body 的第一个子元素，承受 resetStyle 的重置 -->
  <div style="display:none!important;width:0;height:0;overflow:hidden" aria-hidden="true"></div>

  <!-- 实际开场白容器：不再是 first-child，不受 resetStyle 影响 -->
  <div class="gy-boot" id="gyBoot">
    <div class="gy-boot-title">卡片标题</div>
    <div class="gy-boot-by">by 作者名</div>
  </div>
</body>
```

**补充安全 CSS**（提高特异性）：

```css
/* 用 body>div.gy-boot 提高特异性，即使被匹配也能覆盖 */
body > div.gy-boot {
  min-height: 520px !important;
}
```

### 12. 开场白完整可靠方案

以下是在 RP-Hub iframe 沙箱中经过实战验证的开场白模板：

```html
<style>
  /* 安全 CSS：防止 resetStyle 压缩高度 */
  body > div.gy-boot,
  body > div.gy-menu {
    min-height: 520px !important;
  }

  .gy-boot {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 520px;
    background: var(--boot-bg);   /* ★启动遮罩底色＝该卡自己的底色，不照抄示例 */
    opacity: 1;
    transition: opacity 0.8s ease-out;
    cursor: pointer;
  }
  .gy-boot.fading { opacity: 0; }

  .gy-boot-title {
    font-size: 2.4rem;
    font-weight: 700;
    letter-spacing: 0.3em;
    color: var(--ink-strong);
  }
  .gy-boot-by {
    margin-top: 12px;
    font-size: 0.9rem;
    color: var(--ink-soft);
    letter-spacing: 0.15em;
  }

  .gy-menu {
    display: none;  /* 初始隐藏，JS 控制显示 */
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 520px;
    background: var(--bg);
  }
  .gy-menu-btns {
    display: flex;
    flex-direction: column;
    gap: 16px;
    align-items: center;
  }
  .gy-menu-btn {
    padding: 14px 48px;
    font-size: 1.1rem;
    border: 2px solid var(--ink-strong);
    border-radius: 8px;
    cursor: pointer;
    background: var(--btn-bg);
    color: var(--ink-strong);
    transition: all 0.2s ease;
    min-width: 180px;
    text-align: center;
  }
  .gy-menu-btn:hover {
    background: var(--ink-strong);
    color: var(--btn-bg);
  }
</style>

<!-- 哑元素偏转 resetStyle -->
<div style="display:none!important;width:0;height:0;overflow:hidden" aria-hidden="true"></div>

<!-- 启动画面 -->
<div class="gy-boot" id="gyBoot">
  <div class="gy-boot-title">游戏标题</div>
  <div class="gy-boot-by">by 作者</div>
</div>

<!-- 主菜单 -->
<div class="gy-menu" id="gyMenu">
  <div class="gy-menu-btns">
    <div class="gy-menu-btn" data-gy-action="startGame">开始游戏</div>
    <div class="gy-menu-btn" data-gy-action="showAuthor">作者的话</div>
    <div class="gy-menu-btn" data-gy-action="showCredits">致谢清单</div>
  </div>
</div>

<!-- 直接执行，不依赖 DOMContentLoaded -->
<script>
(function() {
  var boot = document.getElementById('gyBoot');
  var menu = document.getElementById('gyMenu');
  if (!boot || !menu) return;

  var bootDone = false;

  function fadeOutBoot() {
    if (bootDone) return;
    bootDone = true;
    boot.classList.add('fading');
    setTimeout(function() {
      boot.style.display = 'none';
      menu.style.display = 'flex';
      menu.style.opacity = '0';
      menu.style.transition = 'opacity 0.4s ease-out';
      setTimeout(function() { menu.style.opacity = '1'; }, 50);
    }, 800);
  }

  // 2秒后自动淡出
  setTimeout(fadeOutBoot, 2000);
  // 点击跳过
  boot.addEventListener('click', fadeOutBoot);
})();
</script>
```

### 13. 开场白设计要点清单

| 要点 | 错误做法 | 正确做法 |
|------|----------|----------|
| 动画触发 | 依赖 `animationend` 事件 | 用 `setTimeout` + CSS transition |
| 代码执行时机 | 依赖 `DOMContentLoaded` | 放在 `<body>` 末尾直接执行 |
| 高度保持 | 裸写 `min-height: 520px` | 加哑元素偏转 + `body>div.gy-boot` 特异性 |
| 菜单显示 | CSS `display: flex` 初始显示 | JS 控制 `display` 从 `none` 切换 |
| 菜单布局 | 依赖 CSS animation 淡入 | JS 设置 `opacity` + `transition` |
| 跳过交互 | 无跳过选项 | 提供点击跳过 + 自动定时淡出 |

---

## 第三部分：iframe 高度同步

### 14. 高度所有权原则

> **核心原则**：最内层可见内容拥有高度，所有外层只同步这个高度；没有任何一层凭空规定一个大于内容的固定高度。

> **1.8.3 `scriptShim` 平台注入**：1.8.3 平台会向 iframe 注入一个 `scriptShim`，它会遍历 `body.children` 计算最大高度并写入 `frameElement.height`。**不要再手写 `body`/`html` 高度**，否则与 scriptShim 竞争导致高度抖动。正确做法：只确保根容器有正确的 `scrollHeight`，让 scriptShim 自动同步。如需自定义高度同步，使用 `ResizeObserver` 监听根容器并调用 `frameElement.height = computedHeight`，但不要设 `body { height: ... }`。

**禁止的默认高度写法**（除非明确固定尺寸组件）：

```css
height: 580px;       /* 固定像素，短内容白框，长内容裁切 */
height: 100%;        /* 继承到未知高度 */
min-height: 100vh;   /* 把手机浏览器可视区当成消息高度 */
height: 100vh;       /* 同上 */
```

**目标高度计算**：

```javascript
const rect = root.getBoundingClientRect();
const height = Math.ceil(Math.max(root.scrollHeight || 0, rect.height || 0));
```

`scrollHeight` 负责内容溢出，`getBoundingClientRect().height` 负责受布局影响的可见高度，两者取较大值。

### 15. 单层 UI 基础约束

没有卡片自建内层 iframe 时优先使用单层 UI：

```html
<div class="rph-ui-root">
  <!-- UI 内容 -->
</div>

<style>
  html, body {
    margin: 0 !important;
    padding: 0 !important;
    width: 100% !important;
    height: auto !important;
    min-height: 0 !important;
  }
  .rph-ui-root {
    width: 100%;
    max-width: 100%;
    min-width: 0;
    box-sizing: border-box;
    overflow: visible;
  }
  .rph-ui-root *,
  .rph-ui-root *::before,
  .rph-ui-root *::after {
    box-sizing: border-box;
  }
</style>
```

**不要给根节点加 `overflow:hidden`**：它会隐藏真实内容，让高度测量看起来正常但用户看不到。只有已知的图片遮罩、圆角裁切区可以使用。

### 16. 嵌套 iframe 高度同步

需要第三方页面、独立书页、复杂脚本环境时才使用卡片自建 iframe。必须同步三层高度：

```text
内层 iframe 自身高度
→ 外层卡片容器高度
→ RP-Hub 外层 iframe（window.frameElement）高度
```

**可复用同步函数**：

```javascript
let heightObserver = null;

function syncUiHeight() {
  try {
    const doc = innerFrame.contentDocument || innerFrame.contentWindow.document;
    const root = doc?.querySelector('#rph-ui-root');
    if (!root) return;

    const rect = root.getBoundingClientRect();
    const height = Math.ceil(Math.max(root.scrollHeight || 0, rect.height || 0));
    if (!Number.isFinite(height) || height < 1) return;

    innerFrame.style.height = `${height}px`;
    outer.style.height = `${height}px`;
    if (window.frameElement?.style) window.frameElement.style.height = `${height}px`;
  } catch (_) {
    // 失败时不写入猜测高度，保留上一次有效高度
  }
}

function scheduleUiHeight() {
  requestAnimationFrame(syncUiHeight);
}

innerFrame.addEventListener('load', () => {
  scheduleUiHeight();
  const doc = innerFrame.contentDocument || innerFrame.contentWindow.document;
  const root = doc?.querySelector('#rph-ui-root');
  const view = doc?.defaultView;

  // ResizeObserver 是主机制
  if (root && view?.ResizeObserver) {
    heightObserver?.disconnect();
    heightObserver = new view.ResizeObserver(scheduleUiHeight);
    heightObserver.observe(root);
    if (doc.body) heightObserver.observe(doc.body);
  }

  view?.addEventListener('resize', scheduleUiHeight);
  doc?.querySelectorAll('img').forEach((image) => {
    image.addEventListener('load', scheduleUiHeight, { once: true });
    image.addEventListener('error', scheduleUiHeight, { once: true });
  });

  // 加载后补测
  setTimeout(scheduleUiHeight, 80);
  setTimeout(scheduleUiHeight, 320);
});

window.addEventListener('resize', scheduleUiHeight);
```

**要点**：
- `ResizeObserver` 是主机制，负责页签切换、长文本、异步数据、图片尺寸变化
- `requestAnimationFrame` 把测量放到布局完成后，避免读到中间高度
- `80ms` 与 `320ms` 是加载后补测，不是固定布局高度
- 同步只从最内层向外传播，不能多层级各自随机设置高度
- iframe 销毁重建时先断开旧观察器

### 17. 动态内容的布局纪律

**页签切换**：优先切换 class、透明度和 `pointer-events`，而不是反复删除整个面板。切换后必须调用 `scheduleUiHeight()`。

**图片/字体/异步数据**：必须覆盖以下测量触发：
- `ResizeObserver` 观察内容根节点
- 图片 `load` / `error` 后复测
- DOM 写入或页签切换后 `requestAnimationFrame` 测量
- 外层窗口 `resize` 后复测

**禁止**：无限 `setInterval` 轮询高度（放大滚动抖动和性能问题）

**固定定位**：`position:fixed` 元素通常不参与内容根节点高度，聊天 UI 内的工具栏优先使用容器内 `absolute`。

---

## 第四部分：宽度与移动端

### 18. 宽度约束

RP-Hub 手机上的 UI 实际可用宽度不是设备的 390px，而是聊天消息气泡内的约 326px。

```css
.rph-ui-root,
.rph-ui-row,
.rph-ui-cell {
  max-width: 100%;
  min-width: 0;  /* flex/grid 子项能真正缩窄的关键 */
}

.rph-ui-text,
.rph-ui-button,
.rph-ui-cell {
  overflow-wrap: anywhere;
  word-break: break-word;
}
```

**禁止**：`100vw` 作为卡片 UI 宽度，`transform: scale()` 整页缩放，给整个 UI 设超大最小宽度。

### 19. 布局断点与比例内容

**桌面两列、手机单列**：

```css
.rph-ui-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
@media (max-width: 520px) {
  .rph-ui-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
```

**固定比例内容**（书本封面、地图、棋盘）：

```css
.rph-ui-cover {
  width: min(100%, 568px);
  aspect-ratio: 568 / 420;
  margin-inline: auto;
}
```

### 20. 移动端安全区域

- 触控按钮最小高度 `38px`，彼此留出可点间距
- 模态框用 `max-width: calc(100% - 24px)`
- 页签行允许横向滚动时，只让页签行滚动
- 手机键盘弹起时不依赖 `100vh`

---

## 第五部分：常见失败模式与检查

### 21. 常见失败模式速查表

| 症状 | 根因 | 修法 |
|------|------|------|
| 开场白缩成一条缝 | resetStyle 的 `body>div:first-child` 重置了 min-height | 加哑元素偏转 + `body>div.gy-boot` 特异性 |
| 动画后白屏不消失 | `animationend` 事件未触发 | 改用 `setTimeout` + CSS transition |
| 菜单按钮不居中 | CSS 从正则替换中被破坏，flex-direction 变成 row | 验证替换后 CSS 完整性 |
| 上下大白框 | 外层 `height:580px` 或内层 `height:100%` | 移除固定/继承高度，按内容高度向上同步 |
| 手机白框比桌面更大 | 固定高度不随比例内容缩小 | 让比例内容决定高度 |
| 内容被切掉 | 根节点 `overflow:hidden` 或固定高度 | 根节点 `height:auto`，只让局部列表滚动 |
| 横向滚动 | `100vw`、flex 子项缺 `min-width:0` | 容器用 `100%`，子项 `min-width:0` |
| 页签切换抖动 | DOM 重建或未触发高度同步 | 保持稳定结构，切换后调度测量 |
| 图片加载后空白 | 首次测量早于图片尺寸稳定 | 监听图片 `load/error` 并二次测量 |
| 电脑正常手机裁切 | 只在独立页面预览 | 真实导入 RP-Hub，测 390px 宽度 |
| 容器越测越高 | 把父容器高度当子内容高度再回写 | 始终测最内层内容根节点 |
| 完整开场白可见但所有按钮零响应 | 主初始化链在事件绑定前中断，或仅依赖统一事件委托 | 先抽取脚本做语法检查，再给首屏核心导航增加独立的原生 `onclick` 保底 |
| 明明修改了开场白但导入后没有变化 | `replacement` 与 `replaceString` 两份完整 HTML 不一致，或仍在测试旧聊天缓存 | 同步双字段并创建全新聊天验证 |
| 宿主弹窗（指令/模型/预设）内容完全看不到 | 主题 CSS 给 `.input-island` 等容器加了 `clip-path` 切角装饰，裁剪了弹出到容器外的弹窗后代 | 用独立 style 给该容器覆盖 `clip-path:none`，改用 `border-radius` 替代切角；见 §29 |

### 21.1 失败案例：完整 HTML 可见，但整个开场白零交互

**症状**：完整开场白界面能够显示，启动页、菜单、返回和表单按钮全部没有反应。修改父主题、事件冒泡、递归查找 `event.target`、延迟事件委托后，表现仍完全不变。

**容易误判的方向**：

- 误判为父主题遮挡，禁用父主题后仍无变化。
- 反复调整 `document.body` / `document` 事件委托，但没有确认主脚本是否执行到绑定位置。
- 只修改 `replacement`，忽略同一正则条目中的 `replaceString` 镜像。
- 导入新卡后继续观察旧聊天中的首条消息；旧消息不会自动按新 replacement 重建。

**根因模型**：复杂开场白常把高度同步、图片监听、文本数据、页面控制、事件绑定、表单逻辑和发送桥接放在同一个大 `try` / IIFE 中。只要事件绑定前任意语句在实际 iframe 环境抛错，后续初始化整体停止。此时 HTML/CSS 已被浏览器解析，因此界面看起来正常，但没有任何 JavaScript 交互。单纯改变事件冒泡层级无法修复“监听器根本没有安装”的问题。

**正确排障顺序**：

1. 结构化读取角色卡，只定位 `first_mes` 对应的开场白正则，不从同名文件猜测。
2. 比较 `replacement` 与 `replaceString` 的长度、哈希或全文，确认承载的完整 HTML 强一致。
3. 抽取 replacement 中的 `<script>`，先用 `node --check` 或等价解析器做语法检查。
4. 检查主脚本初始化顺序：核心按钮绑定是否位于图片、音频、父窗口、DOM 查询等可能抛错的代码之后。
5. 若“整个首屏零交互”，不要继续叠加事件委托；先为启动页和一级菜单提供不依赖主初始化链的最小原生 `onclick`。
6. 将复杂表单、随机、发送等功能继续交给主控制器；原生保底只负责进入菜单、打开一级页面和返回，避免形成两套完整状态机。
7. 同步写回 `replacement` / `replaceString`，保持开场白脚本 `enabled: true`。
8. 重新导入角色卡并创建全新聊天验证，不能用旧聊天缓存判断修复是否生效。

**最小保底示例**：

```html
<div id="boot"
     onclick="this.style.display='none';document.getElementById('menu').style.display='flex';return false">
  点击进入
</div>

<button data-action="start"
        onclick="document.getElementById('menu').style.display='none';document.getElementById('form').style.display='block';return false">
  开始
</button>
```

内联 `onclick` 在 RP-Hub 完整 HTML 渲染链中是允许属性。这里的目的不是全面改回内联脚本，而是把“用户能否离开启动页”从大型初始化链中解耦。若主控制器也监听这些核心导航按钮，必须跳过对应 action 或避免 `stopImmediatePropagation()` 抢先取消内联行为，防止双执行。

**验收标准**：

- 启动页点击后一定能进入一级菜单。
- 一级菜单的开始、说明、致谢、日志与返回，即使主应用后续初始化失败仍可切换。
- 主脚本正常时，同一次点击不会触发两次场景切换。
- `replacement === replaceString`，脚本语法检查通过。
- 在新建聊天中测试，而不是复用旧首条消息。

### 22. 交付前检查表

**开场白**：
- [ ] 有哑元素偏转 resetStyle
- [ ] 用 `setTimeout` + CSS transition 而非 CSS animation
- [ ] 代码在 `<body>` 末尾直接执行，不依赖 `DOMContentLoaded`
- [ ] 提供点击跳过 + 自动定时淡出
- [ ] 菜单 `flex-direction: column` 未被正则替换破坏
- [ ] `replacement` 与 `replaceString` 两份开场白 HTML 强一致
- [ ] 已抽取 `<script>` 做语法检查，并检查事件绑定前的潜在运行时异常
- [ ] 启动页与一级菜单有独立于大型初始化链的最小导航保底
- [ ] 用全新聊天验证，未复用旧首条消息缓存

**主题注入**：
- [ ] owner iframe 只申请 `allow-scripts allow-same-origin`
- [ ] 控制器有 `claim/release/prune/destroy` 完整生命周期
- [ ] CSS 所有规则带 `html[data-rphub-theme]` 作用域前缀
- [ ] 切卡时完整卸载（style + 签名 + 根属性）
- [ ] 变量 UI 的 `htmlTemplate` 已直接嵌入 owner block
- [ ] 正则 `placement: [2]`、`markdownOnly: true`
- [ ] 含弹窗的容器（`.input-island` 等）无 `clip-path`/`mask`/`mask-image`，或已用独立 style 覆盖为 `none`（见 §29）

**高度同步**：
- [ ] 根容器没有 `height:100%`、`100vh`、固定高度
- [ ] 所有高度同步从内向外，有观察器释放逻辑
- [ ] flex/grid 子项都有 `max-width:100%` 与 `min-width:0`
- [ ] 页签/折叠/图片加载/窗口 resize 后都会重新测量
- [ ] 没有无限高度轮询

**移动端**：
- [ ] 桌面、390px 手机和至少一种更窄手机已验证
- [ ] 无 `100vw`、整页缩放或 `vh` 强行适配
- [ ] 截图未被 RP-Hub 首次使用弹窗遮住

### 23. 推荐测试视口

| 场景 | 尺寸 |
|------|------|
| 桌面 | 1280 x 1000 |
| 常见手机 | 390 x 844 |
| 更窄手机 | 320 x 720 或 360 x 800 |
| 稍宽手机 | 430 x 932 |

---

## 关键铁则补充

18. **父主题 owner 必须放在 `</body></html>` 前** — 不能放在普通 Markdown 文本或用户消息中，只处理 assistant 完整 HTML
19. **主题 CSS 所有规则必须带 `html[data-rphub-theme]` 作用域** — 裸写 `body{}` 或 `.app-sidebar{}` 会污染所有角色
20. **iframe 沙箱中 CSS animation 不可靠** — 关键流程跳转用 `setTimeout` + CSS transition，不依赖 `animationend`
21. **开场白容器需哑元素偏转 resetStyle** — `body>div:first-child` 会被 RP-Hub 重置高度，加一个隐藏 div 作为第一个子元素
22. **高度同步只从最内层向外传播** — 不能多层级各自随机设置高度，不能测外层 iframe body
23. **变量 UI 的 htmlTemplate 不走 processRegex()** — 父主题 owner 必须构建时直接嵌入模板 HTML

---

## 第六部分：流式排版与全局自适应（第 24-28 节）

复杂卡的 UI 必须在流式输出过程中保持稳定，且跨设备/跨字号自适应。以下五项是经过实测验证的核心手法，用于消除加载抖动、防止塌陷、保证桌面与移动端一致观感。

### 24. clamp() 流式排版（防抖动的核心）

流式输出时，内容逐字符注入，若尺寸随内容硬变会造成明显抖动。用 `clamp(min, preferred, max)` 让容器与字号在视口内平滑收缩，既不溢出也不塌陷：

```css
.shell {
  width: clamp(300px, 100%, 520px);   /* 容器：小屏占满，大屏封顶 */
  margin: 0 auto;
}
.title {
  font-size: clamp(24px, 5vw, 36px);  /* 标题：随视口线性缩放，两端封顶 */
}
.body-text {
  font-size: clamp(13px, 2vw, 16px);  /* 正文：保证可读下限与舒适上限 */
  line-height: 1.7;
}
```

- 中间项优先用 `vw`（视口宽度）而非百分比，才能随屏幕真实缩放。
- 容器封顶宽度（如 520px）保证大屏不会拉伸成一条横线。
- 字号下限（13px）是移动端可读性底线，不要低于此值。

### 25. 双 style 块分层（基础层 + 平台适配层）

把样式拆成两个 `<style>` 块：第一块写"基础样式"（与平台无关的排版），第二块写"平台适配层"（用 `:root` CSS 变量 + id 选择器覆盖平台注入的 resetStyle）。分层的好处是基础样式可跨卡复用，适配层单独维护：

```html
<style>
  /* 基础层：排版、配色、组件 */
  .shell { width: clamp(300px,100%,520px); }
</style>
<style>
  /* 平台适配层：用 CSS 变量集中管理可调参数 + 提高特异性对抗 resetStyle */
  :root { --shell-max: 520px; --pad: clamp(12px,3vw,20px); }
  #app .shell { max-width: var(--shell-max); padding: var(--pad); }
</style>
```

- 用 `:root{--var}` 集中暴露可调参数，改一处生效全局。
- 平台适配层用 id 选择器（如 `#app`）提高特异性，稳定压过 resetStyle 的低特异性重置。

### 26. min-height 阶梯断点矩阵（防加载塌陷）

流式内容未完全到位时，容器高度会先塌陷再撑开，造成上下跳动。用分区块的 `min-height` 给每个功能区预留下限，形成"阶梯矩阵"，内容加载完再自然增高：

```css
.scene-area   { min-height: clamp(180px, 40vh, 320px); }
.dialog-area  { min-height: clamp(120px, 25vh, 200px); }
.status-bar   { min-height: 44px; }
@media (max-width: 480px) {
  .scene-area  { min-height: clamp(140px, 32vh, 240px); }
  .dialog-area { min-height: 96px; }
}
```

- 每个视觉区块单独设 `min-height`，而非只给最外层一个值。
- 配合 `@media` 断点在窄屏下调低下限，避免小屏被撑爆。
- 下限取"内容加载后的常见最小高度"，而非 0。

### 27. 双脚本副本强一致性

许多卡把同一段渲染脚本以两份副本存在（如开场白脚本与运行时脚本、或平台双字段名机制下的两处）。任何修改必须同步到所有副本，否则会出现"首屏正常、后续错乱"或"改了没生效"：

- 修改前用 grep 定位所有副本（按特征字符串搜索，而非只改第一处）。
- 修改后再次全量 grep 校验两份内容一致。
- 探测 `replacement` / `replaceString` 双字段：不同来源的正则脚本用不同字段名承载替换内容，读写前先判定哪个字段存在。

### 28. 双模输入与 notifyHeight 补测

- **随机/手填双模**：输入框用 `readonly` 属性切换两种模式——`readonly` 态展示随机结果并提供"重掷"，去掉 `readonly` 允许玩家自定义。随机池要结构化、可扩充（数组 + 权重），避免硬编码零散字符串。
- **图片加载后补测高度**：`img` 异步加载完成才知道真实高度，必须给每张关键图片绑 `load` 与 `error` 事件，在回调里再次调用 `notifyHeight()`，否则首帧测得的高度偏小导致底部被裁。
- **resetStyle 防护成对写法**：需要对抗平台重置的属性（如 `height`/`overflow`）要在基础层与适配层成对声明，避免只在一处生效被覆盖。
- **圆形头像**：用 `aspect-ratio: 1` + `object-fit: cover` 保证任意源图都是正圆，不依赖固定像素高宽。

---

## 第七部分：宿主弹窗 clip-path 裁剪（§29）

### 29. clip-path/mask 裁剪弹窗后代的陷阱与修复

> **宿主事实**（CSS Masking Module Level 1）：`clip-path` 作用于元素本身**及其所有后代**；后代无法通过自身的 `clip-path:none` 逃逸父元素的裁剪。被裁剪区域的内容物理上不渲染（不绘制像素、不接收点击）。`mask`/`mask-image` 同理。

#### 29.1 症状

主题 CSS 给宿主容器（如 `.input-island`）加了 `clip-path` 切角装饰以实现工业风外观：

```css
html[data-rphub-theme="xxx"] .input-island {
  clip-path: polygon(0 0, calc(100% - 6px) 0, 100% 6px, 100% 100%, 6px 100%, 0 calc(100% - 6px)) !important;
}
```

弹窗用 `position:absolute; bottom:100%` 弹出到容器上方（容器边界外），整个弹窗区域在 `clip-path` 裁剪范围外，**物理上不渲染**。用户看到"弹窗被某个图层挡住"，实际上不是被图层挡住而是被父容器 clip-path 裁剪掉。

影响范围：临时指令弹窗、切换模型弹窗、其他预设内容弹窗——所有 `.input-island` 内弹出到容器外的子元素。

#### 29.2 为什么 JSDOM 测不出来

JSDOM 不完整实现 `clip-path` 的渲染裁剪。`getComputedStyle(el).clipPath` 返回正确值，但 JSDOM 不实际裁剪像素。因此 JSDOM 测试里弹窗"可见"，真机上不可见。

**结论**：`clip-path` 后代裁剪行为必须在真机或完整浏览器（Chrome/Firefox/Safari）验证，JSDOM 不可作为 clip-path 相关的判断依据。

#### 29.3 修复方案

在 `ensureThemeInjected` 里追加独立 `<style>` 标签，给有 clip-path 的容器覆盖 `clip-path:none`：

```javascript
try {
  var fixStyle = doc.getElementById('rphub-popup-fix');
  if (!fixStyle) {
    fixStyle = doc.createElement('style');
    fixStyle.id = 'rphub-popup-fix';
    fixStyle.textContent =
      'html[data-rphub-theme="xxx"] .input-island{clip-path:none!important;border-radius:8px!important}'
      + 'html[data-rphub-theme="xxx"] .instruction-panel-container>div{z-index:100000!important;clip-path:none!important}'
      + 'html[data-rphub-theme="xxx"] .input-island [class*=bottom-full]{z-index:100000!important;clip-path:none!important;visibility:visible!important;opacity:1!important;pointer-events:auto!important}';
    (doc.head || doc.documentElement).appendChild(fixStyle);
  }
} catch (e) {}
```

用 `border-radius` 替代切角效果（不裁剪后代），或改用伪元素 `::before`/`::after` + `clip-path` 只裁剪伪元素自身。

#### 29.4 为什么用独立 style 而非追加到 CSS 字符串变量

基准卡的 CSS 通常是 `var CSS = "..."` 巨大 JS 字符串。直接追加 CSS 规则触发三层转义链：

1. `html.escape(inner, quote=True)` 把 `"` → `&quot;`
2. JS 字符串里 `\"` 是转义引号，while 循环提取时需正确跳过，否则在第一个转义引号处截断
3. Python `"""..."""` 里的真实换行 `\n` 导致 JS 字符串 `var CSS = "...真实换行..."` 语法错误

独立 `<style>` 标签的 `textContent` 不经过 HTML 实体编码，CSS 选择器引号直接用 `"`，不涉及 JS 字符串转义，且在 DevTools 里是单独 style 块便于调试。

#### 29.5 排查"弹窗看不到"的优先顺序

1. **先查父容器有无 `clip-path`/`mask`/`mask-image`**（最容易被忽略）
2. 再查父容器有无 `overflow:hidden`
3. 再查 stacking context（z-index 层级）
4. 再查 `pointer-events`
5. 再查 `display:none` / `visibility:hidden` / `opacity:0`

#### 29.6 完整案例

详见交付文件夹的同名弹窗遮挡根因总结文档（按项目归档）。

---

## 关键铁则补充

18. **父主题 owner 必须放在 `</body></html>` 前** — 不能放在普通 Markdown 文本或用户消息中，只处理 assistant 完整 HTML
19. **主题 CSS 所有规则必须带 `html[data-rphub-theme]` 作用域** — 裸写 `body{}` 或 `.app-sidebar{}` 会污染所有角色
20. **iframe 沙箱中 CSS animation 不可靠** — 关键流程跳转用 `setTimeout` + CSS transition，不依赖 `animationend`
21. **开场白容器需哑元素偏转 resetStyle** — `body>div:first-child` 会被 RP-Hub 重置高度，加一个隐藏 div 作为第一个子元素
22. **高度同步只从最内层向外传播** — 不能多层级各自随机设置高度，不能测外层 iframe body
23. **变量 UI 的 htmlTemplate 不走 processRegex()** — 父主题 owner 必须构建时直接嵌入模板 HTML
33. **流式排版尺寸用 clamp() 而非固定值** — 容器/标题/正文都用 `clamp(min,vw,max)`，消除逐字符注入时的抖动，两端封顶防溢出与塌陷
34. **样式分双 style 块** — 基础层（跨卡复用排版）+ 平台适配层（`:root{--var}` + id 选择器提特异性对抗 resetStyle）
35. **每个功能区单独设 min-height 阶梯** — 而非只给最外层一个值，配合 `@media` 断点，防流式加载塌陷跳动
36. **双脚本副本必须强一致** — 改前 grep 定位所有副本，改后全量校验；探测 `replacement`/`replaceString` 双字段名
37. **图片必须绑 load/error 补测高度** — `img` 异步加载完才知真实高度，回调里再次 `notifyHeight()`，否则底部被裁
57. **宿主容器禁用 clip-path/mask 裁剪弹窗后代** — `.input-island` 等含弹窗/下拉菜单的容器加 `clip-path` 装饰会裁剪所有弹出到容器外的后代，后代无法逃逸；用独立 style 覆盖 `clip-path:none` 或改用 `border-radius`/伪元素切角（见 §29）
58. **运行时 CSS 修复用独立 style 注入** — `createElement('style')`+`textContent`+id 幂等，不追加到 `var CSS` 字符串变量，绕开三层转义链，JSDOM 无法验证 clip-path 裁剪（见 §29）

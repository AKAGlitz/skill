# CSS 支持与 JavaScript 运行时

## CSS 支持范围

### DOMPurify 允许的 CSS 相关能力

| 能力 | 支持 | 说明 |
|---|---|---|
| `<style>` 标签 | 允许 | 可注入自定义 CSS |
| 内联 `style` 属性 | 允许 | `style="color:red"` |
| `class`/`id` | 允许 | CSS 类和 ID 选择器 |
| CSS 变量 | 允许 | `--custom-var` |
| `@keyframes` | 允许 | 动画定义 |
| `@media` | 允许 | 响应式查询 |
| `@font-face` | 允许 | 自定义字体 |
| `position: fixed/sticky` | 允许 | 但可能被 iframe 限制 |

### Unicode 转义技巧

CSS 中 CJK 字符必须 Unicode 转义，防止高亮正则匹配 CSS 类名中的中文：

```css
/* 错误：中文类名会被正则高亮破坏 */
.角色名 { color: pink; }

/* 正确：Unicode 转义 */
.\89d2\8272\540d { color: pink; }

/* 转义规则：每个中文字符转为 \XXXX 格式（4位十六进制） */
/* 角 = 89d2, 色 = 8272, 名 = 540d */
```

### 平台默认样式覆盖

```css
/* 平台 styles.css 中的关键样式 */
.markdown-body { /* 行 1325-1381 - Markdown渲染容器 */ }
.markdown-body > .html-card-container { /* 行 1329-1344 - HTML卡片全宽 */ }
.msg-bubble-glass { /* 行 1406-1408 - 消息气泡毛玻璃 */ }
.immersive-message-row/column/shell { /* 行 1421-1455 - 沉浸模式布局 */ }
.sinan-hud { /* 行 1776-1786 - HUD容器 */ }
.char-card { /* 行 1787-1807 - 角色状态卡（带左侧色条） */ }
.ui-template-render { /* 行 2261-2316 - UI模板渲染容器 */ }
```

### 角色色板（宿主内置类，仅记录存在）

```css
/* styles.css 行 1399-1402, 1802 平台内置类名 */
.c-role-a / .c-role-b / .c-role-c / .c-role-d  /* 平台内置的四个角色色条类 */
```

⚠️ **本 skill 不提供配色方案、不预设色值**——角色用色属于**每张卡自己的设计决策**（取决于该卡的题材、视觉血统与用户的既定长相，如魔裁卡的红白临床风 `#8b1e23`+`#ffffff`）。
写 UI 时**不要从任何色板里挑颜色**，而是**从该卡已有的视觉基调里取**；唯一的技术要求是：同框多角色**必须能区分**（色相或明度拉开），并在卡内统一登记防重复。

### 纸张纹理覆盖

```css
/* 覆盖平台默认的纸张纹理背景 */
.markdown-body {
    background-image: none !important;
}
```

### CSS 变量系统

```css
/* styles.css :root */
:root {
    --app-visual-height: 100vh;    /* 行 2，@supports 100dvh升级 */
    --keyboard-inset: 0px;         /* 行 3 */
    --chat-bg-height: 100vh;       /* 行 4 */
}
```

### 字体系统

```css
/* styles.css 行 450-453 */
--app-font-modern: "Inter", "HarmonyOS Sans SC", "MiSans", "OPPO Sans",
                   "Alibaba PuHuiTi 3.0", "Noto Sans SC", "Microsoft YaHei UI", sans-serif;
--app-font-system: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
--app-font-serif: "Lora", "Noto Serif SC", "Source Han Serif SC", STSong, SimSun, serif;
--app-font-family: var(--app-font-modern);  /* 默认 */

/* 切换：html[data-app-font="serif/modern/system"] */
/* app.js 行 641: document.documentElement.dataset.appFont = value */
```

## JavaScript 运行时 API

### triggerSlash

```javascript
// app.js 行 9932-9952
window.triggerSlash = async (text) => {
    if (isGenerating.value) { showToast('正在生成中...', 'warning'); return; }
    const newMessage = {
        role: 'user', content: text, isSelf: true,
        isTriggered: true, shouldAnimate: true, skipReveal: true
    };
    chatHistory.value = [...chatHistory.value, newMessage];
    await nextTick();
    await generateResponse(Date.now());
};
```

**用途**：在 iframe 内的 HTML 应用中触发用户消息发送（如选项按钮点击）。

**代理链**：iframe → `window.parent.triggerSlash` → 顶层 `window.triggerSlash`

### RPHubDB 设置读取

```javascript
// IndexedDB: 数据库名 'RPHubDB'，Store 名 'store'
// 存储前缀: 'rp_hub_'
// 旧版兼容: 'SillyTavernDB'，前缀 'silly_tavern_'

// 关键存储键:
// rp_hub_settings, rp_hub_characters, rp_hub_presets, rp_hub_regex,
// rp_hub_global_regex, rp_hub_worldinfo, rp_hub_global_worldinfo,
// rp_hub_global_ui_templates, rp_hub_user, rp_hub_last_active_char

// settings 对象 (app.js 行 604-637):
const settings = reactive({
    apiUrl, apiKey, apiProviderId, model,
    contextSize: 1000000, temperature: 1.0,
    stream: true,
    uiTemplateEnabled: false, uiTemplateModel, uiTemplateAnalysisDepth: 4,
    fontFamily: 'modern', fontSize,
    imageGenKey, imageStyle: 'vertical',
    qualityModel, balancedModel, fastModel
});
// 注意：每次启动强制重置 temperature = 1.0 (行 9998)
```

### fetch API

```javascript
// 直接调用 OpenAI 兼容 API
const url = getApiEndpoint('chat/completions');
// getApiEndpoint (行 4131):
// apiUrl.endsWith('/v1') ? `${apiUrl}/${path}` : `${apiUrl}/v1/${path}`

const response = await fetch(url, {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${settings.apiKey}`
    },
    body: JSON.stringify({
        model: requestModel,
        messages: apiMessages,
        temperature: settings.temperature,
        stream: settings.stream
    }),
    signal: abortController.signal
});
```

### IIFE 隔离模式

```javascript
// 在正则脚本的 replacement 中使用 IIFE 隔离变量
// 避免全局污染和多次执行冲突
<script>
(function(){
    var localVar = 'isolated';
    // 逻辑代码
})();
</script>
```

### localStorage 使用

```javascript
// 平台仅使用 2 处 localStorage:
// 1. localStorage.setItem('roleplay_hub_update_id', ...) — 已读公告ID
// 2. localStorage.getItem('roleplay_hub_update_id') — 读取公告ID
// 所有业务数据均存 IndexedDB
```

### IndexedDB 持久化层

```javascript
// app.js 行 1727-1875
// DB名: 'RPHubDB', 版本1, Store: 'store'
// 核心函数:
//   openAppDB (1736) — 打开数据库
//   initDB (1752) — 初始化
//   dbSetTo (1823) — 写入指定store
//   dbGetFrom (1845) — 读取
//   dbGetWithLegacy (1866) — 读新库失败回退旧库并迁移
//   reopenMainDB (1771) — 处理 "connection is closing" 错误

// unwrapForStorage (1777) — 解包 Vue Proxy
// cloneForStorage (1808) — 优先用 structuredClone
```

### CustomSelect 组件

```javascript
// ui-select.js — Vue 组件 CustomSelect
// 挂载到 window.RPHubCustomSelect
// Props: modelValue, options, placeholder, disabled
// 菜单 Teleport 到 body，避免 overflow 裁切
// 自动判断上方/下方展开，最大高度 320px
```

### generateUUID

```javascript
// utils.js 行 1-6
const generateUUID = () => 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'
    .replace(/[xy]/g, c => {
        const r = Math.random() * 16 | 0;
        return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
    });
```

## Tailwind 配置

```javascript
// index.html 行 20-82
tailwind.config = {
    theme: {
        extend: {
            colors: {
                gray: { 50-900: '...' },
                primary: { 50-900: '...' }  // 主色 #3b82f6
            },
            animation: {
                'fade-in': '...', 'slide-up': '...', 'slide-down': '...', 'bounce-slow': '...'
            },
            boxShadow: { soft: '...', card: '...' }
        }
    }
}
```



### 卡片行动选项自动发送方案 (Native Dispatch 模式)

在 RP-Hub 平台改版后，传统的 `window.triggerSlash('/send ...')` 会将消息推入底部的卡片交互暂存框，需要用户再次手动点击主界面的“发送”按钮才能发出，无法实现「点击卡片选项即刻执行」。

为实现**点击卡片选项直接发送普通用户消息并立刻触发 AI 回复**，推荐采用 **Native Dispatch 方案**：

#### 1. 核心机制与原理
- **不要使用 `data-slash`**：只要元素带有 `data-slash` 或调用 `triggerSlash`，RP-Hub 的平台层就会拦截并放入暂存区。
- **跨 iframe 向上寻址宿主输入框**：通过遍历 `window.parent` 链，定位宿主聊天界面的 `textarea[placeholder="输入消息..."]` 与发送按钮 `button[title="发送"]`。
- **原生原型 Setter 赋值**：直接修改 `.value` 无法触发 Vue 的响应式 `v-model` 更新。必须获取 `HTMLTextAreaElement.prototype` 的 `value` setter 进行调用。
- **派发 `input` 事件并点击发送**：派发 bubbling 的 `input` 事件同步 Vue 内部状态，紧接着调用 `sendButton.click()`，直接发起正常的生成请求。

#### 2. 标准代码实现示例

```html
<!-- HTML 行动按钮规范：使用 data-rp-send 替代 data-slash -->
<div class="action-options">
  <button type="button" data-rp-send="观察四周">观察四周</button>
  <button type="button" data-rp-send="拔剑迎战">拔剑迎战</button>
</div>

<script>
window.sendDirectMessage = function(text) {
  var message = String(text || '').trim();
  if (!message) return;

  try {
    var curWin = window;
    var targetDoc = null;
    var targetWin = null;

    // 向上遍历寻找宿主 DOM
    while (curWin) {
      try {
        var doc = curWin.document;
        if (doc && (doc.querySelector('textarea[placeholder="输入消息..."]') || doc.querySelector('button[title="发送"]'))) {
          targetDoc = doc;
          targetWin = curWin;
          break;
        }
      } catch (err) {}
      if (curWin === curWin.parent) break;
      curWin = curWin.parent;
    }

    if (!targetDoc) {
      targetDoc = window.parent ? window.parent.document : document;
      targetWin = window.parent || window;
    }

    var input = targetDoc.querySelector('textarea[placeholder="输入消息..."]');
    var sendButton = targetDoc.querySelector('button[title="发送"]');

    // 正在生成或页面未就绪时降级
    if (!input || !sendButton || sendButton.disabled) {
      if (window.triggerSlash) { window.triggerSlash('/send ' + message); }
      return;
    }

    // 调用原型 setter 确保 Vue v-model 收到更新
    var proto = targetWin.HTMLTextAreaElement ? targetWin.HTMLTextAreaElement.prototype : Object.getPrototypeOf(input);
    var setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
    if (setter) {
      setter.call(input, message);
    } else {
      input.value = message;
    }

    // 派发 input 事件并触发发送按钮
    input.dispatchEvent(new targetWin.Event('input', { bubbles: true }));
    sendButton.click();
  } catch (error) {
    console.error('直接发送消息失败，回退 triggerSlash:', error);
    if (window.triggerSlash) { window.triggerSlash('/send ' + message); }
  }
};

// 点击事件绑定
document.addEventListener('click', function(event) {
  var btn = event.target?.closest?.('[data-rp-send]');
  if (!btn) return;
  event.preventDefault();
  event.stopPropagation();
  window.sendDirectMessage(btn.getAttribute('data-rp-send'));
});
</script>
```

#### 3. 关键注意事项
1. **普通 User 消息流**：该方案发送的是真实的 `role: user` 消息，在对话流中不会被标记为“卡片交互”气泡，AI 响应与普通输入完全一致。
2. **生成中防护**：当 `sendButton.disabled` 或正在生成时，直接拦截发送，防止打断正在进行的流式传输。

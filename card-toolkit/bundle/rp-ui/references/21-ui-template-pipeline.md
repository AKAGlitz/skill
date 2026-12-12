# UI 模板管线实战经验（原神卡项目总结）

> 基于「提瓦特纪行」原神 RP 卡片开发实战，踩坑总结。每条均为源码验证 + 实际复现的硬伤。

## 铁则 UI-1：双字段陷阱 —— `data.uiTemplates` 与 `extensions.rp_hub_ui_templates` 必须同步

RP-Hub 的 UI 模板在卡片 JSON 中有两个存储位置：

```json
{
  "data": {
    "uiTemplates": [...],                    // ← 导入时优先级最高
    "extensions": {
      "rp_hub_ui_templates": [...]          // ← 导入时优先级最低
    }
  }
}
```

导入优先级（`parseImportedCharacterCard`，core-utils.js 行 653-661）：

```
character.uiTemplates          ← 最高
  > character.ui_templates
  > source.uiTemplates
  > source.ui_templates
  > character.extensions?.ui_templates
  > character.extensions?.rp_hub_ui_templates   ← 最低
  > source.extensions?.ui_templates
  > source.extensions?.rp_hub_ui_templates
```

导出时同时写入两处（core-utils.js 行 763+767）。用 Python/脚本修改模板时必须同时更新两处，否则改动被静默忽略。

## 铁则 UI-2：`{{#if}}` 不被支持

RP-Hub Handlebars 是简化实现（data-services.js 行 1442-1444），所有 `#` 开头标签被跳过原样保留。条件渲染用 data 属性 + CSS 选择器替代。

## 铁则 UI-3：`<ui_template_updates>` 内放什么（★单模板＝裸对象，多模板＝id+variables 数组）

格式（★单模板直接放裸对象；多模板才用 id 数组）：`{"path":value}` ／ `[{"id":"模板ID","variables":{"path":value}}]`。⚠️ **`{"updates":[…]}` 包装与 `reason` 字段都是错的**——单模板下会被判「输出了未定义变量：updates」而整轮作废（见铁则 84）

**单模板时**：标签内**直接放变量对象**，平台自动补模板 id（`return { updates: [{ id:'', variables: parsed }] }`）；
**多模板时**：必须是 `[{"id":"…","variables":{…}}]` 数组，缺 `id` 的成员被丢弃。
用 `key`/`value` 代替 `variables` 一律丢弃；**`reason` 是禁止字段**（见铁则 84）。

## 铁则 UI-4：进度条用 `<div>` 不用 `<span>`，背景色用 `backgroundColor`

`<span>` 是 inline，浏览器忽略 `height:100%` 和百分比 `width`。`style.background` shorthand 序列化不稳定，用 `backgroundColor`。

## 铁则 UI-5：IIFE 内部函数必须 `window.` 暴露

`"use strict"` + IIFE 中 `function foo(){}` 是函数级作用域，外部无法访问。每个需跨作用域调用的函数都必须 `window.foo = foo`。

## 铁则 UI-6：数组变量双写

可见区用 `{{#each}}` 渲染交互卡片；隐藏快照区用 `{{#each}}` 展开 `data-k` 扁平键供 JS 读取。

## 铁则 UI-7：每次变量更新都重新渲染整个 iframe

不是局部 DOM 更新；`attachUiTemplateBlocksToLastAssistant` → `renderUiTemplateHtml` → `renderUiTemplateString` → `renderExecutableHtmlFrame` 完整重建 iframe srcdoc。

## 源码行号速查表（基于 RP-Hub 1.8.x）

| 功能 | 文件 | 行号 | 函数/字段 |
|------|------|------|-----------|
| 模板导入优先级 | core-utils.js | 653-661 | `parseImportedCharacterCard` |
| 模板导出双写 | core-utils.js | 763+767 | `buildCharacterCardData` |
| 导入时清理 | data-services.js | 1322-1328 | `sanitizeUiTemplateImportEntry` |
| 模板规范化 | data-services.js | 1287-1321 | `normalizeUiTemplate` |
| Handlebars 渲染 | data-services.js | 1439-1447 | `renderUiTemplateString` |
| `{{#each}}` 处理 | data-services.js | 1449-1476 | `renderUiTemplateEachBlocks` |
| 路径访问 | data-services.js | 1349-1382 | `getUiTemplateValue` |
| 路径设置 | data-services.js | 1384-1407 | `setUiTemplateValue` |
| 更新块解析 | data-services.js | 1693-1705 | `parseUiTemplateUpdateJson` |
| 更新格式验证 | data-services.js | 1707-1779 | `normalizeUiTemplateUpdateList` |
| 更新应用 | data-services.js | 1800+ | `applyUiTemplateUpdateListToTemplate` |
| iframe 构建 | data-services.js | 1480-1586 | `buildExecutableHtmlDocument` |
| iframe 创建 | data-services.js | 1588-1615 | `createExecutableHtmlIframe` |
| 完整渲染 | data-services.js | 1625-1629 | `renderUiTemplateHtml` |
| 更新块附加 | rphub_app.js | 2511-2530 | `attachUiTemplateBlocksToLastAssistant` |
| 更新处理入口 | rphub_app.js | 2420-2452 | 匿名函数 |
| 导入主流程 | rphub_app.js | 8757-8797 | `processCharacterData` |
| 运行时读取 | rphub_app.js | 2320-2327 | `ensureCurrentUiTemplates` |


## 铁则 UI-8：事件绑定必须加防重属性拦截（`data-tv-bound`）

在 RP-Hub 中，每次变量更新（`applyUiTemplateUpdateListToTemplate`）或 DOM 重绘，UI 模板中的 `tvBindActions(r)` 或初始化绑定函数会被重新执行。

**巨坑**：如果直接在函数内部调用 `el.addEventListener('click', handler)`：
- 随着变量更新和重新绑定，同一个按钮会被重复注册 2 次、3 次乃至数十次事件监听器；
- 用户点击一次按钮，会触发 3 次 `triggerSlash('/send ...')`，导致重复发送消息、状态翻倍扣减、画面逻辑彻底错乱。

**规范写法**：
```javascript
function tvBindActions(r) {
  if (!r) return;
  var acts = r.querySelectorAll('[data-tv-send-action]');
  for (var i = 0; i < acts.length; i++) {
    // 防重标记拦截：已绑定的元素直接跳过
    if (acts[i].getAttribute('data-tv-bound')) continue;
    acts[i].setAttribute('data-tv-bound', '1');
    
    acts[i].addEventListener('click', function (e) {
      e.preventDefault();
      var cmd = this.getAttribute('data-slash') || '';
      if (window.triggerSlash) window.triggerSlash(cmd);
    });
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

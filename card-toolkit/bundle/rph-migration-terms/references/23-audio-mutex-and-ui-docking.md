# 23. 音频互斥协议、UI常驻决策布局与宿主事件委托规范 (Audio Mutex, UI Docking & Host Delegation)

> 基于 RP-Hub 1.8.8+ 实战逆向总结，重点解决：跨沙箱音频混叠与停止、UI 模板重绘导致的“行动界面丢失”错觉、Handlebars 数组路径陷阱、Vue 局部重绘导致按钮失灵，以及全卡乱码熔断机制。

---

## 一、 音频互斥与全局截断标准协议 (Audio Mutex Protocol)

### 1.1 核心痛点
- 开场白 BGM 在玩家点击“确认开局/发送”进入正式剧情后仍在播放；
- 点歌台/战术控制台播放新歌曲时，与开场白或宿主现有音频发生声音混叠；
- UI 模板内的“停止”按钮仅通知 AI 终止生成（`stopGenerate`），未主动停止正在播放的 `<audio>`。

### 1.2 穿透型全局音频停止函数规范
严禁仅对当前 `document` 调用 `pause()`。必须向上穿透多层父窗口遍历所有 `<audio>` 元素：

```javascript
function stopAllAudios() {
  // 1. 停止当前环境所有音频
  try {
    var localAudios = document.querySelectorAll('audio');
    localAudios.forEach(function(a) {
      try { a.pause(); a.currentTime = 0; a.volume = 0; } catch(e) {}
    });
  } catch(e) {}

  // 2. 向上穿透宿主窗口与父层 iframe (最多遍历 6 层)
  try {
    var w = window;
    for (var d = 0; d < 6 && w; d++) {
      try {
        var audios = w.document.querySelectorAll('audio');
        audios.forEach(function(a) {
          try { a.pause(); a.currentTime = 0; a.volume = 0; } catch(e) {}
        });
      } catch(e) {}
      if (w === w.parent) break;
      w = w.parent;
    }
  } catch(e) {}
}
```

### 1.3 关键触发生效点
1. **开场白提交（`sendBtn.onclick`）**：回调第一行必须立即调用 `stopAllAudios()`；
2. **点歌面板点击歌曲（`song.onclick`）**：在为 `audio.src` 赋值播放前，必须先执行 `stopAllAudios()`；
3. **UI 模板停止按钮（`akStopBtn.onclick`）**：必须同时触发 `stopAllAudios()` 和 `stopGenerate`。

---

## 二、 UI 模板重绘与常驻行动决策布局 (Docked Action Pattern)

### 2.1 错觉根因
RP-Hub 在 AI 输出 `<ui_template_updates>` 变量更新后，会调用 `attachUiTemplateBlocksToLastAssistant` 全量重新渲染 iframe srcdoc。如果将“战术行动选项”放在深层 Tab（如 Tab 3），每次重绘页面都会重置回 Tab 0（主角），导致玩家误以为“行动界面缩起来了”或“没有行动选项”。

### 2.2 解决方案：双重加固架构

```
┌────────────────────────────────────────────────────────┐
│  PRTS TERMINAL  [🟢 L2防护中]      早晨 · 08:30 · DAY 1 │
├──────────────┬──────────────┬──────────────┬───────────┤
│    主 角     │    物 品     │    干 员     │   行 动   │ ← Tab 切换（带 localStorage 状态记忆）
├──────────────┴──────────────┴──────────────┴───────────┤
│                                                        │
│   [ 当前选中的 Tab 页面内容：身份/背包/干员/档案中枢 ]   │
│                                                        │
├────────────────────────────────────────────────────────┤
│ ▍战术行动决策 (全局常驻 Dock，随时直观可见)            │
│ ┌─────────────────────────┐ ┌────────────────────────┐ │
│ │ ① 探索周围             │ │ ② 与干员交谈          │ │
│ └─────────────────────────┘ └────────────────────────┘ │
│ ┌─────────────────────────┐ ┌────────────────────────┐ │
│ │ ③ 推进任务             │ │ ④ 查看状态            │ │
│ └─────────────────────────┘ └────────────────────────┘ │
│ [ ▶ 执行战术：推进任务 (一键发送) ]  [ ⏹ 停止所有音频 ]│
└────────────────────────────────────────────────────────┘
```

1. **Tab 状态记忆（Tab Persistence）**：
   ```javascript
   var AK_TAB_KEY = 'ak_last_active_tab';
   function switchTab(idx) {
     // ...切换 active 类
     try { localStorage.setItem(AK_TAB_KEY, idx); } catch(e) {}
   }
   // iframe 重绘加载时自动恢复
   try {
     var lastTab = localStorage.getItem(AK_TAB_KEY);
     if (lastTab !== null && document.getElementById('ak-page-' + lastTab)) {
       switchTab(lastTab);
     }
   } catch(e) {}
   ```
2. **全局常驻行动 Dock**：
   重要行动选项（`action_1~4`）必须同时支持直接在常驻 Dock 中高亮选中，杜绝被嵌套 Tab 隐藏。

---

## 三、 Handlebars 简化引擎的复杂数组与路径规范

### 3.1 核心铁律
1. **严禁在模板中使用 `{{#if}}`**（铁则 UI-2：RP-Hub 会跳过所有 `#` 开头非 each 标签，导致 DOM 错乱）；
2. **数组直接取值原则**：
   在 `{{#each surrounding}}` 内部，变量上下文已自动解构到当前项，**严禁写 `{{char.name}}` 或 `{{#each surrounding as char}}`**，必须直接使用 `{{name}}`、`{{profession}}`、`{{trust}}`、`{{physio}}`、`{{inner}}`；
3. **空槽位纯 CSS 隐藏**：
   ```html
   <div class="ak-char" data-name="{{name}}" data-active="{{active}}">
     <!-- 内容 -->
   </div>
   ```
   ```css
   /* 自动隐藏空白未分配槽位，无需模板条件判断 */
   .ak-char[data-name=""], .ak-char[data-name="—"], .ak-char[data-active="false"] {
     display: none !important;
   }
   ```

---

## 四、 父主题工具按钮的宿主级事件委托 (Host Event Delegation)

### 4.1 核心痛点
将 PRTS 控制台/点歌台等 launcher 按钮注入到底部 `.input-island` 后，玩家在移动端输入文字或触发输入框焦点变化时，Vue Virtual DOM 会局部重绘 `.input-island`，导致直接绑定在原生 DOM 元素上的 `onclick` 失效。

### 4.2 解决方案：宿主顶层捕获事件委托
在宿主窗口根 `document` 注入单例捕获监听器，任何重绘均不影响点击命中：

```javascript
function ensureThemeInjected(hostWin) {
  var doc = hostWin.document;
  
  // 宿主全局事件委托 (单例保护)
  if (!hostWin.__rphub_launcher_delegated) {
    hostWin.__rphub_launcher_delegated = true;
    doc.addEventListener("click", function(e) {
      var target = e.target;
      while (target && target !== doc) {
        if (target.classList && target.classList.contains("arknights-prts-launcher")) {
          e.preventDefault();
          e.stopPropagation();
          openModal(hostWin);
          return;
        }
        target = target.parentNode;
      }
    }, true); // 使用 capture 捕获阶段拦截
  }

  ensureLauncherSlot(hostWin);
}
```

---

## 五、 全卡乱码扫描与 `\ufffd` 熔断校验机制

在多渠道合并世界书、正则脚本与 UI 模板时，由于编码转换或抓取截断，经常混入 `\ufffd`（Unicode Replacement Character，展示为 `` 问号方块）。

### 5.1 发布前 CI/Python 自动熔断脚本

```python
import json

with open("card.json", "r", encoding="utf-8") as f:
    card_str = f.read()

ufffd_count = card_str.count("\ufffd")
if ufffd_count > 0:
    raise ValueError(f"❌ 卡片中发现 {ufffd_count} 处 \\ufffd 乱码字符，已触发发布熔断！请清洗后重试。")
else:
    print("✅ 全卡编码校验通过，无 \\ufffd 乱码字符。")
```

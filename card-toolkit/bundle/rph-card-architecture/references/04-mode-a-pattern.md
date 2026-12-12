# 模式 A：多脚本渲染型

## 概述

模式 A 是 RP-Hub 最常用的角色卡架构。通过多个 regex_scripts 协同工作，实现容器包裹、对话气泡、角色高亮、选项按钮、变量隐藏等丰富的正文渲染效果。世界书定义规则和变量系统，rp_hub_ui_templates 配置平台 UI 面板。

## 适用场景

- 需要丰富正文渲染（气泡、容器、高亮）
- 需要平台变量面板
- 传统的 RP 角色卡

## 核心组件

### 1. 正文容器

将 AI 输出的纯文本包裹在自定义 HTML 容器中。

```javascript
// 正则脚本
findRegex: /^(?![\s\S]*?akaglitz)([\s\S]*)$(?=>?)/
replacement: <div class="story-container">$1</div>
placement: [2]  // 仅 AI 输出
```

**关键点**：
- `(?=>?)` 绕过 Protection 分片
- `(?![\s\S]*?akaglitz)` 排除已处理的内容（防止重复包裹）
- replacement 以 `<div>` 开头，满足 startsWithBlockHtml

### 2. FB（悬浮球）注入

在正文前注入可交互的悬浮球 HTML。

```javascript
findRegex: /^(?![\s\S]*?akaglitz)([\s\S]*)$(?=>?)/
replacement: <div class="fb-wrapper" onclick="togglePanel()">⚙</div>$1
placement: [2]
```

FB 功能清单：
- 拖拽定位（touch + mouse）
- 状态切换（展开/收起）
- 音乐播放控制
- SVG 图标（12种）
- 动画过渡
- 事件监听（41种）
- DOM 操作（48+40种）

### 3. 开场白注入

```javascript
// 开场白通过 first_mes 字段直接 HTML
// 或通过正则脚本注入到首条消息
findRegex: /^(?![\s\S]*?akaglitz)([\s\S]*)$(?=>?)/
placement: [2]
```

开场白与容器/FB 的协同：

| 组件 | 执行顺序 | 依赖 |
|------|---------|------|
| 容器 | 最先 | 无 |
| FB | 容器后 | 容器已存在 |
| 开场白 | FB后 | 容器+FB已存在 |
| 气泡 | 开场白后 | 容器已存在 |
| 高亮 | 气泡后 | 气泡已存在 |
| 选项 | 高亮后 | 无 |
| 变量隐藏 | 最后 | 无 |

### 4. 对话气泡

将 `角色名:对话内容` 格式转为气泡 HTML。

```javascript
findRegex: /^(.+?)：(.+)$/gm
replacement: <div class="bubble"><span class="name">$1</span><span class="text">$2</span></div>
placement: [2]
```

### 5. 角色名高亮

```javascript
// 高亮角色名（使用 Unicode 转义避免 Protection）
findRegex: /(角色A|角色B|角色C)/g
replacement: <span class="char-name">$1</span>
placement: [2]
```

### 6. 术语高亮

```javascript
findRegex: /(术语甲|术语乙|术语丙|专有物)/g
replacement: <span class="term">$1</span>
placement: [2]
```

**注意**：含 `<>` 的正则走 DIRECT 模式，会操作整段文本。如果只想操作纯文本碎片，需要确保正则不含 `<>`（使用 Unicode 转义或 class 选择器）。

### 7. 选项按钮

```javascript
findRegex: /\[options\]([\s\S]*?)\[\/options\]/g
replacement: <div class="options"><button onclick="triggerSlash('选择$1')">$1</button></div>
placement: [2]
```

### 8. 变量隐藏

```javascript
// 隐藏 magia_data 变量块
findRegex: /<magia_data>[\s\S]*?<\/magia_data>/g
replacement: (空)
placement: [2]
```

变量标签处理（5种）：

| 标签 | 处理方式 |
|------|---------|
| `<magia_data>...</magia_data>` | 隐藏（替换为空） |
| `<event:xxx>` | 隐藏 |
| `<stat:xxx>` | 转为状态面板 |
| `<scene:xxx>` | 转为场景标题 |
| `<item:xxx>` | 转为物品图标 |

## 正则脚本执行顺序

模式 A 的典型 11 步执行顺序：

| 步骤 | 脚本 | 功能 | placement |
|------|------|------|-----------|
| 0 | Auto Replace {{user}} | 替换用户名 | [1,2] |
| 1 | 容器包裹 | 包裹正文 | [2] |
| 3-4 | FB注入 | 悬浮球 | [2] |
| 5 | 开场白替换 | 首条消息 | [2] |
| 6-9 | 对话气泡 | 气泡格式化 | [2] |
| 10-25 | 高亮+选项 | 名字/术语/选项 | [2] |
| 26-30 | 变量隐藏 | magia_data | [2] |
| 33 | 地点上色 | 场景名 | [2] |
| 34 | 物品上色 | 物品名 | [2] |
| 35 | 数值上色 | 数值变化 | [2] |
| 36 | 隐藏标签 | event标签 | [2] |
| 37 | NAI画图 | 生图（最后执行） | [2] |

## CSS 样式模板

```css
/* 正文容器 */
.story-container {
    background: var(--story-bg);
    border-radius: 12px;
    padding: 16px 20px;
    margin: 8px 0;
}

/* 对话气泡 */
.bubble {
    display: flex;
    flex-direction: column;
    margin: 8px 0;
    padding: 8px 12px;
    border-radius: 8px;
    background: var(--bubble-bg);
}
.bubble .name { font-weight: 600; color: var(--accent); }
.bubble .text { margin-top: 4px; }

/* 角色名高亮（★色值取自本卡自己的配色基调，此处用变量占位——
   不要把示例色当规范抄走，每张卡的用色是它自己的设计决策） */
.char-name {
    color: var(--char-name-color, var(--accent));
    font-weight: 600;
}

/* 术语高亮（★同样取自本卡自己的配色基调，示例用变量占位） */
.term {
    color: var(--term-color, var(--accent));
    font-weight: 500;
}

/* 选项按钮 */
.options button {
    display: block;
    width: 100%;
    padding: 10px 16px;
    margin: 4px 0;
    border: 1px solid var(--bubble-line);
    border-radius: 8px;
    background: var(--story-bg);
    cursor: pointer;
    transition: all 0.2s;
}
.options button:hover {
    background: var(--bubble-bg-strong);
    border-color: var(--accent);
}
```

## IIFE 隔离

```javascript
// 在 replacement 中使用 IIFE 避免全局污染
<script>
(function(){
    var panelOpen = false;
    window.togglePanel = function() {
        panelOpen = !panelOpen;
        document.querySelector('.fb-panel').style.display = panelOpen ? 'block' : 'none';
    };
})();
</script>
```

## 上线前检查（模式 A）

- [ ] 正则后的文本以 `<div>` 或 `<style>` 开头
- [ ] 容器正则含 `(?=>?)` 绕过 Protection
- [ ] 禁用脚本设 `enabled: false`
- [ ] CSS 中 CJK 字符已 Unicode 转义
- [ ] 正文中不出现变量名
- [ ] 选项按钮使用 `triggerSlash()` 发送
- [ ] magia_data 标签已隐藏
- [ ] onmouseover/onload 未使用（改用 onclick）

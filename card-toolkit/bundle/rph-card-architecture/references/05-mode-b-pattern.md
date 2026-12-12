# 模式 B：自包含应用直连型

## 概述

模式 B 用单个 regex_script 将标记（如 `<<<Typhoon>>>`）替换为完整的 HTML 应用。应用内通过 iframe sandbox 运行，自带 UI 和状态管理，直连 `/v1/chat/completions` API。

## 适用场景

- GalGame 类单窗口游戏
- 需要复杂交互界面
- 需要独立状态管理
- 场景/立绘/BGM 动态切换

## 核心架构

```
AI 输出含 <<<Marker>>> 标记
    ↓
正则脚本替换标记为完整 HTML（370KB+）
    ↓
startsWithBlockHtml 判定 → DOMPurify → iframe sandbox 渲染
    ↓
iframe 内: 自带 UI + 场景/立绘/BGM 系统
    ↓
用户交互 → triggerSlash() → API 直连 → 解析 AI 响应
```

## 标记替换

```javascript
// 唯一的正则脚本
findRegex: /<<<Typhoon>>>/g
replacement: <!DOCTYPE html><html>...完整应用HTML...</html>
placement: [2]  // 仅 AI 输出
```

**注意**：`<<<Typhoon>>>` 本身含 `<>`，天然走 DIRECT 模式，不需要 `(?=>?)`。

## iframe sandbox 配置

```html
<iframe srcdoc="..." sandbox="allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-modals allow-same-origin allow-downloads allow-pointer-lock allow-presentation allow-top-navigation-by-user-activation">
</iframe>
```

**注意**：平台 `createExecutableHtmlIframe` 自动注入：
- meta viewport
- resetStyle（含 .sinan-hud CSS）
- jQuery 3.7.1 CDN
- scriptShim（window.triggerSlash 代理 + 自动高度更新）

## 资源映射表

```javascript
// 场景背景
const bgs = {
    '主界面': base + 'beijing.png',
    '食堂': bgBase + encodeURIComponent('食堂') + '.png',
    '教室白天': bgBase + encodeURIComponent('教室白天') + '.png'
};

// 角色立绘（角色名-表情格式）
const portraits = {
    '角色A-认真': base + 'A-RZ.png',
    '角色A-吐槽': base + 'A-TC.png',
    '角色B-发呆': base + 'B-FD.png'
};

// BGM
const music = {
    '日常': base + 'BGM/RC.aac',
    '温暖': base + 'BGM/WN.mp3',
    '悲伤': base + 'BGM/BS.mp3'
};

// CG
const cgs = {
    '关键场景': base + 'CG/transform.png'
};

// 音效
const sfx = {
    'click': base + 'SFX/click.mp3',
    'transition': base + 'SFX/transition.mp3'
};

window.__ASSET_MAPS__ = { bgs, portraits, cgs, music, sfx };
```

## AI 输出格式

```
[scene:教室白天]
[bgm:日常]
[sfx:上课铃]
旁白：九月。高三。教室里的风扇还在转。
角色C(开朗笑)：诶你暑假去了哪——
角色A(吐槽脸)：冰的？大夏天谁喝冰的。
[cg:关键场景]
[options]
走向角色C
走向角色A
走向角色B
[/options]
[ending:毕业典礼]
[input-only]你想说什么？[/input-only]
```

| 标签 | 功能 | 示例 |
|------|------|------|
| `[scene:场景名]` | 切换背景 | `[scene:食堂]` |
| `[bgm:曲名]` | 播放BGM | `[bgm:日常]` |
| `[sfx:音效名]` | 播放音效 | `[sfx:click]` |
| `[cg:事件名]` | 显示CG | `[cg:关键场景]` |
| `角色名(表情):对话` | 显示立绘+对话 | `角色A(认真):你好` |
| `[options]...[/options]` | 选项按钮 | 每行一个选项 |
| `[ending:标题]` | 结局画面 | `[ending:毕业典礼]` |
| `[input-only]提示[/input-only]` | 自由输入 | `[input-only]你想说什么？[/input-only]` |

## 解析器核心函数

### extractPacket

```javascript
function extractPacket(text) {
    var packet = {
        scene: null, bgm: null, sfx: null, cg: null,
        dialogues: [], options: [], ending: null,
        inputOnly: null
    };

    // 解析 [scene:xxx]
    var sceneMatch = text.match(/\[scene:([^\]]+)\]/);
    if (sceneMatch) packet.scene = sceneMatch[1];

    // 解析 [bgm:xxx]
    var bgmMatch = text.match(/\[bgm:([^\]]+)\]/);
    if (bgmMatch) packet.bgm = bgmMatch[1];

    // 解析 [cg:xxx]
    var cgMatch = text.match(/\[cg:([^\]]+)\]/);
    if (cgMatch) packet.cg = cgMatch[1];

    // 解析 [options]...[/options]
    var optMatch = text.match(/\[options\]([\s\S]*?)\[\/options\]/);
    if (optMatch) {
        packet.options = optMatch[1].trim().split('\n').filter(Boolean);
    }

    // 解析对话: 角色名(表情):对话
    var lines = text.split('\n');
    lines.forEach(function(line) {
        var m = line.match(/^(.+?)\((.+?)\):(.+)$/);
        if (m) packet.dialogues.push({
            name: m[1], emotion: m[2], text: m[3]
        });
    });

    return packet;
}
```

### parseRaw

```javascript
function parseRaw(text) {
    var raw = { narration: [], dialogues: [] };
    text.split('\n').forEach(function(line) {
        line = line.trim();
        if (!line) return;
        if (/^\[/.test(line)) return;  // 跳过标签行
        var m = line.match(/^(.+?)\((.+?)\):(.+)$/);
        if (m) {
            raw.dialogues.push({ name: m[1], emotion: m[2], text: m[3] });
        } else {
            raw.narration.push(line);
        }
    });
    return raw;
}
```

### switchScene

```javascript
function switchScene(sceneName) {
    var bg = document.getElementById('bg');
    bg.style.opacity = '0';
    setTimeout(function() {
        bg.src = bgs[sceneName] || '';
        bg.style.opacity = '1';
    }, 300);
}
```

## HTML 结构

```html
<img class="bg" id="bg" alt="场景背景">
<img class="cg" id="cg" alt="剧情CG" style="display:none">
<img class="sprite" id="sprite" alt="角色立绘">
<div class="name"><strong id="name"></strong></div>
<div class="dialogue" id="dialogue"></div>
<div class="options" id="options"></div>
<audio id="audio" loop preload="none"></audio>
<audio id="sfx-audio" preload="none"></audio>
```

## 存档系统

```javascript
const SAVE_KEY = 'my_game_save';

function saveGame() {
    var state = {
        scene: currentScene,
        bgm: currentBgm,
        dialogueIndex: dialogueIndex,
        variables: gameVariables
    };
    localStorage.setItem(SAVE_KEY, JSON.stringify(state));
}

function loadGame() {
    var saved = localStorage.getItem(SAVE_KEY);
    if (saved) {
        var state = JSON.parse(saved);
        currentScene = state.scene;
        currentBgm = state.bgm;
        dialogueIndex = state.dialogueIndex;
        gameVariables = state.variables;
        return true;
    }
    return false;
}
```

## CORE_PROMPT 设计

```
你是游戏引擎。每次输出必须包含:
1. [scene:场景名] 或 [scene:不变]（保持当前场景）
2. [bgm:曲名] 或 [bgm:不变]（保持当前BGM）
3. 旁白或角色对话（角色名(表情):对话）
4. [options]选项列表[/options]（除非是结局）

可用场景: 教室白天/食堂/走廊/校门口
可用BGM: 日常/温暖/悲伤/紧张
可用表情: 每角色5-8个固定表情标签
禁止使用不存在的场景名、BGM名、表情名
```

## OUTPUT_GUARD

```javascript
// 强制每轮以选项结尾
if (!packet.options.length && !packet.ending && !packet.inputOnly) {
    // 自动添加默认选项
    packet.options = ['继续'];
}
```

## 模式 A vs 模式 B 对比

| 维度 | 模式 A | 模式 B |
|------|--------|--------|
| 正则脚本数 | 10-39个协同 | 1个标记替换 |
| replacement大小 | 每个几百字符 | 单个300KB+ |
| UI复杂度 | 气泡/高亮/选项 | 完整应用界面 |
| 状态管理 | magia_data变量 | localStorage |
| API调用 | 平台代理 | iframe内直连 |
| 交互方式 | triggerSlash | triggerSlash + 内部处理 |
| 渲染方式 | DOMPurify直接注入 | iframe sandbox |
| 适用类型 | 传统RP角色卡 | GalGame/交互游戏 |
| 调试难度 | 中等（多脚本协同） | 高（单文件巨大） |
| 资源管理 | 无/简单 | 完整映射表系统 |
| 存档 | 无/平台管理 | localStorage 自管理 |

## 模式选择决策表

| 需求 | 推荐模式 |
|------|---------|
| 传统文字RP | A |
| 需要气泡/高亮 | A |
| GalGame风格游戏 | B |
| 需要场景/立绘/BGM切换 | B |
| 需要复杂UI面板 | B |
| 快速开发 | A |
| 最大自由度 | B |
| 需要存档系统 | B |

# UI 模板系统

## 概述

UI 模板系统允许在角色卡中定义可交互的 HTML 面板，通过变量系统与 AI 输出联动。AI 可以通过 `<ui_template_updates>` 块更新模板变量，实现动态 UI 更新。

## 数据结构

### normalizeUiTemplate（app.js 行 2621-2644）

```javascript
{
    id: template.id || generateUUID(),
    name: "UI模板",
    enabled: true,
    scope: 'character' | 'global',
    order: 100,
    placement: 'top' | 'bottom',      // 默认 'bottom'
    htmlTemplate: stripUiTemplateCodeFence(...),  // 剥离 ```html 围栏
    initialVariableState: inferInitialUiTemplateState(...),
    variableState: {},                  // 运行时变量状态
    variableSchema: "",                 // JSON 字符串（可为对象或字符串）
    changeLog: [],                      // 变更日志（最多50条）
    runtimeByCharacter: {},             // 全局模板按角色存储运行时状态
    updateMode: 'merge'                 // 合并模式
}
```

### inferInitialUiTemplateState（app.js 行 2599-2619）

```javascript
// 优先用 initialVariableState
// 否则取 variableState / variables
// 通过 changeLog 反推初始状态（取每 key 最早的 from 值）
```

### ★导入时的模板取值顺序（多字段分叉陷阱 · 2026-12-05 实测定案）

`parseImportedCharacterCard`（core-utils.js:706-741）解析导入卡时，按**短路优先级**取 UI 模板：

```javascript
const uiTemplates = character.uiTemplates          // 1. data.uiTemplates ←宿主实际读这份
    || character.ui_templates                       // 2. data.ui_templates
    || source.uiTemplates
    || source.ui_templates
    || character.extensions?.ui_templates           // 5. extensions.ui_templates
    || character.extensions?.rp_hub_ui_templates    // 6. extensions.rp_hub_ui_templates
    || [];
```

**短路 `||` 语义**：只要第一优先字段非空数组，**后面所有字段一概不读**。卡里多字段并存且内容不同时，位阶第一的那份就是唯一生效的。

**分叉怎么发生**：早期卡是单字段（v2 时代 `ui_templates`），后加 `rp_hub_ui_templates`（RP-Hub 专属），再后 `data.uiTemplates`（v3 规范）。历史 build 脚本有的只写 extensions 份、有的只写 data 份——**当一张卡同时携带两份且只被半途 patch 过，旧面板就永远活在被优先读取的那份里**。

**防复发闸门（写成工具，不靠人记）**：
1. 四路字段全量同步：`data.uiTemplates` / `data.ui_templates` / `extensions.ui_templates` / `extensions.rp_hub_ui_templates`，内容 byte 级一致；
2. 内容摘要比对（sha256，剔除导入时本来就会被剥掉的 `changeLog`/`runtimeByCharacter`/`id`）；**禁止用长度判断**——同长 ≠ 同内容；
3. jsdom/验收断言必须用第一优先字段（`data.uiTemplates`）构造测试对象；
4. 交付流程：同步 → audit → pack → 同步复检，四步全绿才放行。
   参考实现：`card-toolkit/scripts/sync_ui_fields.py`（检测非零退出／`--fix` 修复）。

## 变量路径访问

### getUiTemplateValue（app.js 行 2705-2800）

支持的路径语法：

| 路径 | 含义 |
|------|------|
| `this` | 当前上下文 |
| `.` | 当前上下文 |
| `key` | 直接键 |
| `items.0.name` | 数组索引访问 |
| `root.xxx` | 从根开始 |
| `../xxx` | 父级回溯 |
| `alias.xxx` | 别名访问 |
| `@index` | 循环索引 |
| `@number` | 循环序号（1-based） |
| `@first` | 是否首个 |
| `@last` | 是否末个 |
| `@key` | 对象键名 |

### setUiTemplateValue

```javascript
// 支持 items.0.name 路径设置
// 解析路径字符串，逐层访问/创建
```

## 模板渲染引擎

### renderUiTemplateString（app.js 行 2802-2810）

```javascript
// 1) 先处理 {{#each path as alias}}...{{else}}...{{/each}}
//    最多 50 轮嵌套
// 2) 再用 /\{\{\s*([^{}]+?)\s*\}\}/g 替换变量
//    跳过 'else' / '#' 开头 / '/' 开头
```

### 模板语法

```html
<!-- 变量替换 -->
<div>当前回合: {{turn}}</div>
<div>生命值: {{stats.hp}}/{{stats.maxHp}}</div>

<!-- 条件渲染 -->
{{#if stats.hp > 0}}
<span class="alive">存活</span>
{{else}}
<span class="dead">阵亡</span>
{{/if}}

<!-- 循环渲染 -->
{{#each inventory as item}}
<div class="item">
    <span>{{item.name}}</span>
    <span>{{item.count}}</span>
</div>
{{else}}
<div class="empty">背包为空</div>
{{/each}}
```

## AI 变量更新协议

### 更新块格式

```
<ui_template_updates>
单模板（本卡只有 1 个 uiTemplate）：{"变量路径":"新值","另一个键":123}
多模板（>1 个）：[{"id":"模板id","variables":{"变量路径":"新值"}}]
</ui_template_updates>
```

### 解析正则

```javascript
// app.js 行 3032
const updateRegex = /<ui_template_updates\b[^>]*>([\s\S]*?)<\/ui_template_updates>/i;
```

### 容错处理

```javascript
// normalizeUiTemplateUpdateList (行 3092-3098)
// 支持 ```json 代码块包裹
// 支持对象/数组多种 JSON 形态
// 空块也要输出（无变化时）
```

### 应用更新

```javascript
// applyUiTemplateUpdateListToTemplate (行 3100-3138)
// 按 id 或 name 匹配模板
// JSON.stringify(oldValue) !== JSON.stringify(value) 才记录变更
// changeLog 单条: {id, time, source, model, turn, changes: {key: {from, to}}, reason}
// changeLog 上限 50 条（行 3132）
```

## 主模型分析注入

```javascript
// buildMainModelUiTemplateUpdatePrompt (行 3041-3067)
// 仅当 settings.uiTemplateEnabled && settings.uiTemplateMainModelAnalysis 时生成
// depth=1 插入
// 内容: 告诉AI当前变量状态 + 要求输出 <ui_template_updates> 块
```

## 变量状态注入

```javascript
// buildUiTemplateContextSystemPrompt (行 3244+)
// 标签: <ui_template_state_context>
// 仅当 settings.uiTemplateInjectContext 时启用
// 将当前变量状态注入给模型作为参考
```

## UI 模板智能分析

```javascript
// 每个启用的 UI 模板独立调用 uiTemplateModel（可与聊天模型不同）
// 取最近 uiTemplateAnalysisDepth 条（默认4条，范围4-8）作为分析素材
// 分析结果用于决定变量更新

// 消息存储: msg.uiTemplateBlocks = {top: [], bottom: []}
```

## 模板渲染容器

```css
/* styles.css 行 2261-2316 */
.ui-template-render {
    /* 强制 box-sizing: border-box */
}

.ui-template-message-block-top { /* 消息顶部模板 */ }
.ui-template-message-block-bottom { /* 消息底部模板 */ }
.ui-template-pending-card { /* 待生成模板卡片 */ }
```

## 导入兼容

```javascript
// extractUITemplatesValue (CC协作台)
// 依次尝试:
// value.extensions.rp_hub_ui_templates
// value.extensions.ui_templates
// value.uiTemplates
// value.ui_templates
```

## 导出格式

```javascript
// card-utils.js 行 309-325 toUiTemplateExportEntry
{
    id: template.id,
    name: template.name,
    enabled: template.enabled,
    scope: template.scope,
    order: template.order,
    placement: template.placement,
    htmlTemplate: template.htmlTemplate,
    initialVariableState: template.initialVariableState,
    variableSchema: template.variableSchema,
    updateMode: template.updateMode
}
```

## 典型变量清单（magia_data）

```javascript
// 常见变量结构示例
{
    turn: 0,                    // 回合数
    day: 1,                     // 游戏天数
    phase: "S01",               // 当前阶段
    stats: {
        hp: 100, maxHp: 100,
        mp: 50, maxMp: 50,
        ps: 0,                  // 心理值
        ts: 0,                  // 体能值
        wld: 0                  // 意志值
    },
    inventory: [
        {id: 1, name: "手机", count: 1, icon: "📱"}
    ],
    relationships: {
        "可可": { trust: 50, mood: "neutral" },
        "绫音": { trust: 30, mood: "happy" }
    },
    flags: {
        metWitch: false,
        hasPhone: true
    }
}
```

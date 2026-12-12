# CC 角色卡协作台

## 概述

CC角色卡协作台是一个单文件零依赖的 RP-Hub 角色卡协作制作工具，支持 AI 辅助编辑、正则渲染链预览、世界书质量检查、插件/提示词包扩展。

## 卡片数据模型

### emptyChar()

```javascript
function emptyChar(){
  var c = {
    id: uid(), name: "", description: "", personality: "", scenario: "",
    first_mes: "", creator_notes: "",
    tags: [], avatar: null, avatar_prompt: "", talkativeness: "0.5", fav: false,
    extensions: {},  // 含 rp_hub_watermark
    depth_prompt: {prompt:"", depth:4, role:"system"},
    worldInfo: [],        // 内部名（导出为 character_book）
    regexScripts: [],     // 内部名（导出为 regex_scripts）
    uiTemplates: [],      // 内部名（导出为 rp_hub_ui_templates）
    alternate_greetings: [],
    workspaceChats: createDefaultWorkspaceChats(),    // 7工作区独立聊天
    workspaceBranches: createDefaultWorkspaceBranches(),
    collabNotes: [], memories: [],
    editEvents: [],       // 最多50条
    editRecords: [],      // 最多10条
    chatSettings: { contextMessageLimit:50, autoCompaction:false, autoCompactionThreshold:80 }
  };
  markWatermark(c);  // extensions.rp_hub_watermark = "rp-hub"
  return c;
}
```

### 工作区隔离

7个内置工作区，各有独立聊天记录和分支：

```javascript
["chat", "general1", "general2", "general3", "worldbook", "regex", "uitemplate"]
```

## CC_PATCH 协议

### 意图三分流

| 意图 | 触发条件 | AI行为 |
|------|---------|--------|
| A.普通讨论 | 提问/吐槽/脑暴 | 正常讨论，禁止询问写入 |
| B.修改方案 | "整理成方案/看看怎么改" | 给方案不写入 |
| C.正式写入 | "写入/修改/应用/保存" | 输出 `<cc-edit>[CC_PATCH][/CC_PATCH]</cc-edit>` |

### PATCH 隐藏块

```html
<cc-edit>
[CC_PATCH]
JSON数组
[/CC_PATCH]
</cc-edit>
```

### 5种操作类型

```json
// set - 设置字段值
[{"op":"set","target":{"field":"personality"},"value":"新性格"}]

// set - 设置世界书条目
[{"op":"set","target":{"field":"worldInfo","index":5},"value":{...}}]

// add - 添加条目
[{"op":"add","target":{"field":"worldInfo"},"value":{...}}]

// delete - 删除条目
[{"op":"delete","target":{"field":"worldInfo","index":3}}]

// findReplace - 查找替换
[{"op":"findReplace","target":{"field":"first_mes"},"find":"旧文本","replace":"新文本"}]

// replaceAll - 全局替换（支持模糊匹配）
[{"op":"replaceAll","target":{"field":"personality"},"find":"旧词","replace":"新词"}]
```

## 正则实验室

### rlabApplyRegex 渲染链

```javascript
// CC协作台模拟器版本的 processRegex
function rlabApplyRegex(text, role, depth) {
    // 1. NAI画图正则排到最后
    // 2. 逐个脚本执行:
    //    - 跳过未选中/disabled/promptOnly
    //    - placement 过滤
    //    - 深度过滤
    //    - 解析 /pattern/flags + (?s)(?i)(?m)
    //    - Protection 保护（比平台版更详细）
}
```

### CC版 Protection（比平台版更全面）

```javascript
// CC版额外保护: <html>块、<script>块、<style>块、<cot>、代码块、行内代码
// 平台版 protectionPattern 在 card-utils.js，CC版在协作台内部
// 两者保护范围一致，但 CC 版用于离线预览
```

## 插件系统

### CC_RegisterPlugin

```javascript
function CC_RegisterPlugin(def) {
    // def: {id, name, icon, description, version,
    //       init, activate, deactivate,
    //       getSystemPrompt, getMainSystemPrompt,
    //       renderPanel, onSend, onResponse,
    //       workspaces: {baseId, maxCount(1-3), icon, label, permissions}}
}

// 插件 API:
// getChar/getCharRef/getWI/getRX/getUI/getMsgs/getWorkspace/getModel/getOpt
// saveChars/pushMsg
// toast/openModal/closeModal/render/renderChat
// uid/esc/cloneObj/copyText/estimateTokens/renderMd
// chatUrl/getApiHeaders/readStream
// buildFullCardReferenceBlock/buildSystemPrompt
// getPlugins
// WORKSPACE_LABELS/FIELD_LABELS
```

## 提示词包系统

### 数据结构

```javascript
{
    _type: "cc_prompt_pack", _version: 2,
    id, name, icon, version, author, description,
    features: {mainPrompt, semanticEngine, recallCodes, manualPins, injectRecallCatalog},
    workspaces: {baseId, maxCount, icon, label, permissions},
    mainPrompt: "",
    subPrompts: [{id, recallCode, content, semantic, userToggleable, defaultPinned, group}],
    recallCatalogPrompt: "",
    semanticGlobals: {},
    panel: {showEngineToggles, showSubPromptList, showInjectionPreview, showStats, groups},
    perPackSettings: [{key, label, type, min, max, step, default, options}],
    customCSS: "",
    enabled: true
}
```

### 语义引擎接口

```javascript
window.CCSemanticEngine = {
    recall: function(inputBundle, subPrompts, globals) {
        return { selected: ["sub1","sub3"], all: ["sub1","sub2","sub3"] };
    }
};
```

### IndexedDB 存储

```javascript
// PackDB: 库名 "CC_PromptPacks", Store "packs"
// localStorage 键:
// cc_pack_enabled_<id>, cc_pack_tab_<id>, cc_pack_settings_<id>
// cc_pack_sem_<id>_<charId>, cc_pack_rec_<id>_<charId>, cc_pack_pins_<id>_<charId>
```

## 存储架构

### IndexedDB 四模块

| 模块 | 库名 | Store | 用途 |
|------|------|-------|------|
| DB | CCv10 | kv | 通用KV |
| AvatarCache | CC_Avatars | av | 头像缓存 |
| CharDB | CC_CharShards | chars | 角色分片 |
| PackDB | CC_PromptPacks | packs | 提示词包 |

### 分片存储

```javascript
// localStorage 分片备份:
// cc_char_index — 角色 ID 列表
// cc_char_<id> — 单角色分片（清空base64头像）

// 只写签名变化的角色 (fastCharSig + _charDirtySig)
// QuotaExceededError 二次验证 (_cc_quota_test)
// 孤儿分片恢复
```

## UI 布局

### 8标签页

| 标签 | 功能 |
|------|------|
| 聊天 | AI对话 |
| 记忆 | 协作笔记 |
| 修改 | 修改记录与Diff |
| 基本 | 基本字段 |
| 详细 | 详细设置 |
| 世界书 | WI编辑 |
| 正则 | 正则编辑 |
| UI模板 | 模板编辑 |

### 主题与字体

- 深色/浅色: `data-theme` 属性
- 字体族: modern/serif/mono (`data-app-font`)
- 字号: `--cc-ui-font-size` CSS变量

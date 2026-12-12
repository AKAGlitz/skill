# 卡片数据模型

## chara_card_v3 规范

### 导出格式

```javascript
// core-utils.js 行 327-360 buildCharacterCardData
{
    spec: "chara_card_v3",
    spec_version: "3.0",
    data: {
        name, description, personality, first_mes, creator_notes,
        character_version: "",
        alternate_greetings: [],
        extensions: {
            rp_hub_watermark: "rp-hub",
            regex_scripts: [...],           // 正则脚本
            rp_hub_ui_templates: [...]      // UI模板（仅当 includeUiTemplates）
        },
        character_book: {                   // 世界书（仅当有条目）
            entries: [...]
        }
    }
}
```

### 导入字段提取优先级

```javascript
// app.js 行 9577-9648
// V2 包装: rawData.data 优先
name        ← charData.name || charData.char_name
description ← charData.description || charData.char_persona
character_book ← charData.character_book || rawData.character_book
regex_scripts ← charData.extensions.regex_scripts || rawData.extensions.regex_scripts
              || charData.regex_scripts || rawData.regex_scripts

// UI模板 7路回退:
uiTemplates ← charData.uiTemplates
            || charData.ui_templates
            || rawData.uiTemplates
            || rawData.ui_templates
            || charData.extensions.ui_templates
            || charData.extensions.rp_hub_ui_templates
            || rawData.extensions.ui_templates
            || rawData.extensions.rp_hub_ui_templates

// discardRemovedCardFields (行 9584-9601):
// 删除 mes_example, system_prompt, post_history_instructions,
//       alternate_greetings, tags, creator, character_version,
//       spec, spec_version, extensions.world, extensions.depth_prompt
```

## 双字段名体系

| 内部名 (camelCase) | 导出名 (snake_case) | 说明 |
|---|---|---|
| `worldInfo` | `character_book.entries` | 世界书 |
| `regexScripts` | `extensions.regex_scripts` | 正则脚本 |
| `uiTemplates` | `extensions.rp_hub_ui_templates` | UI模板 |
| `first_mes` | `first_mes` | 开场白(不变) |
| `depth_prompt` | `extensions.depth_prompt` | 深度提示词 |

### CC_PATCH 字段别名映射

```javascript
// CC协作台补丁内字段别名
character_book → worldInfo
characterbook  → worldInfo
world_info     → worldInfo
worldinfo      → worldInfo
worldbook      → worldInfo
world          → worldInfo
lorebook       → worldInfo
```

## normalizeRegexScript 规范化

```javascript
// app.js 行 2541-2565
const normalizeRegexScript = (script = {}, fallbackScope = 'character') => {
    const normalized = { ...script };

    // 1) disabled → enabled 反转
    if (normalized.disabled !== undefined) {
        normalized.enabled = !normalized.disabled;
        delete normalized.disabled;
    }

    // 2) 字段别名
    normalized.name = normalized.name || normalized.scriptName || "未命名";
    normalized.regex = normalized.regex || normalized.findRegex || "";
    normalized.replacement = normalized.replacement ?? normalized.replaceString ?? "";
    normalized.flags = normalized.flags || normalized.regexFlags || "g";

    // 3) placement 默认 [1,2]
    normalized.placement = normalized.placement || [1, 2];

    // 4) markdownOnly / promptOnly
    normalized.markdownOnly = !!normalized.markdownOnly;
    normalized.promptOnly = !!normalized.promptOnly;
    if (normalized.markdownOnly && normalized.promptOnly) {
        normalized.promptOnly = false;  // 互斥
    }

    // 5) scope 判定
    if (systemRegexNames.includes(normalized.name)) {
        normalized.scope = 'global';  // 强制
    }

    return normalized;
};
```

## 世界书条目数据结构

### 内部格式

```javascript
{
    keys: ["关键词1", "关键词2"],     // 触发关键词
    content: "条目内容",
    name: "",                          // 条目名
    comment: "中文标识",               // 简短标识
    enabled: true,                     // 启用
    constant: false,                   // 常驻触发
    order: 100,                        // 排序值（越大越靠近AI）
    position: "after_char",            // 插入位置
    depth: 4,                          // 深度（仅 at_depth 有效）
    probability: 100,                  // 触发概率
    useProbability: true,              // 启用概率
    useRegex: false,                   // 正则关键词
    scanDepth: null,                   // 扫描深度
    excludeFromContext: false          // 排除出上下文
}
```

### 导出格式（chara_card_v3 兼容）

```javascript
// core-utils.js 行 268-282 toWorldInfoExportEntry
{
    uid: index,
    key: entry.keys,                   // 触发关键词
    keysecondary: [],                  // 二级关键词
    comment: entry.comment,
    content: entry.content,
    constant: entry.constant,
    vectorized: false,
    selective: true,
    selectiveLogic: 0,
    addMemo: true,
    order: entry.order,
    position: entry.position,          // 默认 'at_depth'
    disable: !entry.enabled,           // 反转
    excludeRecursion: false,
    probability: entry.probability,
    useProbability: entry.useProbability,
    depth: entry.depth,
    scanDepth: entry.scanDepth || 2,
    useRegex: entry.useRegex
}
```

### 世界书 entries 解析

```javascript
// app.js 行 9666-9683
// characterBook.entries 为数组 → 直接用
// 为对象 → Object.values()
// characterBook 本身为数组 → 兼容 legacy 格式
```

## PNG tEXt 嵌入

### 导出

```javascript
// exportCharacterPng（app.js，行号随版本漂移）
const pngBytes = await cardUtils.imageUrlToPngBytes(char.avatar, { crossOrigin: "Anonymous" });
const finalPng = cardUtils.injectPngTextChunk(pngBytes, 'chara',
    cardUtils.encodeBase64Utf8(JSON.stringify(v2Data)));
// 下载 (char.name || 'character') + '.png'
```

### 读取

```javascript
// core-utils.js 行 152-205 readPngChunks
// 从 offset=8 开始（跳过 PNG 8字节签名）
// 每块: 4字节长度 + 4字节类型 + 数据 + 4字节CRC
// tEXt: null 分隔 key/value
// iTXt: 支持压缩标志位 + 语言标签

// findPngCharacterPayload (行 207-214):
// 优先 chunks.chara，次选 chunks.ccv3
// 兜底: 找以 { 或 ey(base64 JSON起始) 开头、长度>50 的值

// parseCharacterPayload (行 216-222):
// 先 decodeBase64Utf8 + JSON.parse，失败回退直接 JSON.parse
```

### injectPngTextChunk

```javascript
// core-utils.js 行 401-429
// 在 IHDR 块之后插入 tEXt 块
// createTextChunk (行 379-399): 构造 key\0value，CRC32校验
// CRC32 (行 371-377): 标准 0xEDB88320 多项式
```

### Base64 UTF-8 编解码

```javascript
// core-utils.js 行 130-150
encodeBase64Utf8(str) {
    // encodeURIComponent → unescape → btoa
}
decodeBase64Utf8(b64) {
    // atob → unescape → decodeURIComponent
}
```

## 卡片导入流程

```javascript
// app.js 行 9561-9832 importCharacter
// 支持格式:
// - application/json: JSON.parse → processCharacterData
// - image/png: cardUtils.parsePngCharacterData(buffer)
// - .jsonl: 按行 JSON.parse → 替换 chatHistory

// 正则脚本导入 (行 9687-9754):
// 保留所有原始字段，补全缺失字段
// disabled → enabled = !disabled (行 9741)
// 自动解析 /pattern/flags 格式
// 最终经 normalizeRegexScript 统一
```

## 存储架构

### IndexedDB 模块

| 模块 | 库名 | Store | 用途 |
|------|------|-------|------|
| 平台主库 | RPHubDB | store | 所有业务数据 |
| 旧版兼容 | SillyTavernDB | store | 旧数据迁移 |
| CC协作台-通用 | CCv10 | kv | KV存储 |
| CC协作台-头像 | CC_Avatars | av | 头像缓存 |
| CC协作台-角色 | CC_CharShards | chars | 角色分片 |
| CC协作台-提示词包 | CC_PromptPacks | packs | 提示词包 |

### 平台存储键

```javascript
// 存储前缀: 'rp_hub_'
// 关键键:
rp_hub_characters         // 角色列表
rp_hub_settings           // 设置
rp_hub_presets            // 预设
rp_hub_regex              // 角色正则
rp_hub_global_regex       // 全局正则
rp_hub_worldinfo          // 世界书
rp_hub_global_worldinfo   // 全局世界书
rp_hub_global_ui_templates // 全局UI模板
rp_hub_user               // 用户信息
rp_hub_last_active_char   // 最后活跃角色
```

### CC协作台分片存储

```javascript
// localStorage 分片备份:
cc_char_index    // 角色 ID 列表索引
cc_char_<id>     // 单个角色分片

// 分片时清空 base64 头像（存 AvatarCache）
// 只写签名变化的角色 (fastCharSig)
// QuotaExceededError 二次验证 (_cc_quota_test)
// 孤儿分片恢复 (索引里没有但 localStorage 里有的数据)
```

## ⚠️ 正则脚本双字段分裂陷阱（replacement vs replaceString）【2026-09-06 实战实锤】

### 引擎取值优先级（app.js L3249，processRegex 内）

```javascript
const replacement = script.hasOwnProperty('replacement')
    ? script.replacement                      // ← 只要存在 replacement 字段，永远优先用它！
    : (script.replaceString || '');
```

**结论：当脚本同时存在 `replacement` 与 `replaceString` 时，实际生效的是 `replacement`。
只改 `replaceString` 的修改全部无效——这是"改了没生效/乱码换了个形式/换设备复现"类问题的头号根因。**

### 分裂是怎么产生的（时间线还原，实战案例）

1. RP-Hub 导出卡时 `toRegexExportEntry`（core-utils.js L706）固定写 `replacement`；
   ST 生态工具/历史管线再补写 `replaceString` → 卡内两字段并存。
2. 任何一轮修改若只更新 `replaceString`（最常见！Python 脚本、子代理、手工编辑都默认改它），
   `replacement` 里的旧内容纹丝不动 → 两字段分裂。
3. 引擎永远读旧的 `replacement` → 用户看到旧版渲染，修改者以为已修复。
4. 典型症状：修复点在交付文件里逐项验证存在，但设备上"没有任何变化"；
   换浏览器/换设备复现相同；版本水印（FIX 标记）不出现。

### 强制检查流程（每次修改正则脚本后必做）

```python
# 修改后同步双字段（或直接运行 scripts/sync_regex_fields.py（从工具箱根运行） <卡.json>）
for s in card["data"]["extensions"]["regex_scripts"]:
    if "replaceString" in s:
        s["replacement"] = s["replaceString"]   # 引擎优先读这个，必须同步
    elif "replacement" in s:
        s["replaceString"] = s["replacement"]   # 反向兜底
```

### 验收三查（导入前逐字节验证，不许抽查）

对 PNG 里嵌入的 chara JSON（不是源 JSON！）逐项确认：

1. 每个脚本 `replacement == replaceString`；
2. 本轮修改的指纹（如版本水印字符串、新字体栈、删除的注释）存在于 `replacement` 中；
3. 旧内容指纹（如 `<!-- Generated by Trae Work -->`、旧字体栈、`&#x` 实体）在 `replacement` 中为 0。

### 波及面与排查命令

```bash
# 快速扫一张卡是否有分裂
python3 -c "
import json
card = json.load(open('卡.json'))
for i, s in enumerate(card['data']['extensions']['regex_scripts']):
    if 'replaceString' in s and 'replacement' in s and s['replaceString'] != s['replacement']:
        print(f'[{i}] {s.get(\"scriptName\")} 分裂! rs={len(s[\"replaceString\"])} rp={len(s[\"replacement\"])}')"
```

实战案例：某双版卡 regex[11]（开场白）与 regex[12]（父主题加载器）分裂，
`replacement` 里是带 128 处 `&#x` 实体的最老版本 → 用户多轮报"乱码"，历轮修复全部落空。
伊瑟兰/崩坏铁道卡双字段并存但内容一致（该轮修改碰巧两字段都写了），故未暴露。

**通用工具**：`scripts/sync_regex_fields.py（从工具箱根运行）` — 用法 `python3 工具_正则双字段对齐.py 卡1.json 卡2.json ...`

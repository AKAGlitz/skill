# API 与生成流程

## 概述

RP-Hub 平台的 AI 生成流程：构建上下文 → 调用 OpenAI 兼容 API → 流式/非流式解析 → CoT 提取 → UI 模板更新。

## API 端点

```javascript
// app.js 行 4131-4133
const getApiEndpoint = (path) => settings.apiUrl.endsWith('/v1')
    ? `${settings.apiUrl}/${path}`
    : `${settings.apiUrl}/v1/${path}`;

// 默认: https://cdn.sta1n.cn/v1/chat/completions
// 其他提供商: deepseek / openrouter / siliconflow
```

### 请求格式

```javascript
// app.js 行 5836-5851
const response = await fetch(url, {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${settings.apiKey}`
    },
    body: JSON.stringify({
        model: requestModel,
        messages: apiMessages,
        temperature: settings.temperature,  // 强制 1.0
        stream: settings.stream,
        ...(settings.stream ? { stream_options: { include_usage: true } } : {})
    }),
    signal: abortController.signal
});
```

## generateResponse 主流程

```javascript
// app.js 行 4993-6195+
async function generateResponse(startTime) {
    // 1. abortController = new AbortController()

    // 2. 世界书触发扫描 (行 5036-5143)
    //    - evaluatedProbability Map（概率只掷一次）
    //    - passesWorldInfoProbability(entry)
    //    - worldInfoKeyMatchesText(entry)
    //    - constant=true 直接命中, score=Infinity
    //    - 排序: 先按 position 归 7 组, 组内 order 升序（order 大=落点靠后=更贴本轮）
    //      ⚠️ data-services.js:618 的 order 降序只服务上下文查看器 UI, 不影响真实注入

    // 3. 构建 systemPromptParts (行 5193-5256)
    //    顺序: 破限Preset → system_top WI → global_note WI
    //    → 其他Preset → [Style Priority] → user prompt
    //    → activeToolPrompt → uiTemplateContextPrompt

    // 4. 角色预备区 (行 5280-5290)
    //    before_char + [Character] + mes_example + after_char

    // 5. 开场白保险 (行 5295-5306)

    // 6. 拼接 chatHistory (行 5309-5410)
    //    - 向量记忆模式: 删除已覆盖轮次
    //    - 总结模式: 替换AI消息
    //    - 过滤 deleted/compacted

    // 7. processMessageInjections (行 5422-5569)
    //    - At Depth 注入
    //    - User Top 注入
    //    - Assistant Top 注入

    // 8. 对所有消息 postprocess + processRegex(isPrompt: true) (行 5582-5589)

    // 9. API 请求 (行 5836-5851)

    // 10. 流式/非流式解析
}
```

## 流式 SSE 解析

```javascript
// app.js 行 5878-5976
// Content-Type 含 'text/event-stream' 才走流式
// 按 \n 分割, 'data: ' 前缀解析
// [DONE] 结束
// delta = choice.delta || choice.message
// content = delta.content
// reasoning = extractNativeReasoning(delta) || extractNativeReasoning(choice)
// requestAnimationFrame 节流刷新 native reasoning
```

### 非流式降级

```javascript
// app.js 行 5977-6080+
// 先尝试 JSON.parse(rawText)
// 失败则降级为手动 SSE 解析
// 兼容 stream=false 但 API 强制返回 SSE 的情况
```

## CoT 解析

```javascript
// utils.js 行 9-54
const parseCot = (text) => {
    // 匹配 <think> 或 <cot> 标签
    // 支持未闭合、错误闭合 <cot>...<cot>
    const cotPattern = /<(think|cot)>([\s\S]*?)(?:<\/\s*\1\s*>|<\s*\1\s*>|$)/gi;

    // 转义 CoT 内容中的 < 为 &lt;
    // 保护代码块 ``` 和 ` 不被转义

    // 提取 \n\n[系统指令: ...] 为 sys

    // 返回 { cot, main, sys, isFinished }
    // 缓存 parseCotCache (Map)，上限 2000
};
```

## Native Reasoning 提取

```javascript
// card-utils.js 行 31-66
// 支持的 key:
// 直接: reasoning_content, reasoning, thinking, thinking_content,
//       thought, thoughts, reasoning_text
// 数组: reasoning_details
// content 数组中 type 含 reason|thinking|thought 的 part

// normalizeNativeReasoningPart 支持对象 key:
// text, content, summary, reasoning, reasoning_content,
// thinking, thought, value
```

## 世界书触发扫描

```javascript
// app.js 行 5036-5143
// 1. evaluatedProbability = new Map() — 概率只掷一次
// 2. passesWorldInfoProbability(entry):
//    useProbability !== false && probability < 100 → Math.random() * 100 < probability
// 3. worldInfoKeyMatchesText(entry):
//    useRegex=true → createWorldInfoRegex(rawKey)
//    useRegex=false → 大小写不敏感 includes
// 4. entry.constant === true → 直接命中, score = Infinity
// 5. 扫描深度: Math.min(rawScanDepth, maxScanDepth)
// 6. 排序: 先按 position 分组, 组内 order 升序（order 小在前=离本轮远；大在后=更贴本轮）
```

## 上下文构建详情

### systemPrompt 顺序

```
1. 破限 Preset（<roleplay_hub_default>）
2. WI: system_top
3. WI: global_note
4. 其他 Presets
5. [Style Priority] 注入
6. user prompt（用户描述）
7. activeToolPrompt
8. uiTemplateContextPrompt（<ui_template_state_context>）
```

### 消息序列

```
[system] systemPrompt + _worldInfoEntries=systemWorldInfo
[user] messagePresets (破限多轮 User 1 / AI 1 / User 2 / AI 2)
[user] characterPreludePrompt (before_char + [Character] + mes_example + after_char)
[assistant] 开场白（保险）
[user/assistant 交替] chatHistory
  ├─ at_depth WI 插入
  ├─ 向量记忆分片插入
  ├─ user_top WI 注入
  └─ assistant_top WI 注入
[user] 最新用户消息 + activeToolReminder
```

### safeTargetLimit 保护

```javascript
// 保护破限多轮预设不被 at_depth 插入破坏顺序
// at_depth 插入位置 < safeTargetLimit 时，夹紧到 safeTargetLimit
```

## 预设破限

### 默认破限预设

```javascript
// app.js 行 10010-10032
// <roleplay_hub_default> 包裹
// 强调"虚构文本续写任务"
```

### 破限多轮预设

```javascript
// app.js 行 10033+
// User 1 / AI 1 / User 2 / AI 2 多轮破限对话
// 作为 messagePresets 注入
```

## NAI 生图系统

```javascript
// BASE URL: https://nai.sta1n.cn (行 153)
// 配额查询: POST /api/api/getUser → data.data.value

// 自动生图 WI (行 9085-9133):
// 名: '自动生图'
// constant: true, enabled: false, scope: 'global'
// position: 'at_depth', depth: 4

// 生图标记格式 (行 9110):
// image###生成的提示词###

// 生图正则: 名为 'NAI画图正则'，永远最后执行
// 生图禁用时: stripDisabledImageGenContext (行 3681-3690)
// 移除 <image>...</image> 和 image###...###
```

### 图片风格预设

```javascript
// card-utils.js 行 5-23
// 6种风格: vertical/comicDoujin/r18/lolita25d/anime/galgame
// getImageStyleArtists(style, customArtists):
// 'default' → 'vertical', 'hentai' → 'r18', 'custom' → customArtists
```

## settings 对象

```javascript
// app.js 行 604-637
const settings = reactive({
    apiUrl, apiKey, apiProviderId,
    model,
    contextSize: 1000000,       // 上下文大小
    temperature: 1.0,           // 强制1.0（每次启动重置）
    stream: true,
    autoFetchModels: true,
    activeToolAggressiveness: 'adaptive',
    activeToolAggressivenessVersion: 2,
    uiTemplateEnabled: false,
    uiTemplateModel,
    uiTemplateAnalysisDepth: 4,  // 范围4-8
    uiTemplateInjectContext: false,
    uiTemplateMainModelAnalysis: true,
    fontFamily: 'modern',
    fontFamilyVersion: 4,
    fontSize,
    imageGenKey,
    imageStyle: 'vertical',
    customImageArtists,
    imageSize: '竖图',
    imageGenCount: 2,
    qualityModel, balancedModel, fastModel
});
```

## API 提供商选项

```javascript
// app.js 行 166-191
// sta1n (默认): https://cdn.sta1n.cn/v1
// deepseek
// openrouter
// siliconflow
```

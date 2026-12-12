# 平台渲染管线与正则引擎

## 渲染管线（1.9.x 现行，四阶段；2026-09-15 函数级复核）

```
AI 输出文本
    ↓
STEP 1: processRegex(text, {isDisplay, role, depth})
    遍历 enabled !== false 的正则脚本，按 placement 过滤
    受 Protection 机制影响（分片 vs 直接替换）
    ↓
STEP 2: 文风过滤 filterBlockedStyleText(text)
    门控：settings.styleFilterEnabled（默认 true，设置页可关）
    标点清洗：删行首逗号、合并连续逗号、逗号接句号等
    ⚠ isStandaloneRenderedContent(text) 为 true 时跳过（保真）
      — 1.9.x 判定 pattern 大扩：``` / <!doctype / <?xml / html/head/body/
        style/script/template/svg/canvas/iframe/div/section/article/aside/
        header/footer/main/nav/form/table/ul/ol/pre/p/img 开头（可带注释前缀）
    ⚠ 在 ui_template_updates 块处止步（updateBlock.index 前的区段才清洗）
    ⚠ 引号对话豁免：按 quotedDialoguePattern 切分后奇数段（引号内）不清洗
    ↓
STEP 3: renderMarkdown(text) — 三分支判定
    A. isStandaloneRenderedContent 且以 <!DOCTYPE html> / <html> 开头
       → 独立 iframe 沙箱渲染（srcdoc, sandbox="allow-scripts allow-same-origin"）
       — 完整 HTML/CSS/JS 保真，不经 DOMPurify
    B. startsWithBlockHtml: /^\s*<(div|table|section|article|aside|header|footer|style|script)/i
       → DOMPurify.sanitize → 注入主页面 DOM（HTML 标签保留，script 被 iframe 化）
    C. 未通过 → marked.parse() → DOMPurify（HTML 被 Markdown 破坏后重建）
    ↓
STEP 4: DOMPurify.sanitize(html, cleanConfig) → 注入 DOM
    复杂 HTML（含 script）→ 转为 iframe sandbox 渲染
    FORBID_ATTR 含 onload、onmouseover（禁止）；onclick 允许
```

**1.8.3 相对旧版的关键变化**：
- **新增 STEP 2 文风过滤**：`filterBlockedStyleText` 对非独立渲染内容做标点清洗。**大段内联 JS 里的 JSON 数据会被误删逗号导致语法错乱**——必须用 `isStandaloneRenderedContent` 保护。
- **`isStandaloneRenderedContent()` 判定**：以 `<!DOCTYPE`/`<html>`/`<div>` 等块级标签开头的文本被识别为独立渲染内容，跳过文风过滤保真。
- **`renderMarkdown` 三分支**：`<!DOCTYPE html>`/`<html>` 开头走独立 iframe 沙箱（不经 DOMPurify）；`<div>` 开头走主页面 DOMPurify；其余走 marked.parse→DOMPurify。
- **`startsWithBlockHtml` 已不再是唯一判定**：旧版只认 `<div>/<style>` 开头进 DOMPurify，1.8.3 中它仍存在但已被 `isStandaloneRenderedContent` + 独立 iframe 分支覆盖。
- **DOMPurify `FORBID_ATTR`**：`onload`、`onmouseover` 被禁用，`onclick` 允许。内联事件中依赖 `onload` 的代码会失效，须改用 `onclick` 或外部脚本。

**源码位置**：`app.js` processRegex、renderMarkdown、filterBlockedStyleText、isStandaloneRenderedContent

> ⚠ **铁则 1 已更新**：不能一刀切「正则后文本必须以 `<div>` 开头」。1.8.3 须区分模式 A（`<div>` → 主页面 DOMPurify）与模式 B（`<!DOCTYPE html>`/`<html>` → 独立 iframe 沙箱保真）。

## processRegex 正则处理主函数

```javascript
// app.js 行 3691-3771
const processRegex = (text, options = {}) => {
    const { isDisplay = false, isPrompt = false, role = null, depth = 0 } = options;
    if (role === 'system') return text;  // system 角色直接跳过

    // 排序：NAI画图正则永远排到最后
    const orderedScripts = [...regexScripts.value].sort((a, b) => {
        const aIsImageGen = (a.name || a.scriptName) === 'NAI画图正则';
        const bIsImageGen = (b.name || b.scriptName) === 'NAI画图正则';
        return aIsImageGen === bIsImageGen ? 0 : (aIsImageGen ? 1 : -1);
    });

    orderedScripts.forEach(script => {
        // 1) enabled === false 才跳过（仅显式 false，undefined 不跳过）
        if (script.enabled === false) return;

        // 2) Placement 过滤
        const placement = script.placement || [1, 2];
        if (role === 'user' && !placement.includes(1)) return;
        if (role === 'assistant' && !placement.includes(2)) return;

        // 3) Mode Check (markdownOnly / promptOnly)
        const userOnly = script.markdownOnly || (!script.markdownOnly && !script.promptOnly);
        if (isDisplay && script.promptOnly) return;   // 显示时跳过仅AI可见
        if (isPrompt && userOnly) return;              // 发送AI时跳过仅用户可见

        // 4) Depth Check
        if (script.minDepth != null && depth < script.minDepth) return;
        if (script.maxDepth != null && depth > script.maxDepth) return;

        // 5) 解析 /pattern/flags 格式
        // 6) normalizeRegexModifiers 处理 (?s)(?i)(?m)
        // 7) Protection 逻辑
    });
};
```

## Protection 分片机制

**触发条件**（`app.js` 行 3753）：
```javascript
if (!/[<>]/.test(regexPattern) && !regexPattern.includes('```')
    && script.name !== 'Auto Replace {{user}}') {
    // PROTECTION 模式：分片替换
    result = cardUtils.transformUnprotectedText(result, part => part.replace(re, replacement));
} else {
    // DIRECT 模式：直接全局替换
    result = result.replace(re, replacement);
}
```

**受保护内容**（`core-utils.js` 行 80）：
```javascript
const protectedContentPattern = /(
    <!DOCTYPE html>[\s\S]*?<\/html>      // 完整HTML文档
    |<html\b[^>]*>[\s\S]*?<\/html>       // html标签块
    |<script\b[^>]*>[\s\S]*?<\/script>   // script块
    |<style\b[^>]*>[\s\S]*?<\/style>     // style块
    |<(?:cot|think)>[\s\S]*?(?:<\/(?:cot|think)>|<(?:cot|think)>|$) // 思维链
    |```[\s\S]*?```                       // 代码块
    |`[^`]+`                              // 行内代码
    |<\/?[a-zA-Z][\w:-]*[^>]*>            // 任意HTML标签
)/gi;
```

**transformUnprotectedText**（`core-utils.js` 行 83-86）：
```javascript
const transformUnprotectedText = (text, transform) => String(text || '')
    .split(protectedContentPattern)
    .map(part => !part || exactProtectedContentPattern.test(part) ? part : transform(part))
    .join('');
```

### 绕过 Protection：`(?=>?)` 技巧

在正则末尾添加零宽度正向先行断言 `(?=>?)`，使正则"包含" `>` 字符：

```
有 Protection（分片）：^(?![\s\S]*?akaglitz)([\s\S]*)$
绕过 Protection（整段）：^(?![\s\S]*?akaglitz)([\s\S]*)$(?=>?)
```

**适用判断**：
- 需要 `(?=>?)`：容器包裹、FB注入、开场白替换等对整段文本操作的正则
- 不需要：对话上色、标签清理、换行处理等应在碎片上操作的正则
- 模式B不需要：单标记替换（如 `<<<Typhoon>>>`）本身含 `<>`

## HTML 渲染分支判定（1.9.x 现状）

> 1.9.x 函数级复核：旧 `startsWithBlockHtml` 常量已从源码删除，其判定逻辑内联进 `renderMarkdown`（runtime-services.js）。现行分支：
> 1. `/(<!doctype html>|<html\b[^>]*>)/i` 且**不含 ``` 代码围栏** → 截取 htmlContent 进独立 iframe 沙箱（前后残余文本仍走 sanitizeMarkdown）；
> 2. `/^\s*<(div|table|section|article|aside|header|footer|style|script)/i` 且**不含 ``` ** → `DOMPurify.sanitize(processed, cleanConfig)` 直渲染；
> 3. 含 ``` 的消息**两个分支都不走**（走 marked 常规流程）——代码围栏会阻止 HTML 消息进入沙箱，是模式 B 消息混入围栏时"HTML 变纯文本"的原因；
> 4. 其余 → marked.parse → DOMPurify（sanitizeMarkdown）。
> 另：消息渲染前先过 `applyDisplayRegex`（processRegex 的显示链入口，skipRegex 可跳过）；渲染结果有 cacheKey 缓存。


## DOMPurify 配置

```javascript
// app.js 行 3955-3960
const cleanConfig = {
    ADD_TAGS: ['details', 'summary', 'iframe', 'svg', 'path', 'g', 'circle', 'rect',
               'defs', 'linearGradient', 'stop', 'style', 'div', 'span', 'script',
               'button', 'input'],
    ADD_ATTR: ['style', 'open', 'srcdoc', 'sandbox', 'frameborder', 'allow', 'allowfullscreen',
               'class', 'id', 'viewBox', 'fill', 'stroke', 'stroke-width', 'd',
               'stroke-linecap', 'stroke-linejoin', 'x1', 'y1', 'x2', 'y2', 'offset',
               'stop-color', 'stop-opacity', 'width', 'height', 'onclick', 'type',
               'value', 'checked', 'data-slash'],
    FORBID_ATTR: ['onmouseover', 'onload'],  // 禁止onmouseover和onload
    FORCE_BODY: true
};
```

| 能力 | 支持 |
|---|---|
| `<script>` 标签 | 允许（通过 iframe sandbox 隔离） |
| `<style>` 标签 | 允许 |
| `onclick` 属性 | 允许 |
| `onmouseover`/`onload` | **禁止** |
| `class`/`id` | 允许 |
| `data-*` 属性 | 允许 |
| 内联 SVG | 允许 |
| `<iframe srcdoc>` | 允许（sandbox隔离） |

## iframe sandbox 沙箱

```javascript
// app.js 行 2843
const htmlIframeSandbox = 'allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox '
    + 'allow-modals allow-same-origin allow-downloads allow-pointer-lock '
    + 'allow-presentation allow-top-navigation-by-user-activation';
```

### buildExecutableHtmlDocument

```javascript
// app.js 行 2845-2954
// 自动注入:
// - meta viewport
// - resetStyle（含 .sinan-hud 等 HUD CSS）
// - jQuery 3.7.1 CDN
// - scriptShim（注入 window.triggerSlash 代理 + 自动高度更新）
```

### triggerSlash 代理链

```
iframe 内 window.triggerSlash(text)
  → window.parent.triggerSlash(text)
  → 顶层 window.triggerSlash (app.js 行 9933)
  → 推入 chatHistory + generateResponse
```

### createExecutableHtmlIframe

```javascript
// app.js 行 2956-2981
// 创建 iframe，srcdoc = buildExecutableHtmlDocument(rawHtml)
// sandbox = htmlIframeSandbox
// 自动高度: onload 后 100ms 测量 body.scrollHeight
```

## 正则脚本规范化

```javascript
// app.js 行 2541-2565
const normalizeRegexScript = (script = {}, fallbackScope = 'character') => {
    // 1) disabled → enabled 反转: enabled = !disabled
    // 2) 字段别名: scriptName→name, findRegex→regex, replaceString→replacement
    // 3) flags 默认 'g'
    // 4) placement 默认 [1,2]
    // 5) markdownOnly/promptOnly 默认 false；两者皆true→强制promptOnly=false
    // 6) runOnEdit/minDepth/maxDepth 默认 false/null/null
    // 7) scope 判定: systemRegexNames命中→强制'global'
    // 8) delete normalized.disabled
};
```

### systemRegexNames

```javascript
// app.js 行 150
const systemRegexNames = ['Auto Replace {{user}}', 'NAI画图正则'];
// 这些脚本强制 scope='global'，无视用户设置
```

## 正则修饰符归一化

```javascript
// core-utils.js 行 68-78
const normalizeRegexModifiers = (pattern, flags) => {
    // 处理 (?s)(?i)(?m) 内联标记 → 提取到 flags
    for (const modifier of ['s', 'i', 'm']) {
        const marker = `(?${modifier})`;
        if (!normalizedPattern.includes(marker)) continue;
        normalizedPattern = normalizedPattern.split(marker).join('');
        if (!normalizedFlags.includes(modifier)) normalizedFlags += modifier;
    }
};
```

## markdownOnly / promptOnly 互斥逻辑

```
两者都未勾 → userOnly = true（仅用户可见，不发送给AI）
仅 markdownOnly → userOnly = true（仅用户可见）
仅 promptOnly → userOnly = false（仅AI可见，不显示）
两者都勾 → 强制 promptOnly = false → 等效于仅 markdownOnly

显示模式(isDisplay): 跳过 promptOnly 脚本
发送模式(isPrompt): 跳过 userOnly 脚本
```

## 导出格式转换

```javascript
// core-utils.js 行 284-307
const toRegexExportEntry = (script) => {
    return {
        name: script.name,
        regex: script.regex,          // /pattern/flags 格式
        replacement: script.replacement,
        placement: script.placement.filter(p => p === 1 || p === 2),  // 过滤非1/2
        markdownOnly: script.markdownOnly,
        promptOnly: script.markdownOnly ? false : script.promptOnly,  // 互斥
        minDepth: script.minDepth,
        maxDepth: script.maxDepth,
        disabled: script.enabled === false  // 反转回 disabled
    };
};
```

## renderMarkdown 后处理

```javascript
// app.js 行 3943-4128
// 1) 先 processRegex (isDisplay: true)
// 2) DOMPurify cleanConfig
// 3) HTML 文档检测: htmlDocPattern = /(<!doctype html>|<html\b[^>]*>)/i
//    若命中且不含 ```:
//      - 提取 preText / htmlContent / postText
//      - pre/post 用 marked.parse + DOMPurify
//      - htmlContent 用 createExecutableHtmlIframe 包装
// 4) HTML 分支检测（旧 startsWithBlockHtml 已内联）
// 5) 否则: marked.parse + DOMPurify
//    后处理: DOMParser 将含 script 的复杂 div 转为 iframe
```

### contentUsesHtmlFrame

```javascript
// app.js 行 3789-3817
// 检测内容是否需 iframe 渲染:
// - 代码块语言含 html/xml
// - 内容含 <!doctype html> 或 <html>
// 带缓存
```

## renderMarkdown 缓存

```javascript
// app.js 行 3778
// 缓存键: `${role}_${skipRegex}_${text}`
// 缓存大小限制: 2000 条
```

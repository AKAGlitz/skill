# RP-Hub 术语与正则匹配规范

本文件用于消除以下术语歧义：世界书正则匹配式、UI 的三种含义（变量 UI / 正则 UI / 世界书 UI）、正则、开场白、正则替换开场白。

## 0. "UI" 术语总澄清（最高优先级）

在日常交流中，"UI"是最容易引起歧义的词。在 RP-Hub 语境下，"UI"可能指：

| 说法 | 广义含义 | 狭义含义 |
|------|---------|---------|
| UI（广义） | 用户能看到的一切界面元素：状态栏、对话框、按钮、面板、主题皮肤等 | — |
| UI（狭义，最常用） | **状态栏/信息面板**：显示角色状态、好感度、物品、剧情进度等的可视化数据面板 | 下文三种实现方式之一 |

**当用户说"做个UI""UI坏了""UI不更新"时，必须先确认是三种实现方式中的哪一种**，因为它们的故障原因、排查路径和修复方法完全不同。

### 三种状态栏 UI 实现方式

RP-Hub 中实现状态栏/信息面板有且仅有三条技术路径，各有根本性差异：

#### 方式一：变量 UI（htmlTemplate / 平台原生 UI）

**数据流**：
```
variableSchema(变量定义) + variableState(当前值)
    ↓
htmlTemplate 中的 {{变量名}} 插值
    ↓
renderUiTemplateString → renderExecutableHtmlFrame → iframe sandbox 渲染
    ↓
AI 输出 <ui_template_updates> 块 → parseUiTemplateUpdateJson → applyUiTemplateUpdateListToTemplate 更新变量
```

**源码路径**：`data-services.js` → `renderUiTemplateHtml` → `renderExecutableHtmlFrame` → `createExecutableHtmlIframe`（独立 iframe，**不经 processRegex**）

**特点**：
- ✅ **最稳定**：htmlTemplate 是平台原生渲染，iframe 沙箱保证 HTML/CSS/JS 完整执行，不受文风过滤和 Protection 影响
- ✅ 模板一次定义、持续渲染，AI 只需输出变量更新块
- ✅ 支持数组循环（`{{#each}}`）、路径访问（`items.0.name`）
- ⚠️ AI 可能不更新变量、丢变量（长对话后 changeLog 截断、格式不规范导致解析失败）
- ⚠️ 可能需要配置 `uiTemplateMainModelAnalysis`（主模型分析）或独立 `uiTemplateModel` 才更稳定
- ⚠️ 变量丢失风险：IndexedDB 异步写入未完成时刷新页面，variableState 回退到 initialVariableState

**适用场景**：需要稳定显示状态面板的所有角色卡（首选方案）

#### 方式二：正则 UI（正则脚本生成 HTML）

**数据流**：
```
AI 按世界书约定的格式输出变量（如 【状态】HP:80/100）
    ↓
regex_scripts 正则匹配格式标记 → 替换为带样式的 HTML
    ↓
processRegex → filterBlockedStyleText → renderMarkdown → DOMPurify → 注入 DOM
```

**源码路径**：`app.js` → `processRegex` → `filterBlockedStyleText` → `renderMarkdown` → DOMPurify

**特点**：
- ✅ **操作上限高**：可以直接在正则替换中写 JS 逻辑读取/修改数据，灵活度最高
- ✅ 不依赖 uiTemplates 系统，纯正则实现
- ⚠️ **不稳定**：AI 输出格式可能不对（多了空格、换了标点、漏了字段），导致正则匹配失败 → UI 出不来或残缺
- ⚠️ AI 提前截断（流式输出中断、token 超限）导致变量块不完整 → 正则无法匹配
- ⚠️ 文风过滤（filterBlockedStyleText）可能误删正则生成的内联 JS 中的逗号，导致脚本语法错误
- ⚠️ Protection 分片可能导致大段 HTML 替换失败（需 `(?=>?)` 绕过）

**适用场景**：需要高度自定义渲染效果（对话气泡、角色名高亮、叙事标记样式），且能接受偶尔渲染失败的风险

#### 方式三：世界书 UI（世界书条目直接要求 AI 输出 HTML 状态栏）

**数据流**：
```
世界书常驻条目（constant, position=after_char）内容中写：
"请在每轮回复末尾输出以下格式的状态栏 HTML：
<div class="status-bar">HP: {{hp}} | 位置: {{location}}</div>"
    ↓
世界书条目注入为 system prompt（content: "[Entry]\n${entry.content}"）
    ↓
AI 按指示在正文末尾直接输出 HTML
    ↓
processRegex → filterBlockedStyleText → renderMarkdown → DOMPurify → 注入 DOM
```

**源码路径**：世界书条目 → `buildWorldInfoGroups` → 注入为 system/after_char 消息 → AI 生成 → `processRegex` → `renderMarkdown`

**特点**：
- ⚠️ **极不稳定，强烈不推荐**：AI 注意力被状态栏 HTML 格式严重分散，叙事质量下降
- ⚠️ AI 可能忘记输出、输出格式不对、输出不完整的 HTML
- ⚠️ AI 可能将 HTML 格式与叙事内容混写，导致渲染混乱
- ⚠️ 消耗大量 token 在 HTML 格式上，挤压叙事空间
- ⚠️ 文风过滤可能破坏 AI 输出的 HTML 中的标点
- ✅ 唯一优点：不需要配置 uiTemplates 或 regex_scripts，实现最"简单"

**适用场景**：不推荐使用。如需状态栏请用变量 UI（方式一）；如需正文内样式请用正则 UI（方式二）

### 三种方式对比总表

| 维度 | 变量 UI（htmlTemplate） | 正则 UI（regex_scripts） | 世界书 UI（世界书条目指示） |
|------|------------------------|-------------------------|--------------------------|
| 渲染路径 | renderUiTemplateHtml → iframe sandbox | processRegex → DOMPurify → DOM | AI 输出 → processRegex → DOMPurify → DOM |
| 走 processRegex | ❌ 不走 | ✅ 走 | ✅ 走 |
| 稳定性 | ★★★★★ 最高 | ★★★☆☆ 中等 | ★☆☆☆☆ 最低 |
| 灵活度 | ★★★☆☆ 受模板限制 | ★★★★★ 最高 | ★★☆☆☆ 低 |
| AI 注意力影响 | 低（只输出变量更新块） | 中（需按格式输出变量） | 高（需输出完整 HTML） |
| 丢数据风险 | 中（changeLog 截断/格式错误） | 高（格式不对/截断→全丢） | 高（AI 可能忘记输出） |
| 实现复杂度 | 中（需配 schema/state/template） | 中（需写正则+格式约定） | 低（只写世界书条目） |
| 推荐度 | ✅ 首选 | ⚠️ 用于正文渲染效果 | ❌ 不推荐 |

### 常见混淆场景与排查

| 用户说法 | 实际可能指 | 排查方向 |
|---------|-----------|---------|
| "UI不更新" | 变量 UI：AI 没输出 `<ui_template_updates>` 或格式错误 | 检查 AI 输出末尾是否有更新块、JSON 是否合法 |
| "UI不更新" | 正则 UI：AI 输出格式变了导致正则匹配失败 | 检查 AI 实际输出格式 vs 正则 findRegex |
| "UI不更新" | 世界书 UI：AI 忘记输出状态栏 HTML | 检查世界书条目是否注入、AI 是否遵守指示 |
| "UI出不来" | 变量 UI：htmlTemplate 渲染失败 | 检查 iframe 是否创建、模板是否有语法错误 |
| "UI出不来" | 正则 UI：Protection 分片或文风过滤破坏 HTML | 检查正则是否加 `(?=>?)`、是否被文风过滤误删 |
| "UI丢了" | 变量 UI：variableState 回退到初始值 | 检查 IndexedDB 写入、changeLog 截断 |
| "变量没了" | 变量 UI：同上 | 同上 |
| "状态栏乱码" | 世界书 UI 或正则 UI：文风过滤破坏标点 | 检查 filterBlockedStyleText 影响，改用变量 UI |

## 1. 术语定义

### 1.1 世界书正则匹配式

“世界书正则匹配式”专指 `character_book.entries[*].keys`/`key` 数组中的关键词匹配元素，不是 `extensions.regex_scripts` 中的正则脚本。

典型结构：

```json
{
  "keys": [
    "F04",
    "(?=[\\s\\S]*(?:诺亚|城崎诺亚))(?:(?=[\\s\\S]*(?:蕾雅|莲见蕾雅))(?=[\\s\\S]*(?:颜料|发带|苹果|简易长矛|视线诱导|视线引导))|(?=[\\s\\S]*(?:发带|简易长矛))(?=[\\s\\S]*(?:颜料|苹果)))"
  ],
  "useRegex": true
}
```

导出时 `key` 与 `keys` 必须同源、同内容；兼容字段可能同时存在 camelCase 与 snake_case。

### 1.2 正则字段与兼容别名

RP-Hub 内部规范字段是 `regex` 与 `replacement`。部分导入器或 SillyTavern 兼容数据使用 `findRegex` 与 `replaceString`，它们只能作为导入别名，不能在同一条脚本中写入互相冲突的两套值。

```json
{
  "name": "正文容器",
  "regex": "^(?![\\s\\S]*marker)([\\s\\S]*)$(?=>?)",
  "flags": "g",
  "replacement": "<div>$1</div>",
  "placement": [2],
  "enabled": true,
  "markdownOnly": true,
  "promptOnly": false
}
```

校验规则：

- `regex` 必须能按 `flags` 编译；空 flags 默认 `g`。
- `replacement` 中的 `$1`、`$2` 必须有对应捕获组；使用 `(?:...)` 的非捕获组不计数。
- `placement` 只允许 `[1]`、`[2]` 或 `[1,2]`；本平台约定 `1=User`、`2=AI`。
- `markdownOnly` 与 `promptOnly` 互斥；两者同时为 true 时规范化为仅 markdown。
- 禁用脚本写 `enabled:false`；不要只写 `disabled:true` 期待运行时保留禁用状态。
- 完整 HTML 替换必须确认 Protection 行为和 `startsWithBlockHtml` 要求，不能只凭正则能编译就判定正确。

### 1.3 UI HTML 面板（变量 UI）

“UI HTML 面板”或“变量 UI”专指 `data.uiTemplates[*].htmlTemplate` 中的 HTML/CSS/JavaScript 面板，负责把变量渲染成角色卡界面，例如状态栏、当前所在位置、压力值、好感度和剧情状态。


> **三种状态栏 UI 实现方式的完整对比见上文 §0 节**。变量 UI 是三种方式中最稳定的一种。
常见数据来源：

- `initialVariableState`：初始变量值
- `variableSchema`：变量说明、类型和用途
- AI 输出的 `<ui_template_updates>...</ui_template_updates>` 更新块
- 模板中的 `{{variable_name}}` 插值

变量 UI 的 `htmlTemplate` 不经过 `processRegex()`。不能把变量 UI 模板 HTML 写入正则替换脚本，也不能用世界书关键词修改变量 UI。

### 1.4 正则

“正则”必须按上下文明确指代：

- “世界书正则” = `character_book.entries[*].keys`/`key` 中的匹配式，通常配合 `useRegex=true`。
- “消息正则”或“正则脚本” = `data.extensions.regex_scripts[*]`，处理用户消息、AI 消息或开场白文本。
- “开场白正则” = 正则脚本中专门匹配 `first_mes` 的脚本。

不允许只说“把正则改一下”而不说明是世界书 `keys` 还是 `regex_scripts`。

### 1.4 开场白

“开场白”专指 `data.first_mes` 字段，即首次创建聊天时发送的原始开场消息。它可以是普通文本，也可以包含 HTML/隐藏阶段标记，但它本身不是 `regex_scripts`。

### 1.5 正则替换开场白

“正则替换开场白”专指 `data.extensions.regex_scripts[*]` 中，用正则匹配 `first_mes` 原始内容并替换为完整 HTML/JavaScript 应用的脚本。

```json
{
  "name": "示例卡·开场白",
  "regex": "akaglitz(?=>?)",
  "placement": [1, 2],
  "replacement": "<!DOCTYPE html>...完整开场白应用...</script>"
}
```

`first_mes` 可能只是短哨兵字符串；完整开场白界面实际来自该脚本的 `replacement`，不是 `uiTemplates[*].htmlTemplate`。

## 2. 世界书正则的正确写法

### 2.1 显式跨行匹配

本项目的世界书匹配式优先使用：

```regex
(?=[\s\S]*关键词)
```

在 JSON 字符串中写成：

```json
"(?=[\\s\\S]*关键词)"
```

`[\s\S]` 表示空白字符或非空白字符的并集，因此可以匹配任意字符，包括换行。不要写入实际控制字符，也不要依赖不可见字符。

不要依赖：

```regex
(?s)(?=.*关键词)
```

原因：`(?s)` 依赖 dotall 模式是否被平台保留；而正文通常包含换行。显式 `(?=[\s\S]*...)` 不依赖 dotall 旗标，跨行行为更明确。附件 AI 修复版已验证：将重大事件世界书正则从 `(?s)(?=.*...)` 改为 `(?=[\s\S]*(...))` 后，更符合 RP-Hub 的实际执行环境。

标准模板：

```regex
(?=[\s\S]*(?:A|B))(?=[\s\S]*(?:C|D))
```

含义：同一段扫描文本中必须同时出现 `A/B` 之一和 `C/D` 之一，顺序不限，允许跨行。

### 2.2 AND、OR 和分组

AND：连续多个正向先行断言：

```regex
(?=[\s\S]*(?:角色A|角色A全名))(?=[\s\S]*(?:事件词1|事件词2))
```

OR：使用非捕获组：

```regex
(?:(?=[\s\S]*条件组1)(?=[\s\S]*条件组2)|(?=[\s\S]*条件组3))
```

复杂条件必须加 `(?:...)`，避免 `|` 的作用域只覆盖半条表达式。

### 2.3 关键词设计

- 角色优先同时写简称和全名：`(?:诺亚|城崎诺亚)`。
- 同义动作、道具和剧情描述放入同一分组：`(?:尸体|死亡|死了)`。
- 不要把过于常见的单字作为独立条件，例如只用“雪”“画”“死”。
- **长度铁律（铁则 90）：非专有名词一律 ≤2 字。** 键匹配是字面子串，长键越长、字面撞上的概率越低——`请仙典仪`（4 字）在玩家写"请仙仪式/那场仪式"时零命中，拆成 `请仙`+`典仪` 两键（keys 数组本身即 OR）任一出现即召回。**普通名词/动作/状态/场景词不得 ≥3 字**（`侍奉进行时`→`侍奉`、`渡海的古老仪式规程`→`渡海`）。
- **正则关键词的意义之一就是把长词拆成短词提高匹配概率**：`useRegex` 时正确的弹性来自**分支粒度**——短枝多选 + 跨词距通配 `(?:请仙|典仪).{0,8}(?:遇刺|陨落|坠落)`；**严禁**把长短语原样包进括号当键（`(?:请仙典仪帝君遇刺)` 与字面长键同样脆弱）。
- **唯一豁免：专有名词**——人名/地名/势力名/组织名/作品名/功法名/编号令牌（`⟦Y1M4⟧`）整体保留，拆开反而误触发（`希`/`尔` 会命中一切）；专名 >2 字不算违规，但应另补 1 个短行为键兜底。**契约槽位值键同样豁免**：UI 变量枚举/状态栏槽位值必须逐字等于枚举（`序章`/`博弈交锋`），不可为凑短而改写（改写即契约-键名不对齐）。
- 严格区分剧情节点时，应加入角色、地点、事件三类条件，而不是只放节点编号。
- 关键词只负责召回世界书条目，不负责推进阶段；阶段推进由隐藏阶段码和时序规则负责。

### 2.4 世界书键字段

修改或导出时必须同步检查：

```text
keys 与 key
useRegex 与 use_regex
scanDepth 与 scan_depth
```

不能只修改 `keys` 而遗漏 `key`，也不能只修改 camelCase 字段而让 snake_case 保留旧正则。

### 2.5 世界书正则写法与误触发防护

- `keys` 数组本身已经是 OR；固定词不要改写成一个大正则。
- 禁止把完整表达式包在外层方括号中：`[(角色|事件)]` 是字符类，不是分组。
- 需要分组使用 `(...)` 或 `(?:...)`；需要 AND 关系时使用多个前瞻：`(?=[\\s\\S]*角色)(?=[\\s\\S]*事件词)`。
- 剧情推进 key 只保留阶段编号和自然语言阶段指令，例如 `S08`、`纳塔篇方向`；不要把 `<span style="display:none">...</span>` HTML 放进 key。
- 角色事件必须同时要求角色名和事件关键词，不能只使用单独角色名、地点名或单字词。
- 同一角色的不同事件不得复用完全相同的 key；事件关键词必须能区分事件语义。
- 所有 `useRegex:true` 的 key 必须逐条编译，并用至少一个正例和一个相邻事件负例测试。

### 2.6 旗标

RP-Hub 会规范化正则旗标。世界书匹配式不要依赖 `g` 或 `i` 的隐式行为：

- 不要用 `g` 保存跨轮状态。
- 需要大小写兼容时显式列出变体，或确认平台 `i` 的处理。
- 不要用 `(?s)` 代替显式 `(?=[\s\S]*...)` 跨行写法。

## 3. 机制边界

| 用户说法 | 实际字段 | 作用 | 是否处理正文 | 是否负责 UI |
|---|---|---|---|---|
| 世界书正则匹配式 | `character_book.entries[*].keys/key` + `useRegex` | 召回世界书条目 | 读取上下文并判断命中 | 否 |
| UI HTML 面板/变量 UI | `data.uiTemplates[*].htmlTemplate` | 渲染变量面板 | 不走 `processRegex()` | 是 |
| 正则脚本 | `data.extensions.regex_scripts[*]` | 替换或清理用户/AI消息 | 是 | 可生成消息内 HTML，但不是变量 UI |
| 开场白 | `data.first_mes` | 首次聊天原始消息 | 是原始输入 | 不一定 |
| 正则替换开场白 | `regex_scripts[*]` 中匹配开场白的脚本 | 把开场白哨兵替换为完整应用 | 是 | 可生成独立开场白界面 |

## 4. 开场白脚本规范

### 4.1 与变量 UI 的区别

开场白脚本通常使用稳定哨兵：

```regex
akaglitz(?=>?)
```

`(?=>?)` 是 RP-Hub 的 DIRECT 模式触发约定，用于避免 Protection 分片导致完整 HTML 替换失败。

`replacement` 应是完整、自包含的 HTML/JavaScript 片段，包括哑元素、容器、场景结构、CSS、JavaScript、事件绑定、高度同步和音频初始化。

### 4.2 事件初始化

开场白可能在 DOMContentLoaded 之后才被 RP-Hub 注入，因此必须兼容两种状态：

```js
function boot() {
  if (window.__booted) return;
  // 初始化 DOM、绑定事件
  window.__booted = true;
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot, { once: true });
} else {
  boot();
}
```

场景切换必须统一处理，隐藏场景不能继续占据文档流：

```js
function showScene(id) {
  document.querySelectorAll('.scene').forEach(function (scene) {
    scene.classList.remove('active');
    scene.style.removeProperty('position');
    scene.style.removeProperty('top');
    scene.style.removeProperty('left');
    scene.style.removeProperty('right');
    scene.style.removeProperty('opacity');
    scene.style.removeProperty('pointer-events');
  });
  var target = document.getElementById(id);
  if (target) target.classList.add('active');
}
```

不要为了让按钮可点击给整个场景写 `position: relative`，否则会覆盖隐藏场景的绝对定位并造成界面堆叠到正下方。

### 4.3 音频

初始化音频资源不等于自动播放。启动时应保持暂停，音乐只能由明确的用户点击触发：

```js
AudioManager.initBgm(true); // 仅静音初始化，具体参数以项目 AudioManager 实现为准
```

不要在启动函数中直接调用会播放音频的 `ensureBgm()`、`play()` 或无参数自动播放初始化。

## 5. 修改前后检查

修改世界书正则：

- 确认目标是 `character_book.entries[*].keys/key`，不是 `regex_scripts`。
- 检查 `useRegex/use_regex` 和 `key/keys` 双字段。
- 使用显式 `(?=[\s\S]*...)` 跨行写法。
- 用样本文本执行 JavaScript `RegExp.test()` 验证 AND/OR 条件。
- 保留节点编号、时序门和条目顺序。

修改变量 UI：

- 同步 `htmlTemplate`、`initialVariableState`、`variableSchema` 和更新块变量名。
- 确认 UI 模板不依赖正则脚本处理。
- 检查变量语义是否与 `loc` 等系统变量一致。

修改开场白正则：

- 只改匹配开场白的 `regex_scripts` 条目。
- 检查哨兵 regex、placement、replacement 承载字段。
- 验证 DOMContentLoaded 已触发和未触发两种初始化路径。
- 验证标题、按钮、场景切换和音频默认状态。
- 结构化解析 JSON，并复核世界书条目与其他正则未被改动。
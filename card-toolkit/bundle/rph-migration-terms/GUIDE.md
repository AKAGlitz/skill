---
name: rph-migration-terms
description: 管 RP-Hub 中变量UI与正则UI的实现方式切换、迁移联动、Protection 分片影响、术语消歧、音频互斥、UI 常驻决策与宿主对接；当用户说“变量UI／正则UI／换实现方式／迁移／迁移后坏了／术语／什么叫XX／歧义／音乐打架／两个音乐同时响／常驻”时使用。⚠️ 什么归别人：正则语法本身归 rp-regex，UI 做法归 rp-ui，版本契约归 rph-version-contract；本 skill 只负责切换实现方式、说清术语与跨层联动。
---

# RP-Hub 实现方式迁移与术语规范

## 使用边界

本 skill 处理两类问题：**切换实现方式**，以及**把同一个概念说清楚**。它不替代正则语法、UI 视觉/模板做法、版本契约或机制生效审查：正则脚本本身归 `rp-regex`，UI 模板/父主题/高度/字体归 `rp-ui`，版本边界与宿主契约归 `rph-version-contract`，时序与生效判据归 `rp-card-mechanics`。

**绝对不预设 UI 样式。** 不固定颜色、色值、色板、字体、圆角、阴影或审美布局；示例中的视觉值只能写 CSS 变量占位，并注明：**色值从本卡自己的视觉基调取**。

## 一、变量UI ⇄ 正则UI 迁移规范

### 1. 先判定实现方式

**变量UI**：`uiTemplates` + `variableSchema` + `variableState`，AI 输出 `<ui_template_updates>`，平台解析变量并通过 `renderUiTemplateHtml` / `renderExecutableHtmlFrame` 渲染 iframe。适合稳定状态面板、数组循环、复杂本地交互和需要跨轮保存的状态。

**正则UI**：AI 输出固定格式的状态文本，`data.extensions.regex_scripts[*]` 经 `processRegex` 替换成 HTML。适合正文状态栏、对话气泡、角色名高亮、叙事标记和不想继续依赖模板运行时的卡；代价是格式漂移、流式未闭合、Protection 分片和显示层/提示词层边界都要自行管。

**世界书UI**：世界书条目直接要求 AI 输出 HTML。它不是变量UI，也不是正则脚本；通常不推荐，因为 HTML 格式会分散模型注意力、消耗上下文，并把叙事与显示协议绑在一起。

迁移前先问：
- 需要跨轮保留、由平台变量读取/更新、或必须有本地交互？优先保留变量UI；
- 只需要每轮从文本重画、希望状态原文留在上下文、或要脱离模板系统？可迁移到正则UI；
- 只是想换配色、字体、按钮或面板布局？这是 UI 做法，不是实现方式迁移，转 `rp-ui`。

### 2. 迁移的三处联动

迁移不是“加一条正则”或“删一个模板”，而是**数据契约、AI 输出协议、显示替换层**一起切换。

1. **数据与模板层**
   - 变量UI → 正则UI：删除 `data.uiTemplates`，并清理 `data.extensions.uiTemplates`、`data.extensions.rp_hub_ui_templates` 的空壳；空壳可能继续遮蔽真模板。
   - 若保留变量UI：同步 `initialVariableState`、`variableSchema`、模板显示位、隐藏快照区 `<i data-k>` 和更新块变量名；数组变量不能只改面板显示位。
   - 同系列卡若继续保留变量模板，检查 `uiTemplates[*].id` 是否逐卡唯一；派生卡复制同一 id 会共享运行时状态，切卡后串主题、串变量。

2. **AI 输出协议层**
   - 世界书常驻协议、`personality`、开场白指令、行动格式和各阶段条目中，凡是要求 `<ui_template_updates>`、旧 JSON 更新块或“写入某变量”的句子，都改成新的状态文本协议。
   - 正则UI 推荐固定字段顺序、固定分隔符、固定字段名；字段值不得再次使用分隔符。应明确首轮生成、未变化逐字沿用、禁止清空/归零/编造、不得输出两组状态栏。
   - 迁移后全卡检索 `ui_template_updates`、`<state>`、`<actions>`、旧变量名和“点此更新变量”等旧文案；只允许它们出现在禁止输出清单或兼容旧消息的隐藏清理脚本中。

3. **显示替换层**
   - 新增严格匹配脚本与流式兜底脚本；确认 `placement`、`markdownOnly`、捕获组数量、HTML 入口和重复渲染幂等性。
   - `regex` / `findRegex` 与 `replacement` / `replaceString` 必须同源；RP-Hub 运行时优先规范字段 `replacement`，只改兼容字段会导致设备上毫无变化。
   - 若开场白依靠父页面直接写 `variableState`，需改为发送消息或填入输入框；若只是 `triggerSlash` 发送选择结果，通常无需依赖变量UI。

### 3. 正则UI状态块契约

建议将状态块设计成单行、固定顺序、固定字段边界的纯文本：

```text
<状态栏>时间:第N天 周X HH:MM｜节点:…｜地点:…｜体力:80｜结局:…</状态栏>
```

- 时间放首位，使用 24 小时制、两位分钟、单调向前；不要写“稍后”“傍晚”等不可排序的模糊时间。
- 数值字段用纯数字并约束范围；多角色字段用稳定的名字+数值格式，不要临时变更分隔方式。
- 非核心字段使用可选组，缺一个字段不应让整块完全失配。
- 严格版负责完整状态；兜底版负责开标签已出现但闭合标签尚未到的流式中间帧。
- 状态原文保留在提示词层、显示层再替换，才能让下一轮看到时间和状态延续；因此正则UI通常应使用 `markdownOnly: true`，具体旗标仍按目标版本核对。

### 4. Protection 分片影响

RP-Hub 1.9.x 的 `processRegex`（源码文件/行号随版本漂移；以该版本 `processRegex` 函数为准）会根据正则源是否包含 `<`、`>` 或代码围栏决定处理方式：

- **DIRECT 整体替换**：正则源包含 `<` 或 `>`（常见做法是尾部加入 `(?=>?)`），整段文本一次替换；
- **PROTECTION 分片**：正则源不含这些标记时，先把 HTML、`script`、`style`、CoT、代码块和行内代码等切成保护片段，再只对未保护片段逐片执行。

变量UI模板 HTML 不走 `processRegex`；一旦迁移到正则UI，就必须面对这个门槛。包裹型 `^([\s\S]+)$` 在分片模式下会把每个未保护片段、甚至纯换行分别包进容器，症状是多个空白容器；二次渲染还会形成嵌套。

整段包裹型脚本采用三件套：

```regex
^(?![\s\S]*?rph-body-wrap)([\s\S]+)$(?=>?)
```

```html
<div class="rph-body-wrap" style="box-sizing:border-box;max-width:100%;color:var(--rph-text);background:var(--rph-surface);">$1</div>
```

`--rph-text`、`--rph-surface` 只是 CSS 变量占位；**色值从本卡自己的视觉基调取**。唯一 marker class 用于负向先行，防止二次通过继续包裹。验收需覆盖：纯文本、含 HTML/CoT、对已渲染结果再跑一遍；三种情形容器数都应为 1。

### 5. 流式验收

自定义标签要容忍未闭合，不能只写完整闭合块：

```regex
兜底：<状态栏>([\s\S]*?)(?:</状态栏>|\s*$)
严格：<状态栏>时间[:：]([^｜|]*)｜……(?:</状态栏>|$)
```

平台函数 `parseCot`（RP-Hub 1.9.x，`core-utils.js`，行号仅作版本注脚）和 `findUiTemplateUpdateBlock`（RP-Hub 1.9.x，`data-services.js`，行号仅作版本注脚）都对未闭合尾部做容忍；自定义状态标签也应采用同类策略。逐字符前缀验收：裸开标签不得残留、每个前缀至少有严格或兜底面板、完整消息落到严格面板。

### 6. 切卡串主题的迁移根因

平台全局 UI 运行时按模板 `id` 持久化。派生卡复制模板后若共用 id，切卡会命中同一运行时钥匙，导致另一张卡的主题、变量值或字段残留。改成正则UI时优先删除模板与两层 extensions 空壳；必须保留变量UI时，为每张卡生成独立 UUID。不要靠跨卡迁移变量修复共享状态，先隔离 id。

## 二、术语澄清表

| 说法 | 可能含义 | 推荐说法 |
|---|---|---|
| UI | 广义：所有界面；狭义：状态栏/信息面板；也可能指父主题 | “消息内正则UI”“平台变量UI”“父主题宿主注入” |
| 变量UI | `uiTemplates`、`variableSchema`、`variableState`、更新块组成的原生面板 | “变量UI模板” |
| 正则UI | `regex_scripts` 将正文协议文本替换成 HTML | “消息正则脚本生成的UI” |
| 世界书UI | 世界书直接要求 AI 输出 HTML | “世界书直出HTML”，且通常标注不推荐 |
| 正则 | 可能是 `regex_scripts`、世界书 `keys/key`、平台内部正则 | “消息正则脚本”“世界书键正则”“平台内部正则” |
| 世界书正则 | `character_book.entries[*].keys/key` + `useRegex`，只负责召回条目 | 不叫“替换正则” |
| 正则脚本 | `data.extensions.regex_scripts[*]`，处理用户/AI消息或开场白 | “regex_scripts 脚本” |
| 开场白 | `data.first_mes` 的原始首条消息 | “first_mes 原文” |
| 正则替换开场白 | `regex_scripts` 中匹配 first_mes 哨兵并生成应用 | “开场白替换脚本” |
| `regex` / `replacement` | RP-Hub 内部规范字段 | 运行时以这组为准 |
| `findRegex` / `replaceString` | 导入器或 SillyTavern 兼容别名 | 只作导入转换，不与规范字段写冲突双轨 |
| `key` / `keys` | 世界书键的单值/数组兼容字段 | 按目标版本读写契约同步来源 |
| 常驻 | 世界书 `constant`、变量模板、父主题 owner、行动 Dock 等不同机制 | 说清“哪一种常驻” |
| 主题 | 卡内面板视觉，或宿主父页面主题 | “卡内模板视觉”/“父主题宿主注入” |
| 更新 | 变量状态更新、正则替换、宿主重绘、AI重新生成均可能是更新 | 说明“谁更新谁” |

术语纪律：段名是契约，修改前 grep 全卡引用；给 AI 的指令中，同一概念只保留一种说法。世界书键只负责召回，不负责阶段推进；消息正则只负责文本处理，不是变量状态引擎。

## 三、音频互斥协议

目标是：**任何新音频开始前，旧音频已停止**。多个 iframe、开场白 BGM、点歌面板和宿主音频不能各自只管自己的 `document`。

### 1. 全局停止

`stopAllAudios` 先清理当前 `document`，再向上穿透宿主与父 iframe，最多遍历 6 层；每个 `<audio>` 执行 `pause()`、`currentTime=0`、`volume=0`，单个元素或跨沙箱访问失败必须捕获并继续，不得中断其余清理。

### 2. 三个抢占点

1. **开场白提交**：`sendBtn.onclick` 回调第一行先调用 `stopAllAudios()`，再发送或切入正式剧情。
2. **新歌/新音频**：`song.onclick` 在设置 `audio.src` 或播放前先调用 `stopAllAudios()`；“谁抢谁停”，新主音源负责终止旧主音源。
3. **停止按钮**：`akStopBtn.onclick` 同时调用 `stopAllAudios()` 与宿主 `stopGenerate`；停止生成只终止请求，不会自动停止 `<audio>`。

资源初始化不等于播放。启动时保持暂停，只允许明确的用户点击触发播放；不要在 boot 中无条件调用 `play()` 或自动播放型 `ensureBgm()`。如果产品需要淡出，淡出属于实现细节；但互斥结果必须是旧音频确实停止。不要在过场中间无故自动停音乐，否则玩家会判定卡死。

## 四、UI 常驻决策与宿主对接

### 1. 常驻行动 Dock

变量UI收到 `<ui_template_updates>` 后，平台可能通过 `attachUiTemplateBlocksToLastAssistant` 全量重渲染 iframe srcdoc，并把深层 Tab 重置回默认页。把关键行动藏在 Tab 3 等深层页面，会造成“行动界面丢了”的错觉。

采用双层结构：
- Tab 内放详细资料、背包、人物页；
- 探索、交谈、推进、查看状态等关键行动同时放进全局常驻 Dock；
- Dock 只承载可立即决策的行动，不重复堆满所有资料；
- Tab 可用 `localStorage` 记忆，但行动 Dock 不能依赖某个 Tab 才存在；
- 停止音频、停止生成等本地控制走本地事件，不伪装成叙事动作。

“常驻”必须说清承载层：数据源常驻、面板常驻、宿主 launcher 常驻、世界书 constant 常驻不是同一件事。

### 2. 宿主级事件委托

宿主 Vue 局部重绘会替换输入区 DOM；直接绑定在旧 launcher 节点上的 `onclick` 可能随重绘失效。父主题应在宿主 `document` 上安装一次捕获阶段事件委托，沿 `event.target.parentNode` 向上寻找稳定 class，再调用 `openModal(hostWin)` 等宿主动作。使用单例标记（如 `__rphub_launcher_delegated`），避免每次重绘重复绑定。

宿主注入属于版本化运行时集成：命名空间、owner、加载器、自愈桩、卸载与宿主指纹应交给 `rph-version-contract`；本 skill 只保留两个决策：**按钮事件在宿主委托**、**关键行动必须有常驻出口**。

### 3. 模板路径与空槽位

在 `{{#each surrounding}}` 内，当前项已被解构，应直接使用 `{{name}}`、`{{trust}}` 等；不要写 `{{char.name}}`，也不要把 `{{#if}}` 当作可靠条件分支。空槽位优先使用 `data-*` + CSS 隐藏，不用模板条件破坏 DOM 结构。具体模板写法归 `rp-ui`。

## 五、迁移验收顺序

1. 定义目标：变量UI、正则UI、世界书UI，不能只说“UI”。
2. 检查三处联动：模板/变量层、AI输出协议层、显示替换层。
3. 核验 `regex`/`replacement` 与兼容别名、`placement`、`markdownOnly`、捕获组。
4. 复跑 Protection 三种样本：纯文本、含 HTML/CoT、二次渲染。
5. 逐字符验证流式前缀，确认未闭合时不裸露标签。
6. 检索旧活动指令、旧变量名、旧更新块，确认只剩禁止清单或兼容清理脚本。
7. 检查切卡模板 id 是否隔离；检查提交、点歌、停止按钮是否都抢占音频。
8. 检查行动 Dock 是否脱离深层 Tab；宿主 launcher 是否用单例事件委托。
9. 全卡扫描 `\ufffd`；出现乱码字符即停止交付。

## 六、关键铁则

1. **先说清实现方式，再说“UI”** — “UI坏了”不是可执行诊断；先区分变量UI、正则UI、世界书UI或父主题。
2. **迁移必须三处联动** — 数据/模板层、AI输出协议层、显示替换层必须同一提交完成，不能只新增 regex_scripts。
3. **变量UI下线要清空两层空壳** — 删除数据层模板，并清理两处 extensions 镜像字段；空壳会继续遮蔽真实实现并造成跨卡串状态。
4. **正则UI保留原文，显示层再替换** — 提示词层看到状态原文，显示层才生成面板，避免时间与状态延续断裂。
5. **整段包裹必须绕过 Protection** — 使用 `(?=>?)`，并配唯一 marker 与负向先行，防止分片多容器和二次嵌套。
6. **严格匹配必须有流式兜底** — 未闭合标签是正常中间态；没有兜底就会把原始标签露给用户。
7. **正则双字段必须同源** — 运行时优先 `replacement`；修改后同步规范字段与兼容字段，禁止两套值分裂。
8. **世界书键不等于消息正则脚本** — `keys/key` 负责召回条目，`regex_scripts` 负责处理文本；沟通和导出都要按字段区分。
9. **常驻必须说明承载层** — 世界书 constant、变量模板、父主题 owner、行动 Dock 不是同一种常驻，不能混称。
10. **新音频先抢占，停生成不等于停播放** — 提交、点歌、停止按钮都要调用全局音频停止；停止生成只处理请求，不处理 `<audio>`。
11. **重要行动不能藏在深层 Tab** — Tab 可以记忆，决策 Dock 必须常驻；变量重绘不能让玩家失去行动入口。
12. **宿主按钮用单例事件委托** — Vue 重绘会替换节点，宿主 `document` 捕获委托比给瞬时节点绑监听可靠。
13. **不预设视觉风格** — 本 skill 不给颜色、色值、色板、字体或审美模板；CSS 视觉值用变量占位，色值从本卡自己的视觉基调取。
14. **行号以函数名为主且标版本** — 例如 `processRegex`（RP-Hub 1.9.x）或 `parseCot`（RP-Hub 1.9.x）；行号只是版本注脚，不能脱离版本当永久坐标。
15. **迁移后要验收真实链路** — 不能只看 JSON 能解析；要验证提示词层、显示层、流式前缀、二次渲染、切卡隔离、音频抢占、常驻行动与宿主重绘。

> 来源、署名与免责声明见 [CREDITS.md](../../CREDITS.md)

## 参考文件

- [16-unambiguous-terms-and-regex.md](references/16-unambiguous-terms-and-regex.md)：RP-Hub 术语与正则匹配规范
- [23-audio-mutex-and-ui-docking.md](references/23-audio-mutex-and-ui-docking.md)：23. 音频互斥协议、UI常驻决策布局与宿主事件委托规范 (Audio Mutex, UI Docking & Host
- [25-variable-ui-to-regex-ui.md](references/25-variable-ui-to-regex-ui.md)：变量UI ⇄ 正则UI 迁移规范 & Protection 分片陷阱（含切卡串主题根因）

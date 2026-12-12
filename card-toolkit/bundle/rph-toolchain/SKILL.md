---
name: rph-toolchain
description: >-
  管 RP-Hub 角色卡的 API 生成、流式解析、Python 批量改卡、JSON/PNG 工具链与浏览器调试；当用户要批量改、写脚本、用工具自动化、排查怎么调试、确认改了没生效、区分源模块还是 JSON 产物、执行 rebuild 或 API 生成时使用。⚠️ 正则语法归 rp-regex，世界书条目设计与关键词归 rp-worldbook，交付验收归 rph-release-gate；本 skill 不预设任何 UI 样式、配色、色值或色板。触发词（用户真实说法）：批量改／脚本／工具／自动化／怎么调试／改了没生效／源模块／rebuild／API生成。
---

# rph-toolchain

RP-Hub 的工具链专项：把“读卡—改卡—生成—验证—交付”做成可重复、可回滚、可定位的操作链。重点不是手工改一张 JSON，而是用脚本处理批量对象，并能证明改动已经进入运行时。

## 使用边界

- 适合：API 请求与响应生成、上下文构建的定位、SSE 流式处理、Python 批量读改写角色卡、字段兼容归一、HTML/ZIP 工具链、浏览器自动化调试、构建产物核验。
- 不负责：正则表达式本身的写法与渲染语法→`rp-regex`；世界书条目的架构、键与 order→`rp-worldbook`；最终交付验收与发布门禁→`rph-release-gate`。
- UI 只在“工具链调试”层面检查 DOM、层级、可点击性和缓存；不得替用户预设视觉风格。若任务确实要求颜色或主题，使用 CSS 变量占位，不写死色值。

## 版本与坐标纪律

- 以函数名为稳定锚点，行号只做版本注脚：以下坐标均按 **RP-Hub 1.9.x** 记录；大版本升级后必须重新对源码核对。
- API 主链函数锚点：`getApiEndpoint()`（`app.js`，4131–4133，1.9.x 注脚）、`generateResponse()`（`app.js`，4993–6195+，1.9.x 注脚）、`parseCot()`（`utils.js`，9–54，1.9.x 注脚）。
- 世界书扫描与激活的源码锚点：`worldInfoKeyMatchesText()`（`data-services.js`，568，1.9.x 注脚）；不要把旧行号当跨版本契约。

## API 生成流程与流式处理

### 1. 先还原请求链，再看接口报错

RP-Hub 的生成链按这个顺序定位：

1. `generateResponse()` 创建取消控制器，准备本轮请求。
2. 扫描世界书：概率只对同一条目本轮评估一次；`constant=true` 直接激活；激活后按常驻优先、`order` 降序组织。
3. 组装 system 提示词：预设与 system-top/global-note 条目先入，再接用户提示、工具提示、UI 模板上下文。
4. 组装角色前言：`before_char + [Character] + mes_example + after_char`。
5. 合并开场白保险、聊天历史与记忆/总结过滤结果。
6. 处理 at-depth、user-top、assistant-top 注入，并对消息执行 prompt 侧预处理与正则处理。
7. 通过 `getApiEndpoint()` 解析路径：若配置已以 `/v1` 结尾就直接追加，否则补 `/v1/`；主路径通常为 `/chat/completions`。
8. 发出 OpenAI 兼容 POST：`model`、`messages`、`temperature`、`stream`，流式时追加 `stream_options.include_usage`；请求必须可被 `AbortController` 取消。
9. 解析响应，提取 CoT/原生 reasoning 与正文，再把正文交给 UI/渲染链。

调试 API 时先记录：实际 URL、请求模式、模型名、消息数量、最后一条消息角色、响应 `Content-Type`、首个非空数据块和结束信号。不要只看“请求成功”；HTTP 200 也可能是空正文、错误 schema、被当作普通文本或流式边界丢失。

### 2. SSE 流式处理的可靠姿势

- 只有在响应 `Content-Type` 含 `text/event-stream` 时才按流处理；不要仅凭 `settings.stream` 猜测服务端行为。
- 按换行切分，识别 `data: ` 前缀；保留跨 chunk 的半行缓存，下一块到来后再拼接，避免 JSON 被截断。
- `data: [DONE]` 是结束标记；结束前 flush 最后一段缓存，结束后再统一收尾 UI 状态。
- 兼容 `choice.delta` 与 `choice.message`；正文取 `content`，reasoning 先尝试 delta，再尝试 choice 级字段。
- 原生 reasoning 与正文分开累计；UI 刷新应节流（平台使用 `requestAnimationFrame`），不要每个 token 都触发重排。
- `stream=false` 也可能收到 SSE：先尝试完整 `JSON.parse(rawText)`，失败再降级到手动 SSE 解析。
- 流式异常必须保留已收集文本、HTTP 信息和最后一个可解析块，便于复盘；不要用空字符串覆盖已有内容。
- CoT 解析以 `parseCot()` 为锚点：先分离约定标签，再把剩余文本作为正文；标签缺失时正文仍应可显示。

### 3. API 生成的最小证据集

每次生成调试至少保留四类证据：

- 请求证据：最终 URL、请求模式、消息摘要、请求是否被 abort。
- 流证据：Content-Type、chunk 数、解析成功数、`[DONE]` 是否出现、是否存在未闭合 JSON。
- 内容证据：CoT 长度、正文首尾片段、UI 更新块是否为裸 JSON 或兼容包装。
- 结果证据：渲染后的文本、变量/状态是否更新、错误时的原始响应片段。

不要把 API key 写入日志、备份、git 或调试截图；日志只保留脱敏后的配置指纹。

## Python 批量操作卡 JSON

### 1. 读—校验—改—写—读回，五段不可省

批量脚本不要直接 `data['...']` 后一路改到底。先建立明确的读写边界：

```python
from pathlib import Path
import json, os, shutil, tempfile

src = Path('card.json')
backup = src.with_name(src.stem + '_before_change.json')
shutil.copy2(src, backup)

with src.open('r', encoding='utf-8') as f:
    card = json.load(f)

assert isinstance(card, dict)
entries = card.setdefault('data', {}).setdefault('character_book', {}).setdefault('entries', [])
assert isinstance(entries, list)

# 只在这里做有条件、可计数的修改；保留未知字段。
changed = 0

fd, tmp_name = tempfile.mkstemp(prefix=src.stem + '.', suffix='.tmp', dir=src.parent)
os.close(fd)
try:
    with open(tmp_name, 'w', encoding='utf-8', newline='\\n') as f:
        json.dump(card, f, ensure_ascii=False, indent=2)
        f.write('\\n')
    os.replace(tmp_name, src)
finally:
    if os.path.exists(tmp_name):
        os.unlink(tmp_name)

with src.open('r', encoding='utf-8') as f:
    verify = json.load(f)
assert len(verify['data']['character_book']['entries']) == len(entries)
```

关键点：`encoding='utf-8'`；`ensure_ascii=False` 保留中文；临时文件同目录后原子替换；先备份再写；写回必须重新解析；记录 changed 数量、条目总数、ID 重复数和目标字段命中数。

### 2. 字段别名先归一，输出再选一个规范名

不同来源可能出现旧名、导入别名或工坊扩展名。读取时兼容，内存中归一，写出时不要把两套冲突字段混在同一对象里：

- 世界书：`key` ↔ `keys`、`insertion_order` ↔ `order`、`scan_depth` ↔ `scanDepth`、`use_regex` ↔ `useRegex`。
- 开关：`disable`/`disabled` 只作导入兼容，平台运行侧以 `enabled` 为准；禁用条目明确写 `enabled: false`。
- 正则脚本：`findRegex`/`replaceString` 是导入别名；运行对象使用 `regex`/`replacement`。同一脚本不要同时写两套互相矛盾的值。
- 工坊扩展：`contextPercent`、`budgetCap`、`overflowAlert`、`scope` 等未知字段在 Diff/替换时必须保留，不能因“重建对象”被丢掉。

推荐写两个小函数：`get_alias(obj, *names, default=...)` 负责读；`set_canonical(obj, name, value, aliases=...)` 负责写前删除冲突别名。不要全卡盲目重命名；只处理目标路径并记录前后差异。

### 3. 批量新增、改名与清理

- 新条目 ID 用 `max(existing_ids, default=-1) + 1`；先检查 ID 是否真为整数，避免字符串排序造成碰撞。
- 批量新增用“模板默认值 + 每条差异”的结构，模板只负责平台字段，不抹掉源对象的未知扩展。
- 改名或移动 span 目标必须逆序：先改最大编号，再向下改，最后填入新目标；替换必须限定在目标标签上下文内，不能对正文全局 `replace('S39', 'E09')`。
- 清理内容用编译后的正则、`re.DOTALL` 与计数器；每条变更保存旧值摘要，压缩多余空行前先保证代码块/HTML 结构不被误删。
- 批量操作先做 dry-run：输出将改哪些 ID、哪些字段、多少条；确认命中集合正确后再写入。

### 4. 编码与结构验证

- JSON 解析通过不等于卡可用：还要验证 `data.character_book.entries`、`data.extensions.regex_scripts`、UI 模板和扩展字段的类型。
- 中文乱码优先检查文件编码、`ensure_ascii=False`、换行符和重复转码；不要用“重新复制粘贴”掩盖编码问题。
- 结构验证至少包含：JSON 可解析、条目数、ID 唯一、目标 name/keys 数量、enabled 状态、正则双字段一致性、关键扩展字段保留。
- 如需 PNG 交互，导入导出路径仍要验证 `tEXt` chunk 的 `keyword=chara` 与 JSON 解码结果；不要只看 PNG 能否打开。

## 调试工具链

### 1. 先分层定位，不要一上来重写

把故障分成四层：

1. **源层**：脚本/模块/模板是否改对，是否被后续构建覆盖。
2. **产物层**：JSON/HTML/PNG 是否真正包含改动，字段是否被归一或丢弃。
3. **运行层**：浏览器是否加载了正确 URL/版本，缓存、iframe、事件、层级是否阻断。
4. **协议层**：API 请求、SSE 边界、CoT/UI 更新块是否符合预期。

每层只回答一个可验证问题；用摘要、哈希、计数和最小复现代替“看起来应该生效”。

### 2. HTML/浏览器调试

- 不用 `file://` 作为最终判断环境；用本地 HTTP server 提供页面，再给 URL 加 `?v=N` 做 cache-busting。
- 调浏览器 MCP 前固定三步：先 LS 发现可用服务器，再 Read 工具 schema，最后 run_mcp；禁止凭记忆猜参数或复用旧 schema。
- 页面空白：先截图确认，再用 `getBoundingClientRect()` 看活动页是否被推到异常 `top`，再用 `getComputedStyle()` 查 `position`、`z-index`、`pointer-events`。
- 按钮失灵：用 `elementFromPoint()` 查点击点实际命中的元素；若不是按钮，继续查遮挡层、层级和 pointer-events，再检查 `disabled` 与事件绑定。
- 翻页卡住：检查 `currentPage`、`isTransitioning`、活动页数量和定时器释放；不要先改动画时长。
- iframe 内容默认不可跨域直接检查；先确认宿主边界，再决定是否在 iframe 内加可观测日志或用外层证据验证。
- 等待用短间隔 + snapshot/状态复查；滚动容器中的元素点击前先 `scrollIntoView()`。

### 3. “改了没生效”定位顺序

1. 查改动是否落在真正的源模块，而不是被生成器覆盖的 JSON 产物。
2. 查 rebuild/导出是否执行，产物时间、哈希、版本注释是否更新。
3. 查目标 JSON/HTML/PNG 中是否出现变更哨兵；若没有，问题在构建链，不在浏览器。
4. 查页面是否带新版本查询参数，Network/响应内容是否来自新产物。
5. 查运行时 DOM、计算样式、状态变量和事件命中点。
6. 查 API 请求体/流响应是否仍带旧提示词或旧卡数据。

验证“生效”必须至少有一项运行时证据和一项产物证据，不能只凭源码 diff。

## 构建链纪律：源模块 vs JSON 产物

- **源模块是事实源**：如果 JSON/HTML/PNG 是由模板、模块、脚本或构建器生成，默认修改源模块，然后运行对应 rebuild；手改产物只能作为一次性数据修补，并必须标注为手工产物。
- **JSON 产物是交付面**：交付前检查它是否含最终内容、规范字段、版本号和保留字段；不要因源模块正确就跳过产物验证。
- **禁止只改版本号**：若上游版本同时带实质修复，必须比较部件指纹/差异后换骨架并回填；世界书、正则、UI 模板等部件分别核验，不用整卡哈希替代。
- **构建应可回放**：脚本输入、源版本、运行参数、输出路径和验证摘要要能复现；为变更保留备份与日志。
- **rebuild 后做三查**：产物结构可解析；目标内容存在且计数正确；浏览器/API 运行时读取到的是新产物。
- 任何 CSS/主题调试仅验证结构与运行行为；不在本 skill 中决定样式、颜色、色值或色板。具体视觉决策交给对应 UI/主题 skill，并用 CSS 变量占位。

## 关键铁则

1. **先定位层级再修复** — 源、产物、运行时、协议四层必须分开取证；不要用一次“重载”替代定位。
2. **函数名优先，行号带版本** — 以 `generateResponse()`、`worldInfoKeyMatchesText()`、`parseCot()` 等函数名为主；行号只标 1.9.x 注脚，升级后重新核对。
3. **请求与响应都留最小证据** — 记录 URL、模式、Content-Type、chunk/[DONE]、正文摘要；绝不记录 API key。
4. **流式按协议解析** — 处理跨 chunk 半行、`data:` 前缀、`[DONE]`、delta/message 双形态，并保留非流式转 SSE 降级路径。
5. **先备份再写卡** — 备份原文件；写临时文件；原子替换；写回后重新 `json.load()` 验证。
6. **读时兼容，写时规范** — 字段别名只在导入归一层处理；不要把互相冲突的 camelCase/snake_case 或正则双字段混写。
7. **未知字段默认保留** — Diff 与重建只改目标字段；工坊扩展字段不得因模板化重建而丢失。
8. **改名必须限定上下文并逆序** — span/编号移动从大到小处理，只在目标标签内替换，禁止正文全局替换。
9. **批量作业先 dry-run** — 先输出命中 ID、字段、数量和差异摘要，再允许落盘；没有命中时不得用零值或空值“修复”。
10. **rebuild 不是验证** — rebuild 只说明产物被生成；还要读回产物并用浏览器/API 运行证据证明新内容被加载。
11. **缓存问题用版本参数解决** — HTTP server + `?v=N` + 响应内容核对，不能把缓存误判成逻辑错误。
12. **UI 只做可观测性，不做审美预设** — 调试可检查 DOM、层级、尺寸和事件命中；不得凭本 skill 擅自规定样式、配色、色值或色板。
13. **证据不足就停在可复现状态** — 保存输入、输出、错误片段和验证命令；不要用“应该好了”结案。

> 来源、署名与免责声明见 [CREDITS.md](../../CREDITS.md)

## 参考文件

- [03-card-data-model.md](references/03-card-data-model.md)：卡片数据模型
- [08-api-generation.md](references/08-api-generation.md)：API 与生成流程
- [09-cc-collab-toolkit.md](references/09-cc-collab-toolkit.md)：CC 角色卡协作台
- [10-toolchain-debugging.md](references/10-toolchain-debugging.md)：工具链与调试

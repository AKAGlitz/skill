# 卷 5-4 · 工具链、批量工程教训与 JSON/PNG 封包

> API 生成、Python 批量改卡、批量条目工程六条教训、双块 PNG 封包回读规范与调试技巧。

## 本卷目录

1. 工具链总览
2. 批量条目工程六条教训
3. 卡 JSON 与 PNG 双块互转规范
4. 卡数据模型
5. API 批量生成
6. 协同工具箱参考
7. 工具链调试


---

<!-- PART 1: 工具链总览 -->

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

---

<!-- PART 2: 批量条目工程六条教训 -->

# 《高武》世界书扩写中的六条教训

> 2026-12-12 记。来源：把功法、装备、药剂、功德四个库装进大世界总卡，并从 v5.9 一路做到 v6.7 的过程。
> 适用：任何「大批量条目 + 自动门禁」的世界书工程。

---

## 一、汇总口径会掩盖逐条问题

**症状**：工具箱的 `verify_effective_content.py` 报 91.3% 有效占比，PASS，看着没有问题。但换一个口径逐条算，2,233 条里有 1,321 条的有效占比低于七成，功法那 1,470 条平均只剩 136 个有效汉字。

**真凶**：汇总被几条五千字的人物条目拉高。占比是个平均数，平均数不告诉你分布。

**怎么定**：同一份数据按「每一条单独算」再跑一遍，两者的差距就是问题所在。

**复发条件**：任何时候只要指标是一个总和或平均，就要问一句「最差的那一条是多少」。

落盘：`制作文件夹/高武小说拆解/20_质量门禁/check_quality.py`

---

## 二、门禁只能防下限，还会诱导贴着下限写

**症状**：功法库的 `check_library.py` 要求每档 ≥200 汉字，结果几乎每一档都恰好两百出头，而且大量靠重复的模板句凑满。

**真凶**：写手（人或模型）会以门禁为标准，而不是以质量为标准。有下限的地方，下限就是目标。

**怎么定**：门禁之外必须再加一道「重复度」或「独有内容」的检查，两道都过才算合格。

**复发条件**：任何「≥N 字」式的硬性要求。

---

## 三、报数之前必须先数

这一轮里我连续报错三次：

| 我报的 | 实际 | 原因 |
|---|---|---|
| 功法 245 条 | 1,470 条 | 把文件数当成了条目数（每文件 6 品阶） |
| 功德 126 条 | 127 条 | 有一档实际是 19 条，不是 18 |
| 第一星界 L4 地点 0 条 | 实有 2 条 | 按条目名是否含星界名来数，漏掉了 |

**教训**：数字要么当场数出来，要么不报。而且要说清单位，是文件还是条目、是原始字数还是有效字数。

---

## 四、写长中文必然出现代理区乱码

**症状**：`\ud800-\udfff` 或 `\ufffd` 混进正文，表现为一个字消失或变成问号，肉眼常常看不出来。

**频率**：这一轮几乎每一批长文都有，装备库、药剂库、功法库、主线文档无一例外。

**做法**：
```python
import re
bad = re.findall(r'[\ud800-\udfff\ufffd]', t)
```
每次落盘后立刻扫，按上下文推定缺的字补回。功法库一次清掉 24 处。

**注意**：补字是推断，不是原文，应在文档里注明。

---

## 五、子代理的产出必须独立复核

**症状**：子代理报告「S01～S05 全部达到 4,000 以上」。数字大体可信，但不能直接采信。

**做法**：自己用脚本重新数一遍，并抽验它承诺的纪律（例如「不写『你』指代玩家」这一条，要实际去数「你」出现的位置，看是否都在对白里）。

**理由**：子代理和人一样会乐观，而且它看不到你的验收标准。

---

## 六、平衡靠手调必然过头

**症状**：战斗引擎的技能倍率调了四轮，每轮都从一个极端翻到另一个极端（贯穿 13 → 横扫 20 → 贯穿 0 → 横扫 18）。

**真凶**：三个参数互相牵制，手调只能一次动一个，看不出整体。

**做法**：写扫描脚本，在若干随机种子下自动统计分布，再挑参数。不要靠感觉。

---

## 附：可复用的检查清单

- [ ] 指标有逐条口径吗
- [ ] 门禁之外有质量检查吗
- [ ] 每个数字都是数出来的吗，单位说清了吗
- [ ] 长文落盘后扫过乱码吗
- [ ] 子代理的产出独立复核过吗
- [ ] 参数是搜出来的还是手调的

---

<!-- PART 3: 卡 JSON 与 PNG 双块互转规范 -->

# 卡JSON与PNG封包 v4.2

PNG是图像＋卡片文本块。`chara`内容为base64(UTF-8 JSON)，`RoleplayHubCard`内容是原始ASCII JSON（中文Unicode转义），不能把两个都写成base64。

## 选择目标块

```bash
# 默认正确双块，适合需要原生与通用入口的对照
python3 -B scripts/pack_card_png.py --card 卡.json --cover 封面.png -o 卡.png --format dual
# 发布入口已确认采用单chara时：避免重复两份卡载荷
python3 -B scripts/pack_card_png.py --card 卡.json --cover 封面.png -o 卡.png --format chara
python3 -B scripts/pack_card_png.py --verify 卡.png --expect 卡.json --format chara
# 自动识别已有文本块；可用--key-name显式选择
python3 -B scripts/pack_card_png.py --extract 卡.png -o 还原.json
```

工具会剔除封面原有的同名卡文本块，写入当前卡，检查CRC和所选块的JSON一致。需要只用原生块时`--format rphub`。图片扩展名不证明格式；PNG必须实际魔数和解码有效，其他格式转换依赖dwebp/Pillow。

## 验收逐层

源JSON → 目标块专属编码 → CRC → 各块解码与JSON深度相等 → 目标解析器导入 → 真实上传响应。前一层不能代替后一层。双块增加体积，单块兼容性按目标平台核对，不宣称任意平台都接受。

原生防盗/签名字段由平台生成，本工具不伪造。封面和CG分别验质量、来源、实际格式/尺寸、外链和卡内显示；卡内默认引用外链，不为了跨设备模板携带原卡内嵌大图。

---

## 装配要点（2026-12-13 实测，崩铁 v3.78）

### 1. 两块都能直接导入，按目标平台选

- `RoleplayHubCard`：RP-Hub 原生入口，内容是**原始 ASCII JSON**（中文写成 `\uXXXX`）。
- `chara`：SillyTavern／通用入口，内容是 **base64(UTF-8 JSON)**。
- 两块可以并存（双块），也可以只留一块（单块）。
- **不能把两块都写成 base64**，也不能把 `chara` 写成裸 JSON。

### 2. 体积账（实测，同一张 9.01 MB 的卡）

| 块 | 体积 | 为什么 |
|---|---|---|
| `RoleplayHubCard` | 15.67 MB | ASCII 转义，一个汉字 3 字节 → 6 个字符，中文越多膨胀越大 |
| `chara` | 11.75 MB | base64，体积 ×4/3 |
| 图片本身（压缩到长边 1024） | 1.1 MB | |
| 双块合计 | 28.52 MB | |
| 单块 rphub | 16.76 MB | |
| 单块 chara | 12.85 MB | |

结论：**体积大头是双块并存**，压缩 JSON（indent=2 → 无空格）只省 0.19 MB，杯水车薪。只在单一平台用时优先出单块。

### 3. 封面先压再封包

封面长边压到 1024（Pillow `LANCZOS` + `optimize=True`）即可，1.1 MB 的 PNG 足够；不压的话封面能比卡还大（曾出现 16.7 MB 封面）。

### 4. 验收顺序（前一层不能代替后一层）

```
源 JSON → 目标块专属编码 → CRC → 各块解码与 JSON 深度相等 → 目标解析器导入 → 真实上传响应
```

- 工具写完会自动回读 CRC 与 JSON 一致性，不一致直接非零退出。
- `--verify 卡.png --expect 卡.json --format chara` 可单独核验指定块。
- **回读通过不证明发布站点接受**，也不证明运行期交互正常，还要真机导入一次。

### 5. 不要伪造平台字段

`rp_hub_credit`、`rp_hub_fingerprint` 是平台自有防盗指纹，算法未知，工具不写。写了也不会让它更像正版。

### 6. 文件命名与版本

同一版本系列只留最新一版：`项目名_vX.Y.png`。双块／单块属于同系列的不同形态，用后缀区分（`_rphub单块`、`_chara单块`），旧版本进 `归档文件夹/_交付旧版本/<项目名>/`。

---

<!-- PART 4: 卡数据模型 -->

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

---

<!-- PART 5: API 批量生成 -->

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

---

<!-- PART 6: 协同工具箱参考 -->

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

---

<!-- PART 7: 工具链调试 -->

# 工具链与调试

## 概述

RP-Hub 角色卡开发涉及多个环节的工具链：HTML 宣传页制作、ZIP 知识库解析、Python 批量 JSON 操作、浏览器 MCP 自动化调试。本章汇总全链路工具使用方法与调试技巧。

---

## 一、HTML 宣传页换页系统

### 架构

宣传页采用「绝对定位堆叠 + opacity 切换」的多页系统，所有页面堆叠在同一位置，通过 `.active` 类控制显隐：

```html
<div class="pages-container">
  <div class="page active" data-page="0">...</div>
  <div class="page" data-page="1">...</div>
  <div class="page" data-page="2">...</div>
</div>
```

### CSS 定位规则

```css
.pages-container {
  position: relative;
  width: 100%; height: 100%;
  overflow: hidden;
}

.page {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.6s ease, transform 0.6s ease;
  transform: translateX(60px);  /* 默认偏右，入场时滑入 */
  z-index: 1;
}

.page.active {
  opacity: 1;
  pointer-events: auto;
  transform: translateX(0);
  z-index: 2;
}

.page.prev {
  transform: translateX(-60px);  /* 退场时向左滑出 */
}
```

### Z-Index 层级管理

| 层级 | z-index | 用途 | pointer-events |
|------|---------|------|----------------|
| 装饰底层 | 1 | grain 纹理、vignette 暗角 | none |
| 页面层 | 1-2 | .page（active=2，其余=1） | auto/none |
| 内容层 | 5 | .hero-content 等页面内元素 | auto |
| 导航控件 | 300 | top-nav、page-indicator、nav-arrow | auto |
| 目录浮层 | 400 | toc-overlay（全屏遮罩） | auto |

**分配原则**：装饰层永远最低且 `pointer-events:none`；交互控件统一 300；全屏浮层 400；禁止使用 9999。

### 三条铁律

1. **子页面不得设 `position: relative`** — 会覆盖 `.page` 的 `absolute; top:0`，导致页面被推到文档流下方（y=633px），视觉空白
2. **装饰层 z-index 必须为 1** — 高于交互层导致全屏黑屏、按钮失灵
3. **非活跃页面 `pointer-events: none`** — 防止下层页面拦截点击

### isTransitioning 翻页锁

防止快速连点导致动画状态错乱：

```javascript
let isTransitioning = false;
let currentPage = 0;

function goToPage(targetIndex) {
  if (isTransitioning) return;          // 锁定中拒绝操作
  if (targetIndex === currentPage) return;
  if (targetIndex < 0 || targetIndex >= totalPages) return;

  isTransitioning = true;
  const oldPage = pages[currentPage];
  const newPage = pages[targetIndex];

  // 1. 旧页面退出动画（500ms）
  oldPage.classList.add('page-exit-left');

  // 2. 500ms 后切换 active
  setTimeout(() => {
    oldPage.classList.remove('active', 'page-exit-left');
    oldPage.classList.add('prev');
    newPage.classList.add('active', 'page-enter');

    // 3. 700ms 后释放锁
    setTimeout(() => {
      newPage.classList.remove('page-enter');
      oldPage.classList.remove('prev');
      isTransitioning = false;
    }, 700);
  }, 500);

  currentPage = targetIndex;
  updateUI();
}
```

| 阶段 | 时长 | 动作 |
|------|------|------|
| 退出动画 | 500ms | 旧页面向左滑出 + 淡出 |
| 切换瞬间 | 0ms | 移除旧 active，添加新 active |
| 进入动画 | 700ms | 新页面从右滑入 + 淡入 |
| 总时长 | 1200ms | 期间 `isTransitioning=true` |

### 触屏优化

```css
/* 消除移动端蓝色高亮 + 300ms 点击延迟 */
button, a, [role="button"], .dot, .toc-item {
  -webkit-tap-highlight-color: transparent;
  touch-action: manipulation;
  cursor: pointer;
}

/* 触控目标最小 44px（Apple HIG） */
.nav-arrow {
  min-height: 44px;
  min-width: 80px;
}

/* disabled 状态必须关闭交互 */
.nav-arrow:disabled {
  opacity: 0.15;
  cursor: default;
  pointer-events: none;
}
```

**小元素热区扩大技巧**（8px 圆点用 padding + 负 margin 扩大到 24px，视觉不变）：

```css
.dot {
  width: 8px; height: 8px;
  padding: 8px;       /* 撑大盒模型 */
  margin: -8px;       /* 负 margin 抵消位移 */
  position: relative;
}
.dot::after {
  content: '';
  position: absolute;
  top: -8px; left: -8px; right: -8px; bottom: -8px;
}
```

### 导航组件

| 组件 | 实现要点 |
|------|---------|
| 顶部导航栏 | 容器 `pointer-events:none`，子元素 `auto` |
| 右侧圆点指示器 | `.dot.active` 高亮，点击跳转 |
| 左右导航箭头 | 首页 PREV 禁用，末页 NEXT 禁用 |
| 目录浮层（TOC） | `position:fixed; z-index:400`，`.open` 类控制显隐 |

---

## 二、ZIP 知识库解析

### 解压与目录分析

```bash
# 解压到临时工作目录（不污染 /workspace/）
unzip knowledge.zip -d /data/user/work/magic_knowledge/

# 查看目录结构
ls -la /data/user/work/magic_knowledge/
```

### 文件命名规律识别

| 文件名模式 | 内容类型 | 示例 |
|------------|----------|------|
| `ActXX_ChapterXX_AdvYY.md` | 剧情推进 | Act02_Chapter05_Adv06.md |
| `ActXX_ChapterXX_EventYY.md` | 关键事件/对峙 | Act02_Chapter06_Event00.md |
| `ActXX_ChapterXX_Bad01.md` | Bad End 路线 | Act02_Chapter05_Bad01.md |
| `ActXX_ChapterXX_Ending.md` | 结局 | Act02_Chapter06_Ending.md |

### 批量读取策略：并行子代理

大知识库（100+ 文件、50 万字+）无法一次性读入上下文。使用 Explore 子代理并行分析：

```
# 代理1：分析 Chapter05 Adv06-09 + Bad01（结局路线）
# 代理2：分析 Chapter06 Event00-05（前半）
# 代理3：分析 Chapter06 Event06-10（后半）
# 同时启动，最多 3 个并发
```

**子代理任务模板**：

```
分析以下 Markdown 文件，提取：
1. 出场角色（姓名、身份）
2. 关键事件（按时间顺序）
3. 必须保留的原句（重要对白、判词）
4. 场景地点
5. 情感基调

文件列表：
- /data/user/work/story_knowledge/Act02_Chapter06_Event00.md
- ...

返回格式：结构化 Markdown 摘要
```

**并发控制**：
- 最多 3 个并发子代理
- 每个代理负责 5-8 个文件
- 主进程整合所有摘要后统一写入条目

### 从摘要到世界书条目

```
知识库文件 → 子代理摘要 → 主进程整合 → 条目草稿 → Python 脚本注入 JSON
```

**整合规则**：
1. 一个剧情阶段 = 一个世界书条目（如 Event00-02 合并为 ST_07a）
2. 保留原句（重要台词、对白用引号）
3. 添加 span 跳转（条目末尾 `<span style="display:none;">ST_07b</span>`）
4. 分配 ID（`new_id = max(existing_ids) + 1`）
5. 分配 group（剧情类归"剧情"，规则类归"系统规则"）

---

## 三、Python 批量操作角色卡 JSON

### 基本 JSON 读写

```python
import json

# 读取卡片
with open('card.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

entries = data['data']['character_book']['entries']

# 获取下一个可用 ID
max_id = max(e['id'] for e in entries)
new_id = max_id + 1

# 创建新条目
new_entry = {
    'keys': ['S34'],
    'content': '【单元：关键角色现身】\n...\n</magia_data><span style="display:none;">S35</span>',
    'enabled': True,
    'insertion_order': 100,
    'name': 'S34',
    'priority': 40,
    'id': new_id,
    'group': '剧情',
    'position': 'after_char',
    'depth': 4,
    'probability': 100,
    'use_probability': True,
    'selective': True,
    'secondary_keys': [],
    'constant': False,
    'use_regex': False,
    'context_percent': 0.8,
    'budget_cap': 100,
    'overflow_alert': False
}
entries.append(new_entry)

# 写回（ensure_ascii=False 保留中文，indent=2 美化）
with open('card.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
```

### 批量注入多条目

```python
new_entries = [
    {'keys': ['ST07a'], 'content': '...', 'name': 'ST07a', 'group': '剧情'},
    {'keys': ['ST07b'], 'content': '...', 'name': 'ST07b', 'group': '剧情'},
    {'keys': ['ST07c'], 'content': '...', 'name': 'ST07c', 'group': '剧情'},
]

base_id = max(e['id'] for e in entries) + 1
for i, ne in enumerate(new_entries):
    ne['id'] = base_id + i
    ne['enabled'] = True
    ne['priority'] = 40
    ne['position'] = 'after_char'
    ne['depth'] = 4
    ne['probability'] = 100
    # ... 补全其他字段
    entries.append(ne)
```

### 条目重命名与 span 目标修复

**铁则：逆序处理**（从编号最大的开始）：

```python
import re

# 场景：在 S39 位置插入 E09，原 S39-S41 后移
# 逆序！先处理最大编号
replacements = [
    (r'(display:none;")>S41<', r'\1>S40<'),  # S41 → S40
    (r'(display:none;")>S40<', r'\1>S39<'),  # S40 → S39
    # 此时 S39 已空出
    (r'(display:none;")>S39<', r'\1>E09<'),  # S39 → E09
]

for entry in entries:
    content = entry['content']
    for pattern, repl in replacements:
        content = re.sub(pattern, repl, content)
    entry['content'] = content
```

**用上下文标记避免误替换**：

```python
# 危险：会替换正文中的 S39
content = content.replace('S39', 'E09')

# 安全：只替换 span 标签中的目标
re.sub(r'(display:none;")>S39<', r'\1>E09<', content)
```

### 批量内容清理

```python
patterns = [
    # 删除"第三人称叙事"段落
    r'采用小说式第三人称叙事.*?(?=\n【|\n\[|$)',
    # 删除"角色分支判断"段落
    r'角色分支判断.*?分支[ABC]视角路线',
    # 删除零散的视角关键词
    r'第三人称叙事',
]

for entry in entries:
    for p in patterns:
        entry['content'] = re.sub(p, '', entry['content'], flags=re.DOTALL)
    # 压缩多余空行
    entry['content'] = re.sub(r'\n{3,}', '\n\n', entry['content'])
    entry['content'] = entry['content'].strip()
```

### 备份与验证

```python
import shutil
from datetime import datetime

# 时间戳备份
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
shutil.copy2('card.json', f'card_backup_{timestamp}.json')

# 写入后读回验证
with open('card.json', 'r', encoding='utf-8') as f:
    verify = json.load(f)
assert len(verify['data']['character_book']['entries']) == len(entries), '条目数不匹配'
print(f'验证通过：{len(entries)} 条条目')
```

### 常用操作速查

| 操作 | 方法 |
|------|------|
| 查找条目 | `[e for e in entries if e['name'] == 'S34']` |
| 查找最大 ID | `max(e['id'] for e in entries)` |
| 统计分组 | `from collections import Counter; Counter(e['group'] for e in entries)` |
| 查找无 group 的条目 | `[e for e in entries if not e.get('group')]` |
| 查找重复 ID | `[k for k,v in Counter(e['id'] for e in entries).items() if v>1]` |

---

## 四、浏览器 MCP 自动化调试

### 本地 HTTP 服务器

```bash
# file:// 协议缓存严重，必须用 HTTP 服务器
cd /workspace && python3 -m http.server 8765
# 访问 http://localhost:8765/宣传页.html
```

**Cache-Busting**：修改 CSS/JS 后，URL 加版本号强制刷新：
```
http://localhost:8765/宣传页.html?v=2
```

### MCP 工具调用三步流程

每次调用浏览器 MCP 工具前必须完成：

1. **LS** — 列出 MCP 服务器目录，发现可用工具
2. **Read** — 读取工具 JSON 描述文件，了解参数
3. **run_mcp** — 调用工具

**禁止**：不能凭记忆假设参数、不能跳过 LS、不能复用之前的 schema。

### 常用工具

| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `browser_navigate` | 导航到 URL | `{"url": "http://..."}` |
| `browser_snapshot` | 获取 DOM 结构和元素 ref | `{}` |
| `browser_click` | 点击元素 | `{"element": "NEXT按钮", "ref": "ref-id"}` |
| `browser_take_screenshot` | 截图查看效果 | `{}` |
| `browser_evaluate` | 执行 JS 调试 | `{"script": "return ..."}` |

### 调试技巧

**1. elementFromPoint — 排查点击遮挡**：
```javascript
return document.elementFromPoint(120, 650)?.tagName + ' .' + document.elementFromPoint(120, 650)?.className;
```

**2. getBoundingClientRect — 排查 offscreen**：
```javascript
var rect = document.querySelector('.page.active').getBoundingClientRect();
return JSON.stringify({top: rect.top, left: rect.left, width: rect.width, height: rect.height});
// top=633 说明 position 冲突
```

**3. getComputedStyle — 检查计算样式**：
```javascript
var el = document.querySelector('.nav-arrow');
var s = getComputedStyle(el);
return JSON.stringify({position: s.position, zIndex: s.zIndex, pointerEvents: s.pointerEvents});
```

**4. 检查运行时状态**：
```javascript
return JSON.stringify({
  currentPage: currentPage,
  isTransitioning: isTransitioning,
  totalPages: document.querySelectorAll('.page').length
});
```

### 调试工作流

**页面空白**：
```
navigate → screenshot(确认空白) → evaluate(getBoundingClientRect)
  → top=633 说明 position 冲突 → evaluate(getComputedStyle)
  → position=relative 找到根因 → 修复 CSS → navigate(?v=N) → screenshot(验证)
```

**按钮失灵**：
```
navigate → evaluate(elementFromPoint) → 返回非按钮说明被遮挡
  → evaluate(getComputedStyle) 检查 z-index/pointer-events
  → evaluate(btn.disabled) 检查禁用状态
  → 修复 CSS → navigate(?v=N) → click(验证) → screenshot
```

### 注意事项

- iframe 内容不可访问（只能操作 iframe 外的元素）
- 原生对话框不阻塞（confirm() 默认返回 true）
- 等待策略用短间隔（1-3秒）+ snapshot 检查，不要一次性长等待
- 嵌套滚动容器点击前先 scrollIntoView

---

## 五、PNG tEXt 嵌入与导入导出

### 导出原理（card-utils.js）

角色卡导出为 PNG 时，将完整 JSON base64 编码后注入 PNG 的 tEXt chunk：

```javascript
// card-utils.js
function writePngTextChunk(pngBytes, keyword, base64Data) {
    // 在 IHDR 之后插入 tEXt chunk
    // keyword = "chara"
    // text = base64(JSON.stringify(cardData))
}
```

### 导入解析

```javascript
// 从 PNG 读取 tEXt chunk
function readPngTextChunk(pngBytes) {
    // 扫描 chunks，找到 keyword="chara" 的 tEXt
    // base64 解码 → JSON.parse → 卡片数据
}
```

### 字段映射

导出时内部名 → 规范名转换：

| 内部名（CC协作台） | 导出名（chara_card_v3） |
|---|---|
| `worldInfo` | `character_book.entries` |
| `regexScripts` | `extensions.regex_scripts` |
| `uiTemplates` | `extensions.rp_hub_ui_templates` |
| `extensions.rp_hub_watermark` | `extensions.rp_hub_watermark` |

---

## 六、IndexedDB 存储架构

### RP-Hub 平台存储（app.js 行 1727-1875）

```javascript
const openAppDB = async () => {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open(dbName, dbVersion);
        request.onupgradeneeded = (event) => {
            const db = event.target.result;
            if (!db.objectStoreNames.contains(storeName)) {
                db.createObjectStore(storeName);
            }
        };
        request.onsuccess = (event) => { db = event.target.result; resolve(db); };
        request.onerror = (event) => reject(event.target.error);
    });
};
```

| 存储项 | 位置 | 用途 |
|--------|------|------|
| `rp_hub_cards` | IndexedDB | 角色卡数据 |
| `rp_hub_settings` | IndexedDB | 平台设置（model/temperature/apiKey 等） |
| `rp_hub_chats` | IndexedDB | 聊天记录 |

### CC协作台存储

| 模块 | 库名 | Store | 用途 |
|------|------|-------|------|
| DB | CCv10 | kv | 通用KV |
| AvatarCache | CC_Avatars | av | 头像缓存 |
| CharDB | CC_CharShards | chars | 角色分片 |
| PackDB | CC_PromptPacks | packs | 提示词包 |

**分片存储**：localStorage 键 `cc_char_index`（角色 ID 列表）、`cc_char_<id>`（单角色分片，清空 base64 头像）。只写签名变化的角色，`QuotaExceededError` 二次验证，孤儿分片恢复。

---

## 七、调试速查表

| 症状 | 可能原因 | 诊断方法 | 修复 |
|------|----------|----------|------|
| 全屏黑屏 | 装饰层 z-index 过高 | getComputedStyle | z-index 降为 1 |
| 页面空白 | position:relative 冲突 | getBoundingClientRect | 删除 relative |
| 按钮失灵 | z-index 低/pointer-events | elementFromPoint | 提高 z-index |
| CSS 不更新 | 浏览器缓存 | — | URL 加 ?v=N |
| 翻页卡住 | isTransitioning 未释放 | evaluate 检查变量 | 检查 setTimeout |
| 两个页面同时显示 | active 类未正确移除 | querySelectorAll | 检查 goToPage 逻辑 |
| span 跳转断裂 | 重命名未同步更新 | grep 搜索旧名称 | 逆序替换 |
| 条目不触发 | keys 含描述性词 | 检查 keys 数组 | 只保留阶段编号 |
| 误触发 | 多条目共享 key | Counter 统计 | 去重 |
| 中文乱码 | 编码错误 | 检查文件编码 | UTF-8 + ensure_ascii=False |
| 多个空白容器 | Protection 分片 | 检查正则是否含 `<>` | 加 `(?=>?)` |
| 容器只有顶部一小块 | FB 注入 DOCTYPE 在 style 前 | 检查 FB 输出 | FB 正则加 `(?=>?)` |
| 高亮破坏 CSS | 高亮正则匹配 CSS 类名 | 检查 CSS 中文 | Unicode 转义 |
| disabled 不生效 | 平台只检查 enabled | 检查字段 | 改 `enabled: false` |

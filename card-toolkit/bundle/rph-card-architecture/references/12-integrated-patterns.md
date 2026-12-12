# 综合技术模式：复杂卡的通用工程范式

## 概述

本文档抽象自多张复杂角色卡的成功工程实践，提供一组**可复用的技术模式骨架**，不绑定任何具体卡或题材。内容包括：单窗口悬浮球（FB）、CoT 思维链协议、变量系统三层协同、世界书阶段跳转链、关键正则脚本集、开场白 HTML 场景系统、多脚本执行顺序。所有示例使用占位符命名（如 `角色A`、`状态X`、`物品N`），开发者按自己的题材替换。

---

## 一、单窗口悬浮球（FB）通用骨架

### 架构原理

FB 采用「单窗口」模式：通过一个正则脚本，在 AI 输出末尾追加一个完整的 `<!DOCTYPE html>` 自包含应用。该应用在 iframe sandbox 中运行，包含拖拽面板、状态显示、音乐播放等功能。

### 正则脚本定义

```json
{
    "name": "悬浮球面板注入",
    "regex": "^(?![\\s\\S]*rp-parent-float-owner-v2)([\\s\\S]*)$(?=>?)",
    "replacement": "$1<!DOCTYPE html><html><head><style>html,body{margin:0;padding:0;background:transparent}</style></head><body><script>(function(){...完整FB代码...})();</script></body></html>",
    "flags": "g",
    "placement": [2],
    "enabled": true
}
```

**关键点**：
- `(?![\s\S]*rp-parent-float-owner-v2)` — 负向断言，排除已有 FB 标记的文本，防止重复注入
- `(?=>?)` — 绕过 Protection 分片，确保整段文本操作
- `$1` — 保留原始内容（已被容器脚本处理），在其后追加 FB 应用
- `placement: [2]` — 仅 AI 输出

### 单窗口去重机制（两层）

```javascript
// 第一层：正则层去重
// 正则中的 (?![\s\S]*rp-parent-float-owner-v2) 排除已有标记

// 第二层：运行时 DOM 清理
var existing = document.querySelectorAll('[class*="rp-parent-float-owner-v2"]');
existing.forEach(function(el) { el.remove(); });

// 生成唯一标识
var OWN = 'rp-parent-float-owner-v2-' + Math.random().toString(36).slice(2);
```

### FB 完整源码骨架

```javascript
(function() {
    // ========== 配置 ==========
    var KEY = 'rp_parent_float_menu_pos_v2';  // localStorage 位置键
    var OWN = 'rp-parent-float-owner-v2-' + Math.random().toString(36).slice(2);

    // ========== 清理旧实例 ==========
    var existing = document.querySelectorAll('[class*="rp-parent-float-owner-v2"]');
    existing.forEach(function(el) { el.remove(); });

    // ========== 创建容器 ==========
    var container = document.createElement('div');
    container.className = OWN;
    container.style.cssText = 'position:fixed;z-index:99999;';

    // ========== 悬浮球按钮 ==========
    var ball = document.createElement('div');
    ball.style.cssText = [
        'width:48px;height:48px;border-radius:50%',
        'background:linear-gradient(135deg,var(--grad-a),var(--grad-b))',
        'cursor:grab;box-shadow:var(--panel-shadow)',
        'display:flex;align-items:center;justify-content:center',
        'transition:transform 0.3s ease'
    ].join(';');

    // SVG 图标
    ball.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="white">' +
        '<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z"/>' +
        '<circle cx="12" cy="12" r="4"/></svg>';

    // ========== 面板 ==========
    var panel = document.createElement('div');
    panel.style.cssText = [
        'position:absolute;left:60px;top:0',
        'width:280px;max-height:400px;overflow-y:auto',
        'background:var(--panel-bg);border-radius:12px',
        'padding:16px;color:var(--panel-text);font-size:13px',
        'display:none;box-shadow:var(--panel-shadow)'
    ].join(';');

    // ========== 状态显示 ==========
    var stateDiv = document.createElement('div');
    stateDiv.id = 'fb-state';
    stateDiv.innerHTML = '<div style="opacity:0.6;font-size:11px;margin-bottom:8px">状态面板</div>';

    // ========== 音乐播放器 ==========
    var audio = new Audio();
    audio.loop = true;
    var musicBtn = document.createElement('button');
    musicBtn.textContent = '播放 BGM';
    musicBtn.style.cssText = 'width:100%;padding:8px;margin:4px 0;border:none;border-radius:6px;background:var(--btn-bg);color:var(--btn-text);cursor:pointer';

    var isPlaying = false;
    musicBtn.onclick = function() {
        if (!isPlaying) {
            audio.src = 'https://example.com/bgm.mp3';
            audio.play();
            musicBtn.textContent = '暂停 BGM';
            isPlaying = true;
        } else {
            audio.pause();
            musicBtn.textContent = '播放 BGM';
            isPlaying = false;
        }
    };

    // ========== 拖拽逻辑 ==========
    var isDragging = false;
    var offsetX = 0, offsetY = 0;

    function startDrag(e) {
        isDragging = true;
        var touch = e.touches ? e.touches[0] : e;
        var rect = ball.getBoundingClientRect();
        offsetX = touch.clientX - rect.left;
        offsetY = touch.clientY - rect.top;
        ball.style.cursor = 'grabbing';
        e.preventDefault();
    }

    function onDrag(e) {
        if (!isDragging) return;
        var touch = e.touches ? e.touches[0] : e;
        var x = touch.clientX - offsetX;
        var y = touch.clientY - offsetY;
        // 边界限制
        x = Math.max(0, Math.min(x, window.innerWidth - 48));
        y = Math.max(0, Math.min(y, window.innerHeight - 48));
        container.style.left = x + 'px';
        container.style.top = y + 'px';
    }

    function endDrag() {
        if (!isDragging) return;
        isDragging = false;
        ball.style.cursor = 'grab';
        // 持久化位置
        try {
            localStorage.setItem(KEY, JSON.stringify({
                left: container.style.left,
                top: container.style.top
            }));
        } catch(_) {}
    }

    ball.addEventListener('mousedown', startDrag);
    ball.addEventListener('touchstart', startDrag, { passive: false });
    document.addEventListener('mousemove', onDrag);
    document.addEventListener('touchmove', onDrag, { passive: false });
    document.addEventListener('mouseup', endDrag);
    document.addEventListener('touchend', endDrag);

    // ========== 点击展开/收起 ==========
    var clickStartTime = 0;
    ball.addEventListener('click', function() {
        // 区分点击和拖拽（移动距离小于 5px 视为点击）
        if (Date.now() - clickStartTime < 300) {
            panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
        }
    });
    ball.addEventListener('mousedown', function() { clickStartTime = Date.now(); });

    // ========== 恢复位置 ==========
    try {
        var saved = JSON.parse(localStorage.getItem(KEY) || '{}');
        if (saved.left) container.style.left = saved.left;
        if (saved.top) container.style.top = saved.top;
        else { container.style.right = '20px'; container.style.bottom = '20px'; }
    } catch(_) {
        container.style.right = '20px';
        container.style.bottom = '20px';
    }

    // ========== 组装 ==========
    panel.appendChild(stateDiv);
    panel.appendChild(musicBtn);
    container.appendChild(ball);
    container.appendChild(panel);
    document.body.appendChild(container);
})();
```

### FB 功能清单

| 功能 | 实现方式 | 持久化 |
|------|---------|--------|
| 可拖拽面板 | mousedown/mousemove/mouseup + touch 事件 | localStorage 存位置 |
| 状态显示 | 动态 DOM 更新 | localStorage 存状态 |
| 音乐播放器 | 内嵌 Audio + UI | localStorage 存播放列表 |
| SVG 图标 | 内联 SVG | — |
| CSS 动画 | @keyframes + transition | — |
| 点击/拖拽区分 | 时间差 + 移动距离判定 | — |
| 去重 | 正则负向断言 + 运行时 DOM 清理 | — |

### 开场白与 FB 的协同

| 消息类型 | 容器脚本 | 开场白脚本 | FB 脚本 | 最终效果 |
|----------|---------|-----------|---------|---------|
| 开场白（带唯一标记） | 跳过（负向断言） | 替换为 HTML | 跳过（已有标记） | 纯开场白 UI |
| 普通 AI 回复 | 包裹容器 | 跳过（无标记） | 追加 FB | 容器正文 + 悬浮球 |

开场白 HTML 中包含 `<!-- rp-parent-float-owner-v2 -->` 注释标记，使 FB 脚本跳过注入。

---

## 二、CoT 思维链协议通用模板

CoT（思维链）是一段常驻世界书条目，要求 AI 在输出正文前先做结构化推演。它是**裁定笔记而非小说**，不同驱动维度下重心不同（见 references/15）：叙事型重公平性检查，人物型重信息边界与角色一致性，情感型重情绪状态追踪，世界型重世界状态一致性裁定。

### 设计四则（先于任何模板，见 SKILL.md 铁则 91）

无论采用下述哪种模板，CoT 设计必须先过四条铁律：

1. **规划不检查**：每个确认项写"本轮要做 X"，严禁"已确认/已完成/检查通过/以上确认完毕"式复盘句——逐项检查会让 AI 在 CoT 内空转，是思维链进循环的头号根因。下方模板的 [8.自我反驳] 与 [9.执行锁定] 属于**重量级配置**，只在长链推理/悬疑推理类卡上使用；日常 RP 卡建议整段删除（它们正是"检查式 CoT"的最大来源，实测收益低于循环风险）。轻量卡的 CoT 应当在规划完直接闭合落笔，无复盘环节。
2. **保持轻量**：总长设硬上限（120~200 字），每项 1~2 行短语，禁止复述条目内容——CoT 越臃肿，正文注意力越被稀释，文风越不稳。
3. **只强调容易被忽略的**：通用规则不进 CoT，只有"AI 容易忘、忘一轮就穿帮"的机制点配占一行（状态机 NEXT、形态切换扳机、契约槽位值、隐藏信息已读状态等）。
4. **幕后信息不进 CoT**：CoT 折叠卡玩家可见——设定层内部命名（面具名/形态名/协议名）禁止原样写进 CoT，用中性代称；状态切换只写扳机与方向，正文严禁"她戴上了 XX 面具"式元叙述，切换以行为渐变呈现（玩家"感觉到她变了"而非"被告知她变了"）。

### 协议模板（世界书常驻条目）

```
AI每次输出正文前，必须先生成<cot>标签包裹的内部逻辑推演区域，闭合后再输出正文。

【CoT前置铁律·最高优先级】
①CoT是AI给自己看的分析推演笔记，不是给玩家看的小说。禁止叙事化写作。
②CoT内禁止使用对话引号和正文格式——所有括号注释一律使用[]，禁止使用全角圆括号。
③禁止写角色感官描写、文学修辞、情绪铺陈。写"角色A反应为沉默+握拳"，不写"角色A心里一惊"。
④每字段用字段名｜值格式，单字段不超过3行，禁止段落式叙述。
⑤CoT用分析性、客观性语言，不用文学性语言。
⑥CoT内不含正文句子。

通用步骤结构（按维度裁剪）：

[1.阶段标识]
阶段｜[当前阶段号·阶段名]
日时｜第X天·[早上/下午/晚上/深夜]
地点｜[当前地点]
玩家输入摘要｜[一句话总结玩家这轮说了/做了什么]

[2.信息边界][无变化写"→跳过"]
玩家知道｜[玩家当前掌握的信息]
玩家不知道｜[玩家不该知道的信息]
在场角色知道｜[列出在场角色各自掌握的关键信息]
本轮新增/消除不对称｜[信息鸿沟的变化]
迷雾检查｜[当前阶段的未知信息是否被正确隐藏？]

[3.行动裁定]
性格校验｜[相关角色的当前心理状态、立场和反应倾向]
逻辑预演｜玩家意图→角色反应→环境反馈→后果
裁定结果｜[成功/失败/部分成功/意外代价]
裁定依据｜[综合评估]

【裁定铁律·合理性优先于顺从】
①玩家行动不一定成功。不合理或难度过高→判定失败。
②合理行动可部分成功或伴随代价。
③重要角色有自己的计划、底线和判断，不会无条件配合玩家。
④世界不等待玩家。犹豫/选择错误→危机继续推进。

[4.角色自利][无角色参与写"→跳过"]
[角色名]｜本轮目的：[该角色这轮的自身目的]

[5.剧情推进]
阶段推进检查｜是否满足当前阶段的跳转条件？
世界事件｜[外部事件/威胁/时间流逝影响]

[6.记忆滚动]
上轮｜[一句话≤30字总结上轮]
①[关键事件/状态变化，≤30字] ...最多6条

[7.数据同步]
[列出本轮需要更新的变量：state=xxx | 属性=xxx | 关系=xxx | 物品变化...]

[8.自我反驳]
问1：本轮CoT内是否有全角圆括号、对话引号、正文叙事句子？
问2：是否遵循了角色设定？角色反应是否有活人感？
问3：信息边界是否被严格遵守？迷雾是否正确维持？
问4：关键线索是否已提前呈现（公平性）？
问5：本轮玩家行动的结果是否合理？是否有代价？
问6：世界是否在自行运转？
问7：正文是否存在冗余模式？
问8：正文字数是否达标？不足则计划补充内容。

[9.执行锁定]
文风检查｜①对话格式②心理描写③禁用词④元信息隔离⑤排版密度⑥反重复⑦CoT格式
首句预告：[写出正文第一句话]
→ 偏差则回到[自我反驳]修正。通过则闭合标签，开始输出正文。

初始化规则：若为第一轮对话，[记忆滚动]用角色卡原始设定填充。
```

### CoT 折叠正则脚本

```json
{
    "name": "CoT折叠",
    "regex": "<cot>([\\s\\S]*?)<\\/cot>",
    "replacement": "<details style='background:var(--fold-bg);border:1px solid var(--fold-line);border-radius:4px;margin:3px 0 0;overflow:hidden'><summary style='padding:3px 10px;cursor:pointer;color:var(--fold-title);font-size:9px;letter-spacing:0.06em;list-style:none;user-select:none'> 推演过程 ▸</summary><div style='padding:2px 10px 6px;font-size:9px;line-height:1.2;color:var(--fold-text);opacity:0.25;white-space:pre-wrap;max-height:400px;overflow-y:auto'>$1</div></details>",
    "flags": "g",
    "markdownOnly": true,
    "placement": [2]
}
```

**效果**：将 CoT 推演区域折叠为低透明度（opacity:0.25）的可展开 `<details>`，玩家默认看不到但可展开查看。`markdownOnly: true` 表示仅用户可见，不发送给 AI。

---

## 三、变量系统三层协同

### 三层架构

```
variableSchema   ← 变量定义与说明（给AI看）
variableState    ← 变量初始值（给UI渲染用）
htmlTemplate     ← UI模板（引用variableState的变量）
data_block       ← AI每轮输出的数据块（更新variableState）
```

### 数据块输出范例（占位）

```
<data>
player_name=玩家名
state_x=常态
attr_a=80
attr_b=75
stage=S03
loc=当前地点
nearby=在场角色
relation=角色A:65:态度,角色B:40:态度
item_1_name=物品A
item_1_icon=物
item_1_desc=一句话描述
item_1_count=1
item_1_usable=true
item_1_viewable=true
item_1_exist=true
</data>
```

### 物品系统（7字段 × N槽位）

| 字段 | 用途 | 值 |
|------|------|-----|
| `item_N_name` | 名称 | 获得时输出，失去时设为空 |
| `item_N_icon` | 图标 | 单个汉字（如"机"代表手机） |
| `item_N_desc` | 描述 | 一句话说明用途/状态 |
| `item_N_count` | 数量 | 整数 |
| `item_N_usable` | 可使用 | true/false → 决定UI"使用"按钮显隐 |
| `item_N_viewable` | 可查看 | true/false → 决定UI"查看"按钮显隐 |
| `item_N_exist` | 存在 | true/false → 控制物品栏格子显隐 |

**物品系统说明（核心约束段落）**：

```
■ 物品系统：
- 玩家最多持有N件物品（item_1 ~ item_N），对应UI物品栏N个格子。
- 获得物品时：从item_1到item_N找到第一个exist=false的空位，输出该槽位的全部7个字段。
- 失去物品时：将该槽位exist设为false，name设为空，usable/viewable设为false。
- 数量变化时：仅输出item_N_count，其他字段省略。
- usable判定：消耗型物品usable=true；纯信息类usable=false+viewable=true；装备类usable=true。
- icon必须为单个汉字，选取物品名称中最具代表性的字。
- 玩家点击UI"查看"→发送"查看 物品名"，点击"使用"→发送"使用 物品名"。
- 物品变化只在有变化时输出对应槽位，无变化时省略所有item字段。
```

### 隐藏变量注入（系统指令类）

```python
# variableState 中定义（UI不显示）
vs['gen_length_rule'] = '【字数约束】每轮正文不少于1000字...'

# variableSchema 中说明
schema['gen_length_rule'] = '【系统指令·字数约束】隐藏规则变量，AI无需在数据块中输出'

# htmlTemplate 中不引用（隐藏）
# 验证：'{{gen_length_rule}}' not in html
```

**要点**：隐藏系统指令变量（字数约束、格式约束等）只在 variableState/Schema 中定义，每轮自动注入 AI 上下文，不放入 htmlTemplate（铁则 17）。

### 三层一致性验证脚本

```python
import json
uit = card['data']['uiTemplates'][0]
vs = uit['variableState']
html = uit['htmlTemplate']
schema = json.loads(uit.get('variableSchema', '{}'))

# 1. variableState vs variableSchema
vs_vars = set(vs.keys())
schema_vars = set(schema.keys()) - {'_update_rules'}
missing_schema = vs_vars - schema_vars  # vs有但schema没有
missing_vs = schema_vars - vs_vars       # schema有但vs没有

# 2. 隐藏变量不在htmlTemplate中
for var in ['gen_length_rule']:
    if '{{' + var + '}}' in html:
        print(f'ERROR: {var} should not be in htmlTemplate')

# 3. 物品字段完整（N个槽位×7个字段）
N = 8
for n in range(1, N+1):
    for field in ['name', 'icon', 'desc', 'count', 'usable', 'viewable', 'exist']:
        key = f'item_{n}_{field}'
        if key not in vs:
            print(f'MISSING: {key}')
```

---

## 四、世界书阶段跳转链

### 阶段编号体系（示例前缀）

```
F01-F26        主线阶段组一
S01-S40        主线阶段组二
E01-E10        特殊事件
ST_01-ST_10    支线/特殊触发（下划线前缀防碰撞）
```

### 隐藏跳转机制

AI 在每轮回复的数据块之后输出隐藏 span 代码触发下一阶段：

```html
<span style="display:none;">S03</span>
```

世界书中对应的阶段条目以阶段号为 key，当文本中出现该 span 时触发。

### ST_ 前缀防碰撞

**问题**：RP-Hub 使用子串匹配关键词。`ST02a` 包含 `T02`，当 `ST02a` 出现时，`T02` 条目也会误触发。

**解决方案**：所有 ST 键加下划线前缀：`ST02a` → `ST_02a`。`ST_02a` 不再包含 `T02`，碰撞消除。

```python
# 验证子串碰撞
for a in unique_keys:
    for b in unique_keys:
        if a != b and len(a) >= 3 and a in b:
            print(f'Collision: [{a}] is substring of [{b}]')
```

### 迷雾系统（信息边界）

每个剧情阶段条目包含【本单元未知信息（迷雾）】段落：

```
【本单元未知信息（迷雾）】
- 关键真相甲（在阶段F20揭露）
- 关键真相乙（在阶段S30揭露）
- 角色X的秘密（关系值=70可暗示，=90完全揭露）
```

AI 必须严格遵守信息边界，不能让角色知道不该知道的信息。CoT 第 2 步【信息边界】和第 8 步【自我反驳·问3】强制检查迷雾维持。

### 阈值状态标签触发

当角色某项数值进入设定区间，AI 在数据块后输出标签触发对应世界书条目：

```
0-39    常态
40-64   状态倾向A
65-79   状态B
80-99   状态C（可逆转）
100     终态（不可逆）
```

```
角色A状态倾向A    → 触发 [状态：角色A] 条目的倾向内容
角色A状态B        → 触发同条目的B内容
```

### 关键词设计原则

1. **keys 只含阶段编号**：Sxx/STxx/Exx，禁止描述性关键词
2. **泛关键词删除**：会被误触发的短词（常见名词、地名）
3. **危险短词替换**：避免与其他条目关键词形成子串关系
4. **重复键检查**：同一 key 不能出现在多个条目中

---

## 五、关键正则脚本集（通用模式）

### 角色名高亮（含负向前瞻防标签污染）

```json
{
    "name": "角色名高亮",
    "regex": "(角色A|角色B|角色C)(?!状态倾向A|状态B|终态)",
    "replacement": "<span style='color:gold;font-weight:bold'>$1</span>",
    "flags": "g",
    "markdownOnly": true,
    "placement": [2]
}
```

**关键**：负向前瞻 `(?!状态倾向A|状态B|终态)` 防止名字高亮匹配状态标签（如"角色A状态倾向A"中的"角色A"）。

### 术语高亮

```json
{
    "name": "术语高亮",
    "regex": "(术语甲(?!化)|术语乙(?!化)|术语丙|调色盘|专有物)",
    "replacement": "<span class=\"term\">$1</span>",
    "flags": "g",
    "markdownOnly": true,
    "placement": [2]
}
```

**关键**：`术语甲(?!化)` 防止"术语甲"匹配"术语甲化"中的前缀。

### 状态标签隐藏（暴力兜底）

```json
{
    "name": "状态标签隐藏",
    "regex": "(角色A|角色B|角色C)(状态倾向A|状态B|终态)",
    "replacement": "",
    "flags": "g",
    "markdownOnly": false,
    "placement": [2]
}
```

**暴力兜底**：直接把所有"角色名+状态后缀"组合替换为空白，确保状态标签不在正文可见。`markdownOnly: false` 表示同时影响发送给 AI 的内容（AI 看不到标签，但世界书已注入对应条目）。

### 关系数值隐藏

```json
{
    "name": "关系数值隐藏",
    "regex": "(角色A|角色B|角色C):\\d+:\\w+",
    "replacement": "",
    "flags": "g",
    "markdownOnly": false,
    "placement": [2]
}
```

### 数据块隐藏

```json
{
    "name": "数据块隐藏",
    "regex": "<data>[\\s\\S]*?<\\/data>",
    "replacement": "",
    "flags": "g",
    "markdownOnly": false,
    "placement": [2]
}
```

### 对话气泡（CSS 类名 Unicode 转义）

```json
{
    "name": "对话气泡",
    "regex": "【(角色A|角色B|角色C)：([\\s\\S]*?)】",
    "replacement": "<div class=\"bubble b-\\006A31\\007FBD\"><span class=\"name\">$1</span><span class=\"text\">$2</span></div>",
    "flags": "g",
    "markdownOnly": true,
    "placement": [2]
}
```

**关键**：CSS 类名中的 CJK 字符必须 Unicode 转义，防止高亮正则匹配 CSS 类名中的中文（见铁则 5）。

---

## 六、开场白 HTML 场景系统

### 场景架构

```html
<div class="grimoire">
    <div id="menuScene" class="scene active">主菜单</div>
    <div id="textScene" class="scene">作者的话</div>
    <div id="creditsScene" class="scene">致谢名单</div>
    <div id="selectScene" class="scene">角色选择</div>
    <div id="galleryScene" class="scene">画廊</div>
    <div id="customScene" class="scene">自定义</div>
</div>
```

### CSS 场景显示机制

```css
.scene {
    position: absolute;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.5s ease;
}
.scene.active {
    opacity: 1;
    pointer-events: auto;
}
```

**注意**：不用 `display:none`，而是用 `opacity:0 + pointer-events:none`，配合 transition 实现淡入淡出。

### showScene 函数

```javascript
function showScene(sceneId) {
    document.querySelectorAll('.scene').forEach(function(s) {
        s.classList.remove('active');
    });
    var target = document.getElementById(sceneId);
    if (target) target.classList.add('active');
}
```

### div 平衡验证（关键！）

**最常见的 bug**：某个场景的 `</div>` 未闭合，导致后续所有场景嵌套在其内部，表现为"只有第一个场景能用，其他全空白"。

```python
import re
scenes = ['menuScene', 'textScene', 'creditsScene', 'selectScene', 'galleryScene', 'customScene']
for scene in scenes:
    start = html.find(f'id="{scene}"')
    start = html.rfind('<div', 0, start)
    depth = 0
    pos = start
    while pos < len(html):
        if html[pos:pos+4] == '<div': depth += 1; pos += 4
        elif html[pos:pos+6] == '</div>':
            depth -= 1; pos += 6
            if depth == 0: break
        else: pos += 1
    block = html[start:pos+6]
    opens = len(re.findall(r'<div', block))
    closes = len(re.findall(r'</div>', block))
    print(f'{scene}: {opens} opens, {closes} closes [{"OK" if opens==closes else "MISMATCH"}]')
```

### Vue 代理获取用户头像

自定义角色使用 RP-Hub 用户头像，通过 Vue 代理逐层向上查找：

```javascript
let current = window;
let proxy = null;
for (let depth = 0; depth < 8 && current; depth += 1) {
    try {
        const app = current.document.querySelector('#app');
        proxy = app?.__vue_app__?._container?._vnode?.component?.proxy;
        if (proxy?.user) break;
    } catch (_) {}
    if (current === current.parent) break;
    current = current.parent;
}
const avatar = proxy?.user?.avatar || '';
```

### AudioManager 音频系统

```javascript
var AudioManager = (function () {
    var bgmEl = null;
    var bgmTargetVol = 0.5;
    var fadeTimer = null;
    var originalBgmSrc = null;  // 用于 swapBgm/restoreBgm

    function _fade(from, to, ms, onDone) { /* 淡入淡出 */ }
    function ensureBgm() { /* 确保BGM播放 */ }
    function play(src, volume, onEnded) { /* 播放音效 */ }

    // BGM切换（特殊页面音乐）
    function swapBgm(newSrc) {
        if (originalBgmSrc === null) originalBgmSrc = bgmEl.src;
        _fade(bgmEl.volume, 0, 600, function () {
            bgmEl.pause();
            bgmEl.src = newSrc;
            bgmEl.play();
            _fade(0, bgmTargetVol, 800);
        });
    }

    function restoreBgm() {
        if (originalBgmSrc === null) return;
        _fade(bgmEl.volume, 0, 600, function () {
            bgmEl.src = originalBgmSrc;
            originalBgmSrc = null;
            bgmEl.play();
            _fade(0, bgmTargetVol, 800);
        });
    }

    return {
        initBgm: initBgm, stopBgm: stopBgm, play: play,
        ensureBgm: ensureBgm, swapBgm: swapBgm, restoreBgm: restoreBgm
    };
})();
```

### 致谢/图鉴分页系统

```javascript
var CREDITS_PAGES = [
    { name: '协作者A', image: 'url1', text: '感谢文字1' },
    { name: '协作者B', image: 'url2', text: '感谢文字2' },
];
var currentCreditsPage = 0;

function showCreditsPage(pageIdx) {
    if (pageIdx < 0) pageIdx = 0;
    if (pageIdx >= CREDITS_PAGES.length) pageIdx = CREDITS_PAGES.length - 1;
    currentCreditsPage = pageIdx;
    var page = CREDITS_PAGES[pageIdx];
    document.getElementById('creditsImage').src = page.image;
    document.getElementById('creditsName').textContent = page.name;
    document.getElementById('creditsText').textContent = page.text;
    document.getElementById('creditsPageInfo').textContent = (pageIdx + 1) + ' / ' + CREDITS_PAGES.length;
    document.getElementById('creditsPrevBtn').disabled = (pageIdx === 0);
    document.getElementById('creditsNextBtn').disabled = (pageIdx >= CREDITS_PAGES.length - 1);
}
```

---

## 七、多脚本执行顺序（协同范式）

| 步骤 | 脚本 | 功能 | placement |
|------|------|------|-----------|
| 0 | Auto Replace {{user}} | 替换用户名 | [1,2] |
| 1 | 容器包裹 | 包裹正文 | [2] |
| 3-4 | FB注入 | 悬浮球（单窗口） | [2] |
| 5 | 开场白替换 | 首条消息 HTML | [2] |
| 6-9 | 对话气泡 | 气泡格式化 | [2] |
| 10-12 | 角色名高亮 | 角色名上色 | [2] |
| 13-15 | 术语高亮 | 术语上色 | [2] |
| 16-18 | 关键物品高亮 | 物品名上色 | [2] |
| 19-22 | 状态标签隐藏 | 隐藏状态标签 | [2] |
| 23-25 | 关系数值隐藏 | 隐藏数值标记 | [2] |
| 26-30 | 数据块隐藏 | 隐藏数据块 | [2] |
| 31 | CoT折叠 | 折叠推演区 | [2] |
| 32 | 选项按钮 | 可点击选项 | [2] |
| 33 | 地点上色 | 场景名 | [2] |
| 34 | 物品上色 | 物品名 | [2] |
| 35 | 数值上色 | 数值变化 | [2] |
| 36 | 隐藏标签 | event标签 | [2] |
| 37 | NAI画图 | 生图（最后执行） | [2] |

**关键顺序约束**：
1. 开场白注入必须最先执行（替换标记为完整 HTML）
2. 状态标签隐藏必须在高亮脚本之前（先隐藏再高亮，避免冲突）
3. CoT 折叠必须在最后执行（确保 CoT 内容完整后再折叠）
4. 数据块隐藏必须在数据同步脚本之后
5. NAI 画图正则永远最后执行（processRegex 自动 sort，见铁则 14）

---

## 六、剧情总控机（常驻总览 ＋ 令牌分发 ＋ 节奏控制）

长线剧情卡的核心不是「把每一幕都写出来」，而是让模型在**只加载了当前几条**的情况下，依然知道自己在哪、下一步是什么类型。三层各管一件事：

### 1. 常驻总览（进度管理，常驻条目）

在核心规范里放一张**全局节点顺序目录**，只写节点名与阶段类型，不写剧情细节：

```
【第一幕 · 初回轮回】
■ 日常阶段（F 系列）：F01 牢房初醒 → F02 规则公布 → F03 群体分裂 → F04 案发之夜
■ 搜查阶段：F05 现场搜查
■ 审判阶段（T 系列）：T01 → T02 → T03 → T04 破防认罪
■ 处刑阶段（E 系列）：E01
...
【终局线】R13 祭坛 → J05 终极审判（上）→ J06（下）→ GE01 结局
```

它承担的是「AI 只看到被触发的条目、看不到未触发的条目」这个结构性缺陷的补丁：知道有下一节，才不会在某一幕里原地打转。**严禁**把它写成幕名翻译或剧情复述。

### 2. 令牌分发（状态机交接）

每轮末尾用隐藏状态机交接，不要让模型自己编节点：

```
<known_info>
CURRENT: R07
PACE: 慢
NEXT: R08
RETURN: R09
LOCATION: 洋馆中庭
STATUS: 凶案 对峙 嫌疑 暴雨
</known_info>
```

- `NEXT` 只能沿总览表走，禁止跳级（终局线有独立入口限制）。
- `RETURN` 用于日常阶段（DAILY）结束后回到主线。
- 令牌本身由显示正则隐藏，但保留在聊天记录里供下一轮召回。
- 周目跳转优先级最高（死亡回溯），高于命案判定与日常阶段。

### 3. 节奏控制（同一套判定的参数化）

- **节奏档**：快板（推进快）/ 慢板（细水长流）/ 固定两轮（每节点固定 N 轮），三者互斥，**同一时间只允许启用一个**；启用固定两轮时要同时关掉快慢板。
- **常见坑**：两档同时常驻；标着「停用」的条目 `enabled` 仍为 true；徽章式输出义务（本卡机制也挂徽章）把内部调度词当「魔法影响」刷进正文。

---

## 七、智能 BGM（场景类别标签 ＋ 条件播放器）

1. 定一张**场景大类标签表**（日常 daily / 不安 unease / 审判 trial / 凶案 body / 处刑 execution / 余波 post_exec……共 13 个左右），标签是封闭集合，不得自造。
2. 每轮在 CoT 里判定**大类是否切换**：同一大类内换地点、换对话对象不换歌；发生切换只切一格，不要跨级乱跳；拿不准就沿用。
3. 正文末尾单独一行输出 `[[BGM:场景标签]]`，由正则渲染成 iframe 播放器；`<known_info>` 里记一行上一轮标签，供下一轮比对。
4. 播放器、音乐库与 UI 停靠位的互斥关系见 `rph-migration-terms/references/23-audio-mutex-and-ui-docking.md`。
5. 常见坑：每轮都换歌（判定条件写成「场景变了」而不是「大类变了」）；标签表外自造标签；音乐外链带时间戳（应托管到自己的静态站）。

---

## 八、CG 插入（标记 → 正则 → 一次性）

1. 正文在**该场景真的发生时**单独一行输出标记 `【CG名】`，不要描述图片内容、不要复述幅数。
2. 正则把标记渲染成 iframe 卡片：外链图片 ＋ 标题 ＋ `alt` 说明；图片走 CDN 外链，不内嵌 base64。
3. **整局只出一次**：同一个标记重复出现时不再输出（或正则只替换第一次）。
4. 标记表要封闭：本节点未列出的标记一律不许输出，防止模型自造。
5. 常见坑：把 CG 标记当剧情令牌用（两者应分离）；图片链接失效（优先自有 Pages 站）；标记与正文换行粘连导致正则不命中。

---

## 九、独立思维链（自定义标签替代平台原生 CoT）

- 平台会吞掉 `<cot>`（当作原生思考），因此改用自定义标签，例如 `<mnsp>…</mnsp>`。
- 用一条显示正则把 `<mnsp>` 渲染成折叠卡（`<details><summary>…</summary>`），`markdownOnly` 只对玩家生效，发送给模型的是原始标签。
- 全卡术语统一：既说「推演记录」，就不要再混用 CoT 这个词，否则模型可能真的去输出 `<cot>`。
- 常见坑：期望模型输出 `<cot>` 又被平台吞掉；同一份规范里两种叫法并存；把渲染说明（「本块由正则渲染为…」）写进给模型看的条目里，纯属浪费预算。

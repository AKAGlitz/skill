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

# 高级角色卡设计：变量持久化、事件池与世界卡架构

## 概述

本文档整合 RP-Hub 角色卡开发中的高级技术要点，涵盖 UI 变量丢失防护与持久化存储、随机事件池节奏控制、大世界卡整体架构设计、变量构成规范、数组存储与渲染、以及沙箱环境下的交互优化。所有内容基于源码逆向分析与多项目实战验证。

---

## 一、UI 变量丢失问题与持久化存储

### 1.1 变量丢失的根因分析

RP-Hub 的 UI 模板变量状态（`variableState`）存储在 Vue 3 响应式对象中，持久化通过 IndexedDB 异步写入。变量丢失发生在以下场景：

| 场景 | 根因 | 触发条件 |
|------|------|----------|
| 页面刷新后变量回初始值 | `inferInitialUiTemplateState` 从 `initialVariableState` 重建 | IndexedDB 异步写入未完成时刷新 |
| 长对话后变量不更新 | `changeLog` 上限 50 条，旧变更记录被截断 | 对话超过 50 轮且 AI 更新频率高 |
| AI 输出 `<ui_template_updates>` 但变量不变 | 更新块 JSON 解析失败或路径不匹配 | AI 输出格式不规范 |
| 导入角色卡后变量丢失 | `variableState` 未被正确导入，回退到 `initialVariableState` | 导入时 `extensions.rp_hub_ui_templates` 缺失 |

**源码关键路径**（app.js）：

```javascript
// 行 2599-2619: inferInitialUiTemplateState
// 优先用 initialVariableState → 否则取 variableState → 通过 changeLog 反推
// 问题：如果 IndexedDB 异步写入未完成，variableState 为空，回退到 initialVariableState

// 行 3100-3138: applyUiTemplateUpdateListToTemplate
// changeLog 上限 50 条（行 3132），超出后旧记录被 shift 移除
// 反推初始状态时，被移除的早期记录无法提供 from 值
```

### 1.2 Vue 代理直接访问模式

在 iframe sandbox 中，UI 模板的 JavaScript 可以通过 `parent` 链访问 RP-Hub 主应用的 Vue 实例，直接读写 `variableState`：

```javascript
function gyGetVueProxy(){
    var w = window;
    for(var d = 0; d < 8 && w; d++){
        try{
            var app = w.document.querySelector('#app');
            if(app && app.__vue_app__){
                var c = app.__vue_app__._container;
                if(c && c._vnode && c._vnode.component){
                    var p = c._vnode.component.proxy;
                    if(p && (p.currentCharacter || p.characters || p.messages)){
                        return p;
                    }
                }
            }
        }catch(e){}
        if(w === w.parent) break;
        w = w.parent;
    }
    return null;
}

function gyGetVariableState(){
    try{
        var p = gyGetVueProxy();
        if(!p) return null;
        var char = p.currentCharacter || null;
        if(!char && p.characters && p.characters.length > 0){
            char = p.characters[p.currentCharacterIndex || 0];
        }
        if(!char) return null;
        var tpls = char.rp_hub_ui_templates 
                 || char.ui_templates 
                 || char.uiTemplates 
                 || (char.data && char.data.extensions && char.data.extensions.rp_hub_ui_templates) 
                 || [];
        for(var i = 0; i < tpls.length; i++){
            var vs = tpls[i].variableState;
            if(vs && Object.keys(vs).length > 0) return vs;
        }
    }catch(e){}
    return null;
}

function gySetVariableState(newState){
    try{
        var vs = gyGetVariableState();
        if(!vs) return false;
        for(var k in newState){
            if(newState.hasOwnProperty(k) && k.indexOf('__') !== 0){
                vs[k] = newState[k];
            }
        }
        return true;
    }catch(e){ console.error('[gy] setVS error:', e); }
    return false;
}
```

**技术要点**：
- `__vue_app__` 是 Vue 3 挂载在 DOM 元素上的内部属性
- `_container._vnode.component.proxy` 是根组件的代理对象
- 直接修改 `variableState` 的属性会触发 Vue 的响应式更新，UI 自动重渲染
- 跳过以 `__` 开头的元数据键（如 `__saved_at`、`__signature`）

### 1.3 智能自动保存（MutationObserver 方案）

**问题**：原始自动缓存在脚本加载时立即执行，当变量丢失后 DOM 显示初始值，自动缓存会把有效存档覆盖为初始值。

**解决方案**：使用 `MutationObserver` 监听 DOM 变化，延迟保存，并检测初始状态：

```javascript
var GY_INITIAL = {
    'player_name': '道友',
    'current_year': '2024',
    'current_chapter': '卷一·破军鸣',
    'loc': '江城',
    'nearby': '无人',
    'goal': '探索灵气世界'
};

function gyIsInitialState(st){
    if(!st || Object.keys(st).length === 0) return true;
    var matchCount = 0, checkCount = 0;
    for(var k in GY_INITIAL){
        if(GY_INITIAL.hasOwnProperty(k)){
            checkCount++;
            if(st[k] === GY_INITIAL[k]) matchCount++;
        }
    }
    return matchCount === checkCount;
}

function gyStateSignature(st){
    try{
        var keys = Object.keys(st)
            .filter(function(k){ return k.indexOf('__') !== 0; })
            .sort();
        var parts = [];
        for(var i = 0; i < keys.length; i++){
            parts.push(keys[i] + ':' + JSON.stringify(st[keys[i]]));
        }
        return parts.join('|').substring(0, 800);
    }catch(e){ return ''; }
}

var gyLastSignature = '';
var gyAutoSaveTimer = null;

function gySmartAutoSave(){
    if(gyAutoSaveTimer) clearTimeout(gyAutoSaveTimer);
    gyAutoSaveTimer = setTimeout(function(){
        try{
            var st = collectState();
            if(gyIsInitialState(st)) return;
            var sig = gyStateSignature(st);
            if(sig === gyLastSignature) return;
            gyLastSignature = sig;
            st.__auto_saved = new Date().toISOString();
            st.__signature = sig;
            localStorage.setItem('gy_state_cache', JSON.stringify(st));
        }catch(e){}
    }, 2000);
}

try{
    var mo = new MutationObserver(function(){ gySmartAutoSave(); });
    var snapEl = document.querySelector('.gy-snap');
    if(snapEl){
        mo.observe(snapEl, {childList: true, characterData: true, subtree: true});
    }else{
        setTimeout(function(){
            var s2 = document.querySelector('.gy-snap');
            if(s2) mo.observe(s2, {childList: true, characterData: true, subtree: true});
        }, 500);
    }
}catch(e){}
```

### 1.4 沙箱 iframe 导出方案（三层降级）

**问题**：RP-Hub 的 UI 模板运行在 `sandbox="allow-scripts allow-same-origin"` 的 iframe 中，没有 `allow-downloads` 权限，`a.click()` 的下载行为被浏览器静默拦截。

**解决方案**：三层降级导出：

```javascript
window.gyExport = function(){
    try{
        var raw = localStorage.getItem('gy_state_cache');
        var st;
        if(raw){ st = JSON.parse(raw); }else{ st = collectState(); }
        
        var currentSt = collectState();
        if(!gyIsInitialState(currentSt)){
            st = currentSt;
            st.__exported_at = new Date().toISOString();
        }
        raw = JSON.stringify(st, null, 2);
        
        var fileName = '存档_' + new Date().toISOString().slice(0, 10) + '.json';
        var exported = false;
        
        // 第一层：通过父窗口创建 Blob
        try{
            var pw = window.parent;
            if(pw && pw !== window && pw.document && pw.Blob){
                var blob = new pw.Blob([raw], {type: 'application/json'});
                var url = pw.URL.createObjectURL(blob);
                var a = pw.document.createElement('a');
                a.href = url; a.download = fileName; a.style.display = 'none';
                pw.document.body.appendChild(a); a.click();
                setTimeout(function(){
                    try{ pw.document.body.removeChild(a); pw.URL.revokeObjectURL(url); }catch(e){}
                }, 2000);
                exported = true;
            }
        }catch(e){}
        
        // 第二层：当前 iframe 内 Blob 下载
        if(!exported){
            try{
                var blob = new Blob([raw], {type: 'application/json'});
                var url = URL.createObjectURL(blob);
                var a = document.createElement('a');
                a.href = url; a.download = fileName; a.style.display = 'none';
                document.body.appendChild(a); a.click();
                setTimeout(function(){
                    try{ document.body.removeChild(a); URL.revokeObjectURL(url); }catch(e){}
                }, 2000);
                exported = true;
            }catch(e){}
        }
        
        // 第三层：data URI 方式
        if(!exported){
            try{
                var dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(raw);
                var a = document.createElement('a');
                a.href = dataUri; a.download = fileName;
                document.body.appendChild(a); a.click(); document.body.removeChild(a);
                exported = true;
            }catch(e){}
        }
        
        if(!exported){
            console.log('===存档数据===');
            console.log(raw);
        }
    }catch(e){ console.error('[gy] export:', e); }
};
```

### 1.5 变量丢失检测与自动恢复

```javascript
window.gyCheckLoss = function(){
    try{
        var st = collectState();
        var cached = localStorage.getItem('gy_state_cache');
        
        if(gyIsInitialState(st) && cached){
            try{
                var cachedData = JSON.parse(cached);
                if(!gyIsInitialState(cachedData)){
                    gyConfirm(
                        '检测到变量丢失！本地有有效缓存。是否恢复？',
                        function(){
                            var cleanData = {};
                            for(var k in cachedData){
                                if(cachedData.hasOwnProperty(k) && k.indexOf('__') !== 0){
                                    cleanData[k] = cachedData[k];
                                }
                            }
                            var restored = gySetVariableState(cleanData);
                            if(restored) gyToast('恢复成功', 'success');
                            else gyToast('无法直接恢复，请用导入JSON', 'warn');
                        }
                    );
                }
            }catch(e){}
        }
    }catch(e){}
};

setTimeout(function(){ window.gyCheckLoss(); }, 1500);
```

### 1.6 持久化存储层次

| 层级 | 机制 | 容量 | 适用场景 | 访问方式 |
|------|------|------|----------|----------|
| L1 | Vue variableState（内存） | 无限 | 运行时变量 | `gyGetVariableState()` |
| L2 | localStorage（iframe内） | ~5MB | UI 面板本地缓存 | `localStorage.getItem/setItem` |
| L3 | IndexedDB（主应用） | 大容量 | RP-Hub 角色卡持久化 | Vue 代理间接访问 |
| L4 | JSON 文件导出 | 无限 | 跨设备迁移/备份 | Blob 下载 |

**存储最佳实践**：
- L2 存储完整变量快照（含 `__saved_at` 时间戳和 `__signature` 签名）
- 保存前检测初始状态，避免覆盖有效数据
- 恢复时优先直接修改 L1（Vue variableState），触发响应式更新
- L4 导出时优先使用实时 L1 数据，而非 L2 缓存

---

## 二、内联通知系统（替代 alert/confirm）

### 2.1 为什么不能用 alert/confirm

| 问题 | 影响 |
|------|------|
| `alert()` 阻塞 iframe 事件循环 | AI 流式输出期间可能卡死 |
| `confirm()` 同步阻塞 | 打断用户交互流程 |
| 沙箱 iframe 可能拦截弹窗 | 静默失败，用户无感知 |
| 弹窗打断沉浸感 | 破坏角色扮演体验 |

### 2.2 Toast 通知系统

```css
/* ⚠️ 语义色不预设具体色值——info/success/warn/error 的**含义**是关键，色值从本卡配色基调取（此处变量占位） */
.gy-toast-wrap{
    position:fixed; top:12px; left:50%; transform:translateX(-50%);
    z-index:99998; display:flex; flex-direction:column; gap:6px;
    pointer-events:none; max-width:90vw;
}
.gy-toast{
    padding:8px 16px; border-radius:4px;
    font-size:clamp(10px,1.4vw,13px); font-weight:700;
    box-shadow:var(--toast-shadow); /* 语义是关键，色值从本卡自己的视觉基调取，不要照抄示例色 */
    opacity:0; transform:translateY(-10px);
    transition:all .3s ease; pointer-events:auto;
    max-width:280px; text-align:center; line-height:1.5;
    white-space:pre-line;
}
.gy-toast.show{ opacity:1; transform:translateY(0); }
.gy-toast.info{ background:var(--toast-info-bg); color:var(--toast-info-fg); border:1px solid var(--toast-info-fg); }
.gy-toast.success{ background:var(--toast-ok-bg); color:var(--toast-ok-fg); border:1px solid var(--toast-ok-fg); }
.gy-toast.warn{ background:var(--toast-warn-bg); color:var(--toast-warn-fg); border:1px solid var(--toast-warn-fg); }
.gy-toast.error{ background:var(--toast-err-bg); color:var(--toast-err-fg); border:1px solid var(--toast-err-fg); }
```

```javascript
window.gyToast = function(msg, type){
    type = type || 'info';
    var wrap = document.getElementById('gyToastWrap');
    if(!wrap){
        wrap = document.createElement('div');
        wrap.id = 'gyToastWrap';
        wrap.className = 'gy-toast-wrap';
        document.body.appendChild(wrap);
    }
    var t = document.createElement('div');
    t.className = 'gy-toast ' + type;
    t.textContent = msg;
    wrap.appendChild(t);
    requestAnimationFrame(function(){ t.classList.add('show'); });
    setTimeout(function(){
        t.classList.remove('show');
        setTimeout(function(){
            if(t.parentNode) t.parentNode.removeChild(t);
        }, 300);
    }, 3000);
    if(wrap.children.length > 5){
        var first = wrap.firstChild;
        if(first) wrap.removeChild(first);
    }
};
```

### 2.3 异步确认框

```javascript
window.gyConfirm = function(msg, onOk, onCancel){
    var overlay = document.getElementById('gyConfirmOverlay');
    if(!overlay){
        overlay = document.createElement('div');
        overlay.id = 'gyConfirmOverlay';
        overlay.className = 'gy-confirm-overlay';
        overlay.innerHTML = '<div class="gy-confirm-box">' +
            '<div class="gy-confirm-msg" id="gyConfirmMsg"></div>' +
            '<div class="gy-confirm-actions">' +
            '<div class="gy-confirm-btn cancel" id="gyConfirmCancel">取消</div>' +
            '<div class="gy-confirm-btn ok" id="gyConfirmOk">确认</div>' +
            '</div></div>';
        document.body.appendChild(overlay);
    }
    var msgEl = overlay.querySelector('#gyConfirmMsg');
    var okBtn = overlay.querySelector('#gyConfirmOk');
    var cancelBtn = overlay.querySelector('#gyConfirmCancel');
    msgEl.textContent = msg;
    overlay.classList.add('on');
    
    var okHandler = function(){
        overlay.classList.remove('on');
        cleanup();
        if(onOk) onOk();
    };
    var cancelHandler = function(){
        overlay.classList.remove('on');
        cleanup();
        if(onCancel) onCancel();
    };
    function cleanup(){
        okBtn.removeEventListener('click', okHandler);
        cancelBtn.removeEventListener('click', cancelHandler);
    }
    overlay.onclick = function(e){
        if(e.target === overlay) cancelHandler();
    };
    okBtn.addEventListener('click', okHandler);
    cancelBtn.addEventListener('click', cancelHandler);
};
```

**使用注意**：`gyConfirm` 是异步回调式的，不能像 `confirm()` 那样用 `if(!confirm(...))` 同步判断。需要将后续逻辑放入 `onOk` 回调中。

---

## 三、随机事件池与节奏控制

### 3.1 事件池数据结构

```javascript
{
    "event_pool": [
        {
            "id": "ev_001",
            "name": "灵气潮汐波动",
            "type": "ambient",
            "weight": 30,
            "cooldown": 5,
            "last_triggered": 0,
            "condition": "turn >= 3 && qi_tide_level > 0",
            "min_chapter": 1,
            "max_chapter": 3,
            "priority": "low"
        }
    ],
    "event_rhythm": {
        "current_density": "normal",
        "events_this_chapter": 0,
        "target_events_per_chapter": 3,
        "last_event_turn": 0,
        "min_gap_turns": 2,
        "max_gap_turns": 6
    }
}
```

**事件类型**：
- `ambient`（氛围）：环境描写、天气变化、背景事件，不直接影响剧情
- `encounter`（遭遇）：NPC相遇、怪物出现、突发事件
- `discovery`（发现）：找到物品、解锁区域、获得情报
- `crisis`（危机）：战斗、陷阱、紧急状况，只在紧凑密度下触发

### 3.2 节奏控制机制

通过 `event_rhythm.current_density` 控制事件触发频率：

| 密度 | 触发间隔 | 优先事件类型 | 适用场景 |
|------|----------|-------------|----------|
| sparse（疏松） | 5-6回合 | ambient | 章节铺垫/收尾 |
| normal（正常） | 3-4回合 | ambient + encounter | 章节发展 |
| compact（紧凑） | 1-2回合 | encounter + discovery + crisis | 章节高潮 |

**密度切换逻辑**（AI 根据剧情阶段自动切换）：
```
章节开始 → sparse（铺垫）
章节中段 → normal（发展）
章节高潮 → compact（冲突密集）
章节结尾 → sparse（收尾）
```

**强制触发规则**：如果距上次事件超过 `max_gap_turns` 回合，本回合必须触发一个事件。

### 3.3 事件触发变量更新协议

AI 触发事件时通过 `<ui_template_updates>` 更新事件状态：

```json
{
    "updates": [{
        "id": "模板ID",
        "variables": {
            "event_rhythm.last_event_turn": "当前回合数",
            "event_rhythm.events_this_chapter": "已触发数+1",
            "event_pool.0.last_triggered": "当前回合数",
            "current_event": "灵气潮汐波动",
            "event_desc": "周围的灵气突然剧烈波动..."
        },
        "reason": "触发氛围事件：灵气潮汐波动"
    }]
}
```

### 3.4 世界书中事件池指令设计

```json
{
    "name": "事件系统指令",
    "content": "## 随机事件系统\n\n### 事件池\n{{#each event_pool as ev}}\n- {{ev.name}} (类型:{{ev.type}} 权重:{{ev.weight}} 冷却:{{ev.cooldown}}回合)\n{{/each}}\n\n### 当前节奏\n密度: {{event_rhythm.current_density}}\n本章已触发: {{event_rhythm.events_this_chapter}}/{{event_rhythm.target_events_per_chapter}}\n\n### 触发规则\n1. 检查冷却: turn - ev.last_triggered >= ev.cooldown\n2. 检查条件: ev.condition 满足\n3. 检查章节范围: min_chapter <= current_chapter_num <= max_chapter\n4. 按权重随机选择\n5. 超过max_gap_turns未触发则强制触发",
    "constant": true,
    "position": "before_char",
    "order": 80
}
```

---

## 四、大世界卡整体架构设计

### 4.1 架构组成

```
大世界卡
├── 角色设定 (description / personality / scenario)
├── 世界书系统 (worldInfo / character_book)
│   ├── 世界观总纲 (constant, system_top)
│   ├── 样式规范 (constant, after_char)
│   ├── 地图/区域信息 (keyword触发)
│   ├── NPC图鉴 (keyword触发)
│   ├── 物品图鉴 (keyword触发)
│   ├── 阶段跳转链 (at_depth, ST_前缀)
│   ├── 事件池指令 (constant, before_char)
│   └── 格式约束 (constant, after_char)
├── UI模板系统 (rp_hub_ui_templates)
│   ├── htmlTemplate (状态面板HTML)
│   ├── variableState (运行时变量)
│   ├── variableSchema (变量定义)
│   └── initialVariableState (初始值)
├── 正则脚本集 (regexScripts)
│   ├── 容器脚本 (包裹AI输出)
│   ├── 高亮脚本 (关键词着色)
│   ├── 选项脚本 (行动按钮)
│   ├── 变量隐藏脚本 (清理模板标签)
│   └── 画图脚本 (NAI生图)
├── CoT思维链协议 (mes_example中的思维模板)
└── 开场白 (first_mes / alternate_greetings)
```

### 4.2 变量构成规范

大世界卡的变量应分为以下层次：

```javascript
{
    // === 核心状态层 ===
    "turn": 0,
    "day": 1,
    "phase": "S01",
    "current_chapter": "卷一·破军鸣",
    "current_chapter_num": 1,
    
    // === 玩家属性层 ===
    "player_name": "道友",
    "cultivation_realm": "练气一层",
    "player_talent": "灵脉慧眼",
    "player_talent_desc": "可洞察灵气流动...",
    "player_spirit_root": "木灵根",
    "stats": {
        "hp": 100, "maxHp": 100,
        "mp": 50, "maxMp": 50,
        "ps": 0, "ts": 0, "wld": 0
    },
    
    // === 世界状态层 ===
    "loc": "江城",
    "nearby": "无人",
    "qi_tide_level": 2,
    "void_threat_level": 1,
    "tech_stage": "前文明遗迹",
    "faction_standing": "中立",
    
    // === 道途系统层 ===
    "dao_1_name": "剑道", "dao_1_realm": "入门",
    "dao_1_realm_code": "1", "dao_1_progress": 15, "dao_1_exist": "true",
    
    // === 物品系统层（数组） ===
    "inventory": [
        {"name": "灵石", "icon": "💎", "count": 3, "desc": "修炼用灵石",
         "rarity": "玄", "rarity_color": "var(--item-rarity-color)", "usable": "true",   /* ← 语义变量占位；色值从本卡自己的视觉基调取，不要照抄示例色 */
         "viewable": "false", "exist": "true"}
    ],
    
    // === NPC系统层（数组） ===
    "npcs": [
        {"name": "李向阳", "role": "师兄", "appearance": "白衣青年",
         "desc": "剑道天才，性格冷淡..."}
    ],
    
    // === 事件系统层 ===
    "event_pool": [...],
    "event_rhythm": {...},
    "current_event": "",
    "event_desc": "",
    
    // === 行动系统层 ===
    "action_1_text": "前往集市", "action_1_desc": "探索市井消息",
    "action_2_text": "闭关修炼", "action_2_desc": "提升修为",
    "action_3_text": "寻找机缘", "action_3_desc": "探索附近",
    "action_4_text": "与NPC交谈", "action_4_desc": "获取情报",
    
    // === 隐藏指令层（不放入htmlTemplate） ===
    "gen_length_rule": "正文800-1200字，CoT300-500字",
    "format_rule": "严格按输出格式规范执行",
    
    // === UI辅助层 ===
    "inv_page": 1,
    "hero_avatar": "",
    "goal": "探索灵气世界"
}
```

### 4.3 变量分层原则

| 层级 | 变量类型 | 放入htmlTemplate | 放入variableSchema | 说明 |
|------|----------|:-:|:-:|------|
| 核心状态 | turn/day/phase/chapter | 是 | 是 | 每轮必更新 |
| 玩家属性 | name/realm/talent/stats | 是 | 是 | 变化时更新 |
| 世界状态 | loc/nearby/qi_tide | 是 | 是 | 场景变化时更新 |
| 道途系统 | dao_N_* | 是 | 是 | 修炼相关更新 |
| 物品系统 | inventory[] | 是(each循环) | 是 | 获得/失去/使用时更新 |
| NPC系统 | npcs[] | 是(each循环) | 是 | 遇到新NPC时更新 |
| 事件系统 | event_pool/rhythm | 否(隐藏) | 是 | AI内部使用 |
| 行动系统 | action_N_* | 是 | 是 | AI每轮生成新选项 |
| 隐藏指令 | gen_length_rule | 否 | 是 | 每轮自动注入AI上下文 |
| UI辅助 | inv_page/avatar | 是 | 是 | UI交互状态 |

### 4.4 世界书必备条目

| 条目名 | position | constant | 作用 |
|--------|----------|:-:|------|
| 样式规范 | after_char | 是 | 输出格式约束（字数/段落/视角/禁止事项） |
| 世界观总纲 | system_top | 是 | 世界设定（≥1000字，地理/历史/势力/修炼体系） |
| 角色设定 | before_char | 是 | 主角设定（背景/天赋/性格/动机） |
| 事件系统指令 | before_char | 是 | 事件池规则（事件列表/触发条件/节奏控制） |
| 变量更新指令 | before_char | 是 | UI更新规则（必须输出ui_template_updates块） |
| 地图信息 | keyword | 否 | 场景描述（各区域关键词触发） |
| NPC图鉴 | keyword | 否 | NPC详情（NPC名字关键词触发） |
| 阶段跳转 | at_depth | 否 | 剧情推进（ST_前缀防碰撞，倒计数触发） |
| 格式约束 | after_char | 是 | 格式兜底（禁止变量名出现在正文） |

### 4.5 阶段跳转链设计

```
ST_01_INTRO (depth=3) → ST_02_FIRST_ENCOUNTER (depth=8) → ST_03_CONFLICT (depth=15)
```

**设计要点**：
- 每个阶段条目设置 `depth` 值，表示在多少轮对话后触发
- 使用 `ST_` 前缀避免子串碰撞
- 阶段条目中包含变量更新指令
- `safeTargetLimit` 保护破限多轮预设不被 at_depth 插入破坏

---

## 五、数组存储与渲染

### 5.1 数组在 variableState 中的存储

```javascript
{
    "inventory": [
        {"name": "灵石", "icon": "💎", "count": 3, "rarity": "玄"},
        {"name": "剑", "icon": "⚔️", "count": 1, "rarity": "地"}
    ],
    "npcs": [
        {"name": "李向阳", "role": "师兄"}
    ]
}
```

### 5.2 htmlTemplate 中的数组渲染

```html
<div class="gy-inv">
{{#each inventory as item}}
<div class="gy-slot e-{{item.exist}}" onclick="gyShowItemInfo({{@number}})">
    <div class="gy-slot-i">{{item.icon}}</div>
    <div class="gy-slot-n">{{item.name}}</div>
</div>
{{/each}}
</div>
```

**循环变量**：
- `{{@number}}` — 1-based 序号
- `{{@index}}` — 0-based 索引
- `{{@first}}` / `{{@last}}` — 是否首/末元素
- `{{item.name}}` — 别名访问数组元素属性

### 5.3 隐藏快照区（data-k 映射）

```html
<div class="gy-snap" style="display:none">
{{#each inventory as item}}
<i data-k="item_{{@number}}_name">{{item.name}}</i>
<i data-k="item_{{@number}}_icon">{{item.icon}}</i>
<i data-k="item_{{@number}}_desc">{{item.desc}}</i>
<i data-k="item_{{@number}}_count">{{item.count}}</i>
<i data-k="item_{{@number}}_usable">{{item.usable}}</i>
<i data-k="item_{{@number}}_exist">{{item.exist}}</i>
<i data-k="item_{{@number}}_rarity">{{item.rarity}}</i>
<i data-k="item_{{@number}}_rarity_color">{{item.rarity_color}}</i>
{{/each}}
{{#each npcs as npc}}
<i data-k="npc_{{@number}}_name">{{npc.name}}</i>
<i data-k="npc_{{@number}}_role">{{npc.role}}</i>
<i data-k="npc_{{@number}}_appearance">{{npc.appearance}}</i>
<i data-k="npc_{{@number}}_desc">{{npc.desc}}</i>
{{/each}}
</div>
```

```javascript
function collectState(){
    var s = {};
    var snaps = document.querySelectorAll('.gy-snap [data-k]');
    snaps.forEach(function(el){
        s[el.getAttribute('data-k')] = el.textContent;
    });
    return s;
}
```

### 5.4 数组更新协议

AI 通过路径语法更新数组元素：

```json
{
    "updates": [{
        "id": "模板ID",
        "variables": {
            "inventory.0.count": "2",
            "inventory.2.name": "新物品",
            "inventory.2.icon": "📜",
            "inventory.2.exist": "true",
            "npcs.3.name": "新NPC",
            "npcs.3.role": "商人"
        }
    }]
}
```

**路径语法**（`setUiTemplateValue`）：
- `inventory.0.name` — 修改数组元素属性
- `inventory.0` — 整体替换数组元素
- `inventory` — 整体替换数组

### 5.5 数组与 variableSchema

```json
{
    "inventory": {
        "type": "array",
        "description": "玩家背包物品列表",
        "maxItems": 12,
        "items": {
            "name": {"type": "string", "description": "物品名称"},
            "icon": {"type": "string", "description": "物品图标emoji"},
            "count": {"type": "number", "description": "数量"},
            "desc": {"type": "string", "description": "物品描述"},
            "rarity": {"type": "string", "description": "品级：天/地/玄/黄"},
            "rarity_color": {"type": "string", "description": "品级语义色变量；色值从本卡自己的视觉基调取，不要照抄示例色"},
            "usable": {"type": "string", "description": "是否可使用 true/false"},
            "exist": {"type": "string", "description": "是否存在 true/false"}
        }
    }
}
```

---

## 六、UI 设计时的世界书配合

### 6.1 世界书为 UI 服务的原则

1. **每个 UI 变量都有世界书约束**：世界书中定义变量的含义、取值范围、更新时机
2. **物品字段三层协同**：世界书核心约束 + variableSchema 定义 + variableState 初始值
3. **隐藏变量不放入 htmlTemplate**：如 `gen_length_rule` 只在 variableState/Schema 中定义
4. **正文与变量完全分离**：正文中禁止出现变量名，所有变量通过 `<ui_template_updates>` 更新

### 6.2 世界书中的变量更新指令模板

```markdown
## UI变量更新规则

你必须在每次回复的末尾输出 <ui_template_updates> 块来更新所有变化的变量。

### 必须更新的变量
1. turn: 每轮 +1
2. current_event: 如果触发了事件，更新事件名称和描述
3. stats: 如果发生了战斗/修炼，更新 hp/mp/ps/ts/wld
4. inventory: 如果获得/失去/使用了物品，更新对应字段
5. action_1~4_text/desc: 每轮生成4个新的行动选项
6. loc/nearby: 如果场景变化，更新位置和附近NPC

### 更新格式
<ui_template_updates>
单模板：{"变量路径":"新值"} ／ 多模板：[{"id":"模板id","variables":{"变量路径":"新值"}}]  ← ★单模板必须裸对象，禁止 updates 包装与 reason
</ui_template_updates>

### 注意事项
- 没有变化的变量不要更新
- 数组元素使用索引路径：inventory.0.count
- exist 字段控制显示：true显示，false隐藏
```

### 6.3 格式规范条目设计

```json
{
    "name": "样式规范",
    "content": "## 输出格式规范\n\n### 正文\n- 800-1200字\n- 第三人称叙述\n- 段落间空行\n- 禁止出现变量名\n\n### CoT思维链\n- 300-500字\n- 分析当前局势\n- 决定事件触发\n- 规划变量更新\n\n### UI更新块\n- 必须输出 <ui_template_updates> 块\n- 只更新变化的变量\n\n### 行动选项\n- 生成4个行动选项\n- 每个选项包含名称和描述",
    "constant": true,
    "position": "after_char",
    "order": 100
}
```

---

## 七、其他技术要点

### 7.1 沙箱 iframe 下载限制

| 方法 | 是否可用 | 原因 |
|------|:-:|------|
| `a.click()` + `download` | 否 | 缺少 `allow-downloads` 权限 |
| `window.parent` Blob + `a.click()` | 是 | 父窗口不受沙箱限制 |
| `data:` URI + `a.click()` | 是 | 数据 URI 不触发下载权限检查 |
| `window.open()` + `document.write()` | 否 | 弹窗被拦截 |

### 7.2 跨 iframe Vue 访问安全边界

- `window.parent` 访问需要 `allow-same-origin` 权限
- 跨域时 `window.parent.document` 会抛出 SecurityError
- 使用 `try-catch` 包裹所有跨窗口访问
- 最多向上遍历 8 层，避免无限循环

### 7.3 MutationObserver 监听变量变化

- 监听 `childList`（子元素增删）和 `characterData`（文本变化）
- 设置 `subtree: true` 监听所有后代节点
- 配合防抖避免频繁触发
- DOM 可能尚未渲染时需要延迟重试

### 7.4 物品系统九字段标准

| 字段 | 类型 | 说明 |
|------|------|------|
| name | string | 物品名称 |
| icon | string | 图标（emoji或图片URL） |
| count | number | 数量 |
| desc | string | 描述 |
| rarity | string | 品级（天/地/玄/黄） |
| rarity_color | string | 品级语义色变量；色值从本卡自己的视觉基调取，不要照抄示例色 |
| usable | string | 是否可使用（true/false） |
| viewable | string | 是否可查看详情（true/false） |
| exist | string | 是否存在（true/false，控制显示） |

### 7.5 NPC 信息四字段标准

| 字段 | 类型 | 说明 |
|------|------|------|
| name | string | NPC姓名 |
| role | string | 身份/关系 |
| appearance | string | 外貌描述 |
| desc | string | 详细信息（背景/性格/能力） |

### 7.6 背包分页系统

当物品数量超过单页显示上限时使用分页，每页4格，最多3页（12格）：

```javascript
window.gyInvCurPage = 1;
window.gyInvPage = function(pageNum){
    pageNum = parseInt(pageNum, 10);
    if(isNaN(pageNum) || pageNum < 1) pageNum = 1;
    if(pageNum > 3) pageNum = 3;
    window.gyInvCurPage = pageNum;
    var pages = document.querySelectorAll('.gy-inv-page');
    for(var i = 0; i < pages.length; i++){
        if((i + 1) === pageNum) pages[i].classList.add('on');
        else pages[i].classList.remove('on');
    }
};
```

### 7.7 头像获取策略

采用多级回退：
1. 优先读取 `variableState.hero_avatar`（data URI）
2. 向上遍历查找 RP-Hub 用户头像（`p.user.avatar`）
3. 使用默认头像

### 7.8 行动队列系统

允许玩家将多个物品使用组合成一个行动序列：

```javascript
window.gyItemQueue = window.gyItemQueue || [];

window.gySendAction = function(actionText){
    var prefix = '';
    if(gyItemQueue.length > 0){
        prefix = gyItemQueue.map(function(q){ return q.text; }).join(' ');
        gyItemQueue = [];
        gyRenderQueue();
    }
    var msg = prefix ? prefix + ' ' + actionText : actionText;
    var ts = typeof triggerSlash === 'function' ? triggerSlash : (window.parent && window.parent.triggerSlash);
    if(ts){ ts('/send ' + msg); }
};
```

---

## 八、设计检查清单

### UI 变量持久化检查

- [ ] 智能自动保存（MutationObserver + 防抖 + 初始状态检测）
- [ ] 导出功能三层降级（父窗口Blob → 自身Blob → data URI）
- [ ] 导入功能优先直接修改 Vue variableState
- [ ] 变量丢失检测与自动恢复提示
- [ ] "检测恢复"按钮供用户手动触发
- [ ] 所有 alert() 替换为 Toast 通知
- [ ] 所有 confirm() 替换为异步确认框
- [ ] localStorage 缓存包含时间戳和签名

### 变量构成检查

- [ ] 核心状态变量（turn/day/phase/chapter）完备
- [ ] 玩家属性变量（name/realm/talent/stats）完备
- [ ] 世界状态变量（loc/nearby/qi_tide等）完备
- [ ] 物品系统使用数组 + 九字段标准
- [ ] NPC系统使用数组 + 四字段标准
- [ ] 事件系统变量定义（event_pool/event_rhythm）
- [ ] 行动选项变量有4组（action_N_text/desc）
- [ ] 隐藏指令变量未放入 htmlTemplate
- [ ] variableSchema 定义所有变量的类型和描述

### 世界书配合检查

- [ ] 样式规范条目（constant, after_char）存在
- [ ] 世界观总纲（≥1000字）存在
- [ ] 角色设定条目详细
- [ ] 变量更新指令清晰定义更新规则
- [ ] 事件系统指令定义触发条件和节奏控制
- [ ] 阶段跳转链使用 ST_ 前缀
- [ ] 格式约束条目禁止正文出现变量名



## 世界书生成与批量作业铁律 (Iron Law WB-1)

在生成或重构世界书（Character Book）条目时，必须严格执行**分流裁定与反敷衍准则**：

### 1. 任务性质前置裁定（批量通用 vs 个性定制）
在动笔或编写脚本前，必须先分析待生成内容的本质：
- **批量通用型（规则/图谱/常量类）**：如果属于同一体系、共享上下文或规则型内容（如：战力等级表、元素反应矩阵、通用世界观常识），**优先合并为一个结构严密的总条目**，避免拆碎成几十个浅薄词条浪费检索开销。
- **个性定制型（角色核心/好感度差分/专属战法类）**：如果涉及不同独立角色的性格深度、行为动线、专属台词与好感度阶梯，**绝对禁止使用任何通用模板、抽象套话或批处理脚本机械拼接**！每一个角色都必须结合其生平经历、专属动作与独特心理层进行一对一深度创作。

### 2. 严禁模板化敷衍（反套话红线）
以下行为直接判定为废品并严厉禁止：
- 严禁在数十个角色条目末尾复制粘贴相同的抽象三句式（如“以原有经历为依据.../受到压力时强化防御...”）。
- 严禁使用毫无区分度的通用好感度模板（如“陌生：以正式称呼相待 / 挚友：偶尔直呼其名”），必须写出专属于该角色的具象化举动（如：特定邀约、专属秘密、称谓变化、破防瞬间与信物托付）。

### 3. 生成后必须闭环自检并向用户报告
每次完成世界书批量生成或重构后，Agent 必须执行自检并在最终回复中主动报告：
1. **生成方式说明**：明确汇报本次是采用了「聚合总条目」还是「逐个个性化深度定制」。
2. **去模板化自检结论**：确认无任何机械复制套话残留，确认无游戏元数据/代码黑话残留。
3. **关键细节抽样展示**：主动抽样展示 2~3 个最具代表性的角色具体内容与差分表现。

# 开场白组件 · 金丝雀模板 + 扣扣轮换参考

## 文件

| 文件 | 内容 |
|---|---|
| `canary_opening_v6152.html` | 《笼中金丝雀》v6.152 开场白原文，327,478 字符（正则 `开场白展开` 的 replacement） |
| `magia_opening_v212.html` | 《魔法少女的扣扣审判》v2.12 开场白原文，266,940 字符 |
| `carousel_reference.js` | 从扣扣抽出的名册轮换函数（原样 + 注释） |
| `carousel_reference.css` | 对应样式（30 条规则） |

两份 HTML 都是成品，不是骨架。用时先删到只剩你要的部分，不要整份复制。

## 金丝雀开场白的结构

- **6 组开场**：薇拉 / 沈砚 / 温书 / 江棠 / 陆缇 / 自捏角色。
- **18 段 × 70 页**：每段 `a01/b01/k01` 这样的编号，每页是文本，部分页带 CG。
- **音乐**：12 类 143 首，`BGM_MAP` 做类别映射，`bgmWatch()` 轮询父级消息。
- **决斗卡位**：`REST` 数组（五名主角）+ `AV` 头像映射 + 横向名册，选中卡放大、两侧缩小。
- **自拟角色表单**：名字、身份、外观、性格、背景、魔法、补充。
- **发送**：`cnSend` → `findSend` → `triggerSlash('/send …')`，找不到宿主时走剪贴板。

## 资源清单（用之前必须换）

金丝雀开场白里有 149 个唯一 URL：

| 类型 | 现在指向 | 数量 |
|---|---|---|
| 人物立绘 / 头像 | `maid-assets.pages.dev/canary/*.webp` | 24 处引用 |
| CG / 其他图片 | `i.ibb.co/*.webp`、`*.jpg` | 若干 |
| 背景音乐 | `music-gateway.pages.dev/canary/*.mp3` | 286 处引用（含重复） |

替换方式：

1. 把素材传到自己的 Pages 项目，文件名用 ASCII。
2. 改脚本里的前缀常量（`AV`、`CG`、`BGM_MAP` 各自的基址）。
3. 曲库标签必须和 `BGM_MAP` 的键逐字一致，否则静默不放音。
4. 不要把带时间戳的接口地址写进卡里。

## 选人头像轮换：金丝雀 vs 扣扣

这里说的是选角色时那一排可左右旋的头像，不是正文换页。

**金丝雀**：

- `galInit()` 建 `.gcard`，`galSel()` 手动算 `offsetLeft`，`scrollTo({behavior:'smooth'})`。
- 类名只有 `selected` / `slot-side` 两级。
- `#frame .gal-scroll` 把 `scroll-snap-type` 覆盖成 `none !important`，所以滚完不对齐。
- 末尾 `.galend` 是固定 `clamp(20px,8vw,60px)`，最后一张卡永远居不了中。
- 有拖拽处理（`dragging` / `endDrag`），但没有 snap 收束。

**扣扣**：

- `renderGalleryWindow()` 一次性渲染全部卡片 + 前后 spacer。
- `_adjustGallerySpacers()` 按容器宽算 spacer，保证首尾也能居中。
- `_updateCardClasses()` 只做类名切换：`selected` / `slot-side` / `slot-far` / `slot-edge`，同时收掉非选中卡的 3D 翻转。
- `_scrollToCard(index, smooth)` 用 `scrollTo`，瞬时跳转时先加 `no-snap` 再移除。
- `selectGalleryCard()` 先停 intro 音轨，再播翻页音，再更新类与滚动。
- 卡片本身是 `.flip-card`，`rotateY(180deg)` 做正反面。

**为什么扣扣更顺**：轮换是局部的（卡片位移 + 缩放 + 3D 翻转），有 snap 对齐、有音频反馈、首尾有 spacer 居中、不依赖外部全局；金丝雀的换页是整屏淡入淡出，视觉上像换了一张幻灯片。

## 把扣扣的轮换移植进金丝雀

1. 保留金丝雀的 `CG` / `REST` / `AV` 数据，删掉 `#gal` 的旧渲染。
2. 用 `galleryScroll` 容器替换，卡片改成 `.gallery-card[data-index] > .flip-card > .card-front/.card-back`。
3. 引入 `carousel_reference.js` 的 `renderGalleryWindow / _adjustGallerySpacers / _updateCardClasses / _scrollToCard / selectGalleryCard`。
   - 保留金丝雀原有的拖拽监听（`dragging` / `endDrag`），只在拖拽期间切 `no-snap`，松手后恢复 `scroll-snap-type: x mandatory` 与居中对齐。
   - 把 `.galend` 固定宽度换成 `_adjustGallerySpacers()` 的动态 spacer，首尾才都能居中。
4. `AudioManager` 调用可删；若保留，先确认金丝雀的音频管理器有同名方法，没有就包一层空函数。
5. 把 `cnFadeSwap` 只留给场景级切换（选角 → 序章），名册内部不再触发整屏淡入淡出。
6. 加 `prefers-reduced-motion` 分支，动效降级为直接滚动。

## 决斗卡位怎么改

- 人数：改 `REST` 数组；CSS 的 `clamp(118px,30vw,148px)` 按需要调；spacer 会自动居中。
- 排位：`slot-side` 是两侧，`selected` 是当前；要更远的层次就加 `slot-far` / `slot-edge` 并补对应缩放。
- 卡背面：`.flip-card` 翻面，正面立绘、背面信息；非选中卡翻面会被 `_updateCardClasses` 收起。
- 立绘懒加载：先写 `data-bgimg`，进入视口再赋 `background-image`（扣扣的做法）。

## 音乐组件

- 开场白里的 intro 通道和正文 BGM 是两条线：进入游戏要停 intro，不要停正文。
- 同类场景不重抽、不重置进度；共享宿主 Audio。
- 曲库与标签目录一致，标签错了就是静默失败，没有报错。
- 完整的正文 BGM 组件见 `components/music/`。

## UI 参考：提瓦特纪行

提瓦特纪行 v4.44 的 UI 是 315,408 字符、64 个变量，太重，不适合整份复制。值得借的是它的信息架构：

- 信息域三分：主角状态 / 他人关系 / 建议行动。
- 每页有 2–4 字的区段标题，右侧一行注脚。
- 层级靠结构（标题、分隔、缩进），不靠字号。
- 视觉预算先定数量再取色：主色 1–2、辅助 1、警示 1、特效 1、切角 1、线条 1、纹理 1、字号 3 级。

如果要借鉴它的具体样式，从 `制作文件夹/提瓦特纪行_制作` 的源码里取对应片段，不要整份搬运。

## 资源替换要点（实卡验证）

在这张模板改成校园篇时，踩到并修好的几条，下一张卡直接照着做：

1. **一人两套立绘**：`profile` 是卡面正面（闭眼的少女），`witch` 是卡背与过场的魔女化（睁眼）。两套必须成对登记，不能只换一套。
2. **卡背必须有人影**：原模板的卡背只有文字（`BACKS`），改完会得到一张纯白的背面。正确做法是建 `WITCH` 映射，卡背用 `background-image` 上 witch 立绘，文字压一条半透明底条。
3. **过场 CG 不能复用正面图**：模板里 `igbg` 的取值是 `(seg&&seg.img)||AV[curRole]`，没有 CG 时直接退回正面图，于是过场和开场白是同一张。改成 `(seg&&seg.img)||WITCH[curRole]||AV[curRole]`，并且记住：CG 本该是第三种素材，没有就宁可不用，不要假装有。
4. **资源清单按 role → {profile, witch, cg?} 记**，不要只记一个头像字段。
5. **替换后必须验收**：十三张直链全部写入、旧素材域名清零、卡背引用 `WITCH`、过场不回退正面图、脚本语法通过。验收脚本见 `opening_lab/verify_opening_conversion.py`。

## 改造检查清单

- [ ] 资源前缀换成自己的托管，音频文件名 ASCII。
- [ ] 标签目录与曲库键逐字一致。
- [ ] 名册轮换用扣扣实现，整屏淡入淡出只留给场景切换。
- [ ] 首元素有 `data-wpp-reset-guard`，全文件无 `vh/dvh/svh`。
- [ ] 发送只发一次，失败有剪贴板兜底。
- [ ] 新会话里验证，不用旧消息缓存。
- [ ] 真机看过 320 / 390 宽。

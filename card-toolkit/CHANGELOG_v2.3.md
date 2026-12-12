# CHANGELOG v2.3

日期：2026-11-12

## 新增

### `bundle/rphub-card-flow/`（v0.8.0，来自 qq1049323397/rphub-card-flow，MIT）

本包此前 33 个专项全部是**规范型**（Markdown 清单，靠 AI 自觉对照）。
这一份是第一个**可执行闸门型**专项，补齐「一键出卡每一步有质检环节」缺的硬判定。

**4 个脚本**（`scripts/`）：

| 脚本 | 作用 |
|---|---|
| `skeleton.mjs` | 从**这张卡自己**读出 order 分段、每段类别、小节骨架、字数分位。不预设模板。 |
| `gate.mjs` | 过闸门，**exit 0 / exit 1**。两项硬失败：字面 key 死键率、裸名保底。 |
| `key-audit.mjs` | 关键词可达性 A/B/S/C/D 五档；`--list-bare` 列出缺裸名的条目。 |
| `regex-doctor.mjs` | 正则 UI 体检，空容器/正文外壳守卫。 |

**方法论增量**（本地原有专项没有的）：

1. **裸名保底**（铁律）——非常驻条目的 keys 必须包含它在正文里的自然称呼。
   判据：存在一个键 ⊆ 裸名。键是子串匹配，键比裸名长就永远匹配不到。
2. **可达性五档 A/B/S/C/D**，以及「索引照着键抄」的**假救活**陷阱。
3. **主线阶段机 = 令牌往返**，五件事缺一不可；第五件是**阶段之间的交接**（换幕不预写入场券必断档）。
4. **`position` 两处降级实测**：`before_char`/`after_char` 是同一条 user 消息；`at_depth` 会与相邻同角色消息合并（玩家 18 字 → 5150 字一条）。**漏写 position 等于默认 at_depth。**
5. **正则空容器零长匹配**守卫写法，9 项边界实测。

## 本地补丁（与原版不同之处）

`scripts/rphub-card.mjs` 的 `rawEntries()` 增加向后兼容：
原版只认 `character_book.entries`，本工作区导出的**纯世界书文件**把 `entries` 挂在顶层
（形如 `{name, entries:[...], extensions:{}}`），原版会报「这张卡没有世界书条目」。
补丁使其在无 `character_book` 外壳时回落到顶层 `entries`。

实测：`笼中金丝雀_纯世界书_v4.98_RPHub.json`（312 条）可正常读出 6 段骨架。

## 自测

`bundle/rphub-card-flow/tests/run-tests.mjs` → **通过 38 / 失败 0**。

## 边界

- 脚本只作用于 RP-Hub。换平台时能带走的是 `references/design-principles.md` 的设计思路，不是脚本。
- 与原包的关系：`rp-card-flow` 仍是**流程编排 lens**（谁在什么时候做什么），
  `rphub-card-flow` 是**闸门层**（做完了到底过没过）。两者互补，不互相替代。

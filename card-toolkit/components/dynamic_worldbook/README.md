# 动态世界书可复用组件（dynamic_worldbook/）

可直接拆抄改造的「常驻状态板 + iframe 面板写回 + 撤回栈 + 双正则」成品组件。源自真机实测通过的《动态世界书最小实验卡 v1.2》与《明日方舟·危机合约 v3.236》。

## 包含文件

| 文件 | 作用 | 改造时改哪几行 |
|---|---|---|
| `panel_template.html` | UI 面板源码（含开关、自定义添加、AI 标记同步、20 步撤回、落盘 `RPHubStorage`） | 改顶部 `STATE_MARK`、`SEEN_KEY`、`UNDO_KEY`、`PRESETS` 与配色 CSS 变量 |
| `worldbook_dynamic_entries.json` | 2 条常驻世界书条目（变更协议 + 状态板） | 保持状态板 `comment` 包含 `STATE_MARK`；同步替换预设名 |
| `regex_dynamic_worldbook.json` | 2 条双字段同步正则（显示回执 + 旧轮 `promptOnly` 清理） | 若改了标记头 `〖合约变更〗`，三处（协议/面板/正则）同步改 |
| `dlc_catalog.example.json` | 危机合约式 DLC 条款目录示例（含六维与依赖字段） | 规则超 10 条时拆进隐藏世界书条目，保持 `risk == sum(dimensions)` 与 `requires` 无环 |
| `test_panel.cjs` | 离线 jsdom 24 项断言测试 | 改造后跑一遍验证状态读写与撤回逻辑 |

## 快速接入（4 步）

1. 把 `worldbook_dynamic_entries.json` 的两条加入世界书（均为 `constant: true`，不靠启禁条目切开关）。
2. 把 `regex_dynamic_worldbook.json` 并入 `extensions.regex_scripts`（`replacement` 与 `replaceString` 已镜像同步）。
3. 改好 `panel_template.html` 里的 `STATE_MARK` 与 `PRESETS`，作为 `uiTemplates` 写入四路 UI 字段（跑 `scripts/sync_ui_fields.py` 验一致）。
4. 若不需要变量交互，保持 `initialVariableState: {}`；所有开关状态只认状态板 `content` 为唯一事实源。

## 必避坑位

- 必须同时更新 `vm.worldInfo`、`currentCharacter.worldInfo`、`characters[idx].worldInfo` 并调 `RPHubStorage.setStoredValue`，否则重载丢失。
- 细则中不能包含 `+` 或 `-`（标记解析分隔符）。
- 非 RP-Hub 宿主拿不到 `vm` 时自动降级只读，不白屏。

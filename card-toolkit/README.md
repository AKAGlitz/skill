# RP-Hub 制卡工具箱 v5.0

面向 RP-Hub / SillyTavern `chara_card_v2` 的一体化制卡技能包。

- 入口说明：[SKILL.md](SKILL.md)
- 唯一工作流：[WORKFLOW.md](WORKFLOW.md)
- 专项总索引：[INDEX.md](INDEX.md)
- 安装说明：[INSTALL.md](INSTALL.md) · 致谢：[CREDITS.md](CREDITS.md)

## v5.0 变更摘要（2026-12-19）

1. **瘦身去重与单入口化**：清理 38 个历史备份/临时/旧 CHANGELOG/重复入门文档与冲突旧脚本；剥离演示稿 `decks/` 与超大成品 HTML 至归档；23 个子专项 `SKILL.md` 统一改为 `GUIDE.md`，唯一入口仅留顶层 `SKILL.md`。
2. **代码与工作流真耦合**：
   - `validate_wangchuan_entry.py` 新增正文元词/章号零容忍拦截与多实体硬合并拦截，`--build` 自动写入四路 UI 与双字段正则；
   - `sync_ui_fields.py` 升级为完整四路同步；
   - 新增泛用 UI/开场白编译底座 `scripts/build_ui_kit.py` + `templates/ui_kit/ui_config.example.json`（3 套主题令牌，自动生成 `<html lang="zh-CN">` 表单开场白 + 轻终端 + 8 条标准正则）；
   - 新增一键硬门禁总检 `scripts/gate_all.py`，串联全部硬检并自动产出可读性/可达性账本，红灯直接拒绝出包。
3. **收编实战工艺与可读性审核**：
   - 吸收《晓之夜歌》双层分流与状态栏驱动、《明日方舟·危机合约》网状叙事与动态世界书三件套、外包 15 条玩法做法卡、界面骨架去重与 5 道固定回归评估题；
   - 吸收 `审核工具包_v1` 的导引真伪/人物拆分判据、防误判总结及 `batch_audit.py` / `extract_card.py`。
4. **文风模板双版并存**：新增通用正剧向 [通用文风世界书_动作镜头与低频心声_v4.0.json](templates/通用文风世界书_动作镜头与低频心声_v4.0.json)，同时保留原有 `通用文风世界书_镜头与心声_v1.3.json` 供对照实验。

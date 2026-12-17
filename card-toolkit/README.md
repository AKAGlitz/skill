# card-toolkit · RP-Hub 制卡工具箱（v4.2 公开发布版）

> 当前版本 **v4.2（2026-11-26）**。第一次用请先看 [README_新手入门.md](README_新手入门.md)。一个目录装齐「分层交错预设骨架（含 L0 防全知/信息迷雾与纯提示思维链）+ 可配置逐条门禁打包引擎 + 通用贴身旁白文风世界书 + 23 个零冲突精锐知识库 + 生图/PNG 工具」。**零本地私有路径绑定**，拷走整个目录即可在任何环境运行。

---

## 核心能力

1. **预设分层交错导引骨架一键建工程**：内置 `standard`（L0/L1/L1b/L2–L4/L999 多级大卡）与 `compact`（L0/L1/单级地点/L999 紧凑箱庭）两套预设槽位，L0 默认配齐「纯提示规划思维链（绝对禁检查功能）」「防全知与信息迷雾」「面具与扮演总则」。
2. **可配置逐条门禁与交错审计打包（`scripts/validate_wangchuan_entry.py`）**：
   - 单条门禁：纯有效汉字计数、正统面具模板与核心三要素（欲望｜厌恶｜红线）检查、占位词/Emoji/尺规词拦截、RP Hub 扫描器正反例回放、可选 `facts_ledger.json` 原文行号校验、SHA256 审批指纹；
   - 全量交错审计：父级地点 keys 可选包含子级 key 联动背景，子级 keys 不包含父级 key、关系总览零单人名键防扇出检查、专名上层供给提醒、有效内容 ≥80%、单轮触发量 110,000 硬拒绝线（常驻按需求弹性配置）；
   - 打包构建：门禁全绿才输出 `chara_card_v2` JSON，覆盖前自动时间戳备份。
   - 关键词深度查验：三条触发通路（UI / 人 / AI）、机制五问、六种失败对照、逐条可达性账本（`bundle/rph-keyword-review/scripts/reachability_audit.py`），已接入 G3 全量阶段。
3. **内置通用「镜头与心声」文风世界书 v1.3（`templates/通用文风世界书_镜头与心声_v1.3.json`）**：主控视角与无符号心声、心声六法、施受分工与力量压制、对白咬合与多视角借位、玩家言行代理权限，共 6 条；可直接导入 RP-Hub / SillyTavern 使用。
4. **23 个去重对齐的精锐专项（`bundle/`）**：详见 `INDEX.md`；唯一总流程详见 `WORKFLOW.md`。
5. **纯标准库实用工具**：STA1N 生图上传（`scripts/sta1n_image.py`）、角色卡 JSON ⇄ PNG 双 tEXt 块互转回读（`scripts/pack_card_png.py`）、80% 有效内容检测（`scripts/verify_effective_content.py`）、静态与正则审计（`scripts/pipeline/*`、`scripts/flow/*`）。

详见 `CHANGELOG_v4.2.md` 与 `CREDITS.md`。

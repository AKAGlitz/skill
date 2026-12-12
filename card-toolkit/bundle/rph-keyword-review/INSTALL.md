# 世界书结构与关键词检查 v3.1 发布版
将本目录整体复制到使用者平台支持的技能位置，或直接让助手读取SKILL.md。不要求固定安装目录。
需要现代Node.js（建议20+）。从本目录运行node tests/run-tests.mjs。
检查自己的卡：node scripts/structure-audit.mjs card.json cases.json。用例格式见references/07-回放格式与局限.md。
0=离线样本通过，1=缺陷，2=证据不足；不是自动实机放行器。完整保留references/scripts/examples/tests，无需完整工具箱。

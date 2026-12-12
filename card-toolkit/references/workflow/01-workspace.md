# 01 · 本工作区目录纪律（仅在该工作区工作时加载）

> 「该工作区」= `${WORKSPACE}/`（Android 设备上的 RP-Hub 制卡工作区）。
> 其他环境不用这份。

## 目录与权限

| 目录 | 角色 | 权限 |
|---|---|---|
| `外部文件夹` | 素材入口（最新卡 JSON / skill 包 / 参考件） | **只读**，绝不写入/改名/删除 |
| `制作文件夹` | 工作区（脚本、中间产物、草稿） | 读写 |
| `交付文件夹` | 用户看结果的地方 | 读写，文件名必须带版本号 |
| `归档文件夹` | 可回档件 | 读写，文件名必须带改动摘要 |

## 五步固定流程

1. **侦察**：ls 外部文件夹按 mtime 取最新；用户说「最新版」按文件时间判断，不反问
2. **制作**：全在制作文件夹；产物自带版本号
3. **交付**：先 ls 交付位确认版本未占用 → 复制（md5 双端一致）→ 命名 `<卡名>_v<版本>.json`
4. **归档**：旧基线标「被 vX 取代撤出交付」；新成品命名 `<卡名>_v<版本>_<改动摘要>.json`
5. **notes**：`data.creator_notes` 末尾追加「【vX 改动】」，幂等；断言不泄漏进
   description/personality/scenario/first_mes/mes_example；同步 character_version 与 tags

## 平台与设备事实（实测）

- 平台 = RP-Hub：卡结构 `{spec, spec_version, data, extensions}`；世界书在
  `data.character_book.entries`；正则在 `data.extensions.regex_scripts`（replaceString
  与 replacement 双字段必须同步）
- Android 容器：`rm` 被防护拒绝（用 `mv`）；长命令输出会截断（grep/tail 取关键行）
- 复杂卡常为「单宿主壳」：一条 regex 启动器内嵌 gzip+base64 内核，世界书内化进内核
  JS 常量（如 WI_BUILTIN）——改这类卡先读该卡的构建链脚本，别直接改 JSON

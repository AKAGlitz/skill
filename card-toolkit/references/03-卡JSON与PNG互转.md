# 卡JSON与PNG封包 v4.2

PNG是图像＋卡片文本块。`chara`内容为base64(UTF-8 JSON)，`RoleplayHubCard`内容是原始ASCII JSON（中文Unicode转义），不能把两个都写成base64。

## 选择目标块

```bash
# 默认正确双块，适合需要原生与通用入口的对照
python3 -B scripts/pack_card_png.py --card 卡.json --cover 封面.png -o 卡.png --format dual
# 发布入口已确认采用单chara时：避免重复两份卡载荷
python3 -B scripts/pack_card_png.py --card 卡.json --cover 封面.png -o 卡.png --format chara
python3 -B scripts/pack_card_png.py --verify 卡.png --expect 卡.json --format chara
# 自动识别已有文本块；可用--key-name显式选择
python3 -B scripts/pack_card_png.py --extract 卡.png -o 还原.json
```

工具会剔除封面原有的同名卡文本块，写入当前卡，检查CRC和所选块的JSON一致。需要只用原生块时`--format rphub`。图片扩展名不证明格式；PNG必须实际魔数和解码有效，其他格式转换依赖dwebp/Pillow。

## 验收逐层

源JSON → 目标块专属编码 → CRC → 各块解码与JSON深度相等 → 目标解析器导入 → 真实上传响应。前一层不能代替后一层。双块增加体积，单块兼容性按目标平台核对，不宣称任意平台都接受。

原生防盗/签名字段由平台生成，本工具不伪造。封面和CG分别验质量、来源、实际格式/尺寸、外链和卡内显示；卡内默认引用外链，不为了跨设备模板携带原卡内嵌大图。

---

## 装配要点（2026-12-13 实测，崩铁 v3.78）

### 1. 两块都能直接导入，按目标平台选

- `RoleplayHubCard`：RP-Hub 原生入口，内容是**原始 ASCII JSON**（中文写成 `\uXXXX`）。
- `chara`：SillyTavern／通用入口，内容是 **base64(UTF-8 JSON)**。
- 两块可以并存（双块），也可以只留一块（单块）。
- **不能把两块都写成 base64**，也不能把 `chara` 写成裸 JSON。

### 2. 体积账（实测，同一张 9.01 MB 的卡）

| 块 | 体积 | 为什么 |
|---|---|---|
| `RoleplayHubCard` | 15.67 MB | ASCII 转义，一个汉字 3 字节 → 6 个字符，中文越多膨胀越大 |
| `chara` | 11.75 MB | base64，体积 ×4/3 |
| 图片本身（压缩到长边 1024） | 1.1 MB | |
| 双块合计 | 28.52 MB | |
| 单块 rphub | 16.76 MB | |
| 单块 chara | 12.85 MB | |

结论：**体积大头是双块并存**，压缩 JSON（indent=2 → 无空格）只省 0.19 MB，杯水车薪。只在单一平台用时优先出单块。

### 3. 封面先压再封包

封面长边压到 1024（Pillow `LANCZOS` + `optimize=True`）即可，1.1 MB 的 PNG 足够；不压的话封面能比卡还大（曾出现 16.7 MB 封面）。

### 4. 验收顺序（前一层不能代替后一层）

```
源 JSON → 目标块专属编码 → CRC → 各块解码与 JSON 深度相等 → 目标解析器导入 → 真实上传响应
```

- 工具写完会自动回读 CRC 与 JSON 一致性，不一致直接非零退出。
- `--verify 卡.png --expect 卡.json --format chara` 可单独核验指定块。
- **回读通过不证明发布站点接受**，也不证明运行期交互正常，还要真机导入一次。

### 5. 不要伪造平台字段

`rp_hub_credit`、`rp_hub_fingerprint` 是平台自有防盗指纹，算法未知，工具不写。写了也不会让它更像正版。

### 6. 文件命名与版本

同一版本系列只留最新一版：`项目名_vX.Y.png`。双块／单块属于同系列的不同形态，用后缀区分（`_rphub单块`、`_chara单块`），旧版本进 `归档文件夹/_交付旧版本/<项目名>/`。

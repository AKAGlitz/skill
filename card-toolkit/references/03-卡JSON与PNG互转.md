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

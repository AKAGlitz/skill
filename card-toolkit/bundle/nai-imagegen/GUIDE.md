---
name: nai-imagegen
description: 在本机直接调用 NovelAI 出图（走 STA1N 中转）并自动传 imgbb 拿 i.ibb.co 直链。当用户说「生图」「出图」「画一张」「把缺的图补上」「生成配图」「传图床」，或需要把生成的图接进 RP-Hub 角色卡的 CGA 图库时使用。**用户给一句中文描述就够——自己转成英文 tag 直接跑，不要反问、不要先给提示词让他确认。** 15 秒出图，默认转 WebP（1.5MB→145KB），自动传 imgbb。⚠️ 只有用户明确要「精细调国风视觉/诊断角色一致性」时才用 guofeng-director，普通生图不要经过它。
---

# NAI 生图执行

## 零、一句话模式（默认走这条）

用户说 **「生图 一个穿红裙的女孩站在雪地里」** —— 直接做，**不要反问**：

1. 自己把中文转成英文 tag（见下节速查）
2. 跑脚本
3. 回图片直链

**禁止清单**：
- ❌ 禁止问「要什么画幅 / 风格 / 光线 / 人物占比」
- ❌ 禁止先输出一大段提示词让用户确认再跑
- ❌ 禁止让用户自己去别的网站跑
- ❌ 禁止因为「提示词不够精细」卡住——先跑，不满意再调

没说的全用默认：`竖图` + 内置画师串 + 内置负面 + `--scale 6`。

## 一、中文 → 英文 tag 速查

**主体**

| 中文 | tag |
|---|---|
| 一个女孩 / 女人 | `1girl, solo` |
| 一个男人 | `1boy, solo` |
| 两个女孩 | `2girls` |
| 没有人 / 风景 | `no humans, scenery` |
| 成年 / 少女 / 老人 | `adult` / `young woman` / `elderly` |

**题材**（关键，决定画风跑不跑偏）

| 中文 | 加什么 |
|---|---|
| 古风 / 古装 / 宫廷 / 仙侠 / 武侠 | `ancient chinese, ming dynasty, hanfu` |
| 现代 / 都市 / 校园 / 办公室 | `modern, contemporary` |
| 民国 / 近代 | `republic of china era, qipao` |
| 西幻 / 骑士 / 城堡 | `fantasy, medieval european` |
| 没说 | 从上下文推断；实在没有就用现代 |

**景别**（默认 `cowboy shot`，最不容易出错）

| 中文 | tag |
|---|---|
| 全身 | `full body` |
| 半身 / 七分身（默认） | `cowboy shot` |
| 特写 | `upper body`（**别写 portrait / close-up，会怼脸**） |
| 背影 | `from behind` |

**光线**

| 中文 | tag |
|---|---|
| 烛光 / 昏暗 | `candlelight, dim lighting` |
| 阳光 / 白天 | `outdoor sunlight, bright` |
| 窗边柔光 | `soft window light` |
| 月光 / 夜晚 | `moonlight, night` |
| 没说 | 室内 `soft window light`，室外 `outdoor sunlight` |

**表情 / 动作**：直译，`smiling` / `cold expression` / `looking at viewer` / `sitting` / `standing`

**拼装顺序**（照这个顺序不容易乱）：

```
主体 → 年龄/体型 → 发型/瞳色 → 服饰 → 表情/动作 → 景别 → 光线 → 场景背景 → 题材
```

例：

```
1girl, solo, adult, black hair in high bun, phoenix hairpin, black hanfu with gold embroidery,
cold expression, cowboy shot, soft window light, red pillars blurred behind, ancient chinese, ming dynasty
```

**需要更细的 tag 就查 [references/tag-cookbook.md](references/tag-cookbook.md)** —— 17 节分类词库（头发／服饰／景别／光线／场景／负面／一致性），含「一句话 → 六层 → 25 tag」的扩写规则。上表只是最常用的速查，词库才是全的。

## 二、命令

```bash
python3 scripts/sta1n_image.py "英文tag" --size 竖图 -o out.png --upload
```

| 参数 | 说明 |
|---|---|
| `--size` | `竖图`(832×1216) / `横图`(1216×832) / `方图`(1024×1024) |
| `--model` | `4.5`(默认) / `5` |
| `--upload` | 生成后传 imgbb，多打印 `☁ https://i.ibb.co/...` |
| `--png` | 保留 PNG（**默认转 WebP**，q90 约 145KB） |
| `--webp-q` | WebP 质量，默认 90 |
| `--batch jobs.json --dir out/` | 批量 `[{name,prompt,size}]` |
| `--upload-only FILE` | 只传本地已有图 |

## 三、链路

```
nai_gen.py → POST cdn.sta1n.cn/v1/chat/completions（OpenAI 兼容）
           → model: nai-diffusion-4-5-full:k_dpmpp_2m_sde
           → 返回 markdown 图片直链 → 下载 → 转 WebP
           → （--upload）POST api.imgbb.com → i.ibb.co 直链
```

| 项 | 值 |
|---|---|
| 端点 | `https://cdn.sta1n.cn/v1/chat/completions` |
| 模型 | `nai-diffusion-4-5-full:k_dpmpp_2m_sde` |
| 密钥 | `.credentials.yaml` → `STA1N_API_KEY`（脚本自动读，**勿打印**） |
| 出图 | 832×1216，~15 秒/张；PNG 1.5MB → **WebP q90 ≈145KB（9%）** |
| 图床 | imgbb（环境变量 `IMGBB_API_KEY` 或 `config.yaml` 配置）→ `i.ibb.co`，**与卡内 CGA 同图床** |

WebP 体积：q95 213KB / **q90 145KB** / q85 110KB / q80 89KB。Pillow 自带编码器，不用装工具。imgbb 原样收 WebP。

## 四、请求格式（6 行，脚本自动拼）

```
提示词:英文tag，逗号分割
画师串:见下
尺寸:竖图
提示词引导值:6
缩放引导值:0
负面提示词:可以留空
```

## 五、画师串（用户定稿，改前先问）

```
0.65::artist:ningen_mame，1.4::artist:deyui，artist:nikorashi-ka，1.8::artist:amukeer,1.2::artist:rella，1.8::artist:amukeer,2.5::artist:rafaelaaa,0.8::artist:maccha_(mochancc),1.2artist:mafuyu_(chibi21)::,25::masterpiece, best quality, absurdres, very aesthetic, detailed, highres ::，year 2025，perspective，2.5D，anime 3D，cel-shading，1.2::subsurface scattering, skin texture, skin pores, specular highlights::，2.5::photorealistic details::，1.6::immersive atmosphere::，professional lighting，volumetric lighting，soft shadows，very aesthetic, masterpiece, no text，masterpiece, best quality, aesthetic, absurdres, year 2025
```

已内置 `DEFAULT_ARTIST`。`1.2artist:mafuyu_(chibi21)` 少一个冒号是原串如此，**别"修"**。

## 六、默认负面

防现代 + 防特写，已内置 `DEFAULT_NEG`：

```
close-up, extreme closeup, face focus, portrait, headshot,
modern, contemporary, western clothes, jeans, tshirt, dress, gown,
school uniform, necktie, blazer, sneakers, high heels, glasses,
neon, electricity, plastic, car, phone, computer,
text, watermark, signature, lowres, bad anatomy, extra fingers,
extra limbs, deformed hands, blurry face, plastic skin, doll face,
over-smoothed skin, Japanese anime style
```

**注意**：默认负面里有 `modern`，画现代题材要用 `--neg` 覆盖掉这一项。

## 七、三个坑

1. **不带 User-Agent 直接 403** —— 密钥没错也拒。脚本已带。
2. **`QUNYOU2_API_KEY` / `STA2N_API_KEY` 已 401 失效**；可用 `STA1N_API_KEY` / `SHENHE1_API_KEY`（同 baseURL）。
3. **模型 ID 自带采样器后缀**：`nai-diffusion-4-5-full:k_dpmpp_2m_sde`。

## 八、⚠️ 两套生图协议，别混

| | 密钥生图（本技能） | 饼干生图（RP-Hub 卡内） |
|---|---|---|
| 端点 | `cdn.sta1n.cn/v1/chat/completions` | `nai.sta1n.cn/api/jobs` |
| 协议 | OpenAI 兼容，6 行中文文本 | 自定义 JSON |
| 密钥 | `STA1N_API_KEY` ✅ | **另一套**（20 个 LLM key 全 401） |
| 出图 | 同步 ~15 秒 | 作业队列 + 轮询 |

**不要把 6 行文本塞进 `/api/jobs`**，也不要拿 `/v1` 的 key 去开 `/api/jobs`。

## 九、调参

| 症状 | 调什么 |
|---|---|
| 出特写、脸太大 | 加 `full body` / `cowboy shot`；负面必须有 `portrait, close-up` |
| 跑成现代/日系 | 加 `ming dynasty, hanfu`；负面加 `modern, western clothes` |
| 手崩 | 负面加 `extra fingers, fused fingers` |
| 太糊/太素 | `--scale 8` |
| 构图太满 | `--scale 4`~`5` |
| 同一角色前后不一致 | **服装 tag 段逐字不动**，只改表情/动作/场景 |
| 更暗更压抑 | `cold color grading, candlelight only, oppressive atmosphere` |
| 更暖更暧昧 | `warm candlelight, intimate atmosphere, soft focus` |

**核心原则：改服装段和景别，别改画师串。画师串一改，同一个人前后就不是一张脸。**

## 十、什么时候才用 nai5-prompt-expert

**只在用户需要精细构图、复杂分镜、图片反推或深度 NAI V5 词库调优时**调用 `nai5-prompt-expert`；普通一句话生图直接用本技能默认模式即可。

本技能**不依赖任何单一风格路线**，现代、西幻、民国、二次元都能直接跑。

## 十一、省钱

一张 2~3 饼干。先跑 1 张看画风，确认了再批量。14 张 ≈ 40 饼干 ≈ 5 分钟。

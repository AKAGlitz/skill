# STA1N 生图

## 一、一句话

```bash
python3 scripts/sta1n_image.py "英文 tag"
```

用户给一句中文就够，自己转成英文 tag 直接跑——**不要反问参数，不要只给提示词让他自己去跑**。没说的全用默认：竖图 + 内置画师串 + 内置负面 + scale 6。

## 二、接口事实

| 项 | 值 |
|---|---|
| 端点 | `https://cdn.sta1n.cn/v1/chat/completions`（OpenAI 兼容 chat/completions） |
| 模型 4.5 | `nai-diffusion-4-5-full:k_dpmpp_2m_sde`（默认） |
| 模型 5 | `nai-diffusion-5-full:k_dpmpp_2m_sde`（`--model 5`） |
| 尺寸 | 竖图 832×1216 / 横图 1216×832 / 方图 1024×1024 |
| 耗时 | 约 9~15 秒/张 |
| 返回 | `choices[0].message.content` 里是 markdown 图片链接，需正则提取 |
| 图床 | imgbb → `i.ibb.co` 直链 |

`--base` 或环境变量 `STA1N_BASE` 可以覆盖端点。

## 三、三个必踩的坑

1. **不带 `User-Agent` 直接 403**。密钥没错也拒。脚本已带浏览器 UA，自己写请求时别漏。
2. **模型 ID 必须带采样器后缀** `:k_dpmpp_2m_sde`，少写就 400。
3. **证书链在部分 Android 环境不完整**，脚本默认关校验（`--verify-ssl` 可打开）。

另：`QUNYOU2_API_KEY`、`STA2N_API_KEY` 这两个历史密钥已 401 失效，别再用。

## 四、密钥解析顺序

`--key` → `$STA1N_API_KEY` → config.yaml → `~/.dsh/.credentials.yaml` → `~/.config/sta1n/key.txt`

`--check` 会打印命中了哪一路、密钥尾四位（不打印全文）。

## 五、参数

| 参数 | 作用 |
|---|---|
| `--size` | 竖图 / 横图 / 方图 |
| `--model` | `4.5`（默认）/ `5` |
| `--artist` | 覆盖内置画师串 |
| `--neg` | 覆盖内置负面 |
| `--scale` | 提示词引导值，默认 6 |
| `--cfg` | 缩放引导值，默认 0 |
| `-o` | 输出路径；不给就只返回链接 |
| `--upload` | 生成后传 imgbb，打印 `i.ibb.co` 直链 |
| `--upload-only PATH` | 不生成，只传本地已有图 |
| `--png` | 保留 PNG；默认有 Pillow 就转 WebP（1.5MB→约 145KB） |
| `--webp-q` | WebP 质量，默认 90 |
| `--retry` | 失败重试次数，默认 2 |
| `--quiet` | 只打印 `路径\t链接`，适合脚本调用 |
| `--batch jobs.json --dir DIR` | 批量 |

批量 JSON：

```json
[
  {"name": "xie_zhiwei_a1", "prompt": "1girl, hanfu, folding fan, palace", "size": "竖图"},
  {"name": "pei_yunshu_a1", "prompt": "1girl, hanfu, jade bracelet, smile", "size": "竖图"}
]
```

**文件名用英文/数字**，中文会被图床吃掉。

## 六、补 CG 的完整闭环

```bash
# 1. 出图并传图床
python3 scripts/sta1n_image.py "1girl, hanfu, ..." -o ./cg/xie_zhiwei_a1.png --upload
# 2. 拿回 i.ibb.co/xxx.png
# 3. 直接写进卡里 CGA 对应角色数组
```

卡里 CGA 的结构是「角色名 → 图组数组」，同一角色多个表情就是数组里多张图。

## 七、写提示词时的默认取向

内置画师串已经定死了整体视觉（2.5D、cel-shading、体积光、肤质细节），所以提示词**只管说清「谁、在哪、在干什么、什么光」**，不用重复堆质量词。

内置负面已经禁掉了现代服装、特写大头、文字水印、塑料皮肤。如果画面需要特写，得显式在正向里写 `upper body` 之类，否则默认出半身到全身。

**古风题材必须显式给** `ancient chinese, hanfu`（或 `ming dynasty` / `tang dynasty`）——不给就会往现代/和风跑。词表见 `bundle/nai-imagegen/references/tag-cookbook.md`。

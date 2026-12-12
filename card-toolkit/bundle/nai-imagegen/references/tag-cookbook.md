# Danbooru / NovelAI Tag 词库与扩写规则

> 目的：把用户一句中文，扩成 20~30 个能直接出好图的 tag。
> 只查不改：词库里的写法是 Danbooru 通用写法，别自己造词。

---

## 一、扩写规则（一句话 → 六层 → 25 tag）

按这个顺序填，每层 2~5 个 tag，凑够 20~30 个：

```
① 主体人数  ② 年龄体型  ③ 头发（长度+颜色+样式）  ④ 服饰（款式+细节）
⑤ 表情动作  ⑥ 景别机位  ⑦ 光线  ⑧ 场景背景  ⑨ 题材锚
```

**示例**：用户说「一个穿红裙的女孩站在雪地里」

```
① 1girl, solo
② adult, slim
③ long black hair, straight hair, hair down
④ red dress, long sleeves, high collar
⑤ standing, looking at viewer, calm expression
⑥ cowboy shot
⑦ outdoor sunlight, bright, cold color temperature
⑧ snow, snowfield, winter, bare trees, overcast sky
⑨ (无题材锚——现代/通用)
```

拼出来：
```
1girl, solo, adult, slim, long black hair, straight hair, hair down, red dress,
long sleeves, high collar, standing, looking at viewer, calm expression, cowboy shot,
outdoor sunlight, bright, cold color temperature, snow, snowfield, winter, bare trees, overcast sky
```

**不要做的事**：
- 不要堆超过 35 个 tag（模型会稀释重点）
- 不要重复同义（`long hair` + `very long hair` 选一个）
- 不要写 `beautiful` / `good looking` 这类空词

---

## 二、主体人数

| tag | 含义 |
|---|---|
| `1girl` / `1boy` | 单人 |
| `2girls` / `2boys` / `1girl, 1boy` | 双人 |
| `multiple girls` | 三人以上 |
| `no humans` | 无人物 |
| `solo` | 画面只有一个主体（单人必加） |
| `solo focus` | 焦点只有一个（多人场景里突出主角） |

---

## 三、年龄 / 体型

| 类别 | tag |
|---|---|
| 年龄 | `adult` / `mature female` / `young woman` / `elderly` / `old woman` / `child` |
| 体型 | `slim` / `curvy` / `plump` / `muscular` / `petite` / `tall` / `short` |
| 特征 | `toned` / `wide hips` / `narrow waist` / `long legs` |

**古风角色默认加 `adult`**，避免出成少女。

---

## 四、头发

**长度**：`very short hair` / `short hair` / `medium hair` / `long hair` / `very long hair` / `absurdly long hair`

**颜色**：`black hair` / `brown hair` / `blonde hair` / `white hair` / `silver hair` / `red hair` / `blue hair` / `purple hair` / `pink hair` / `grey hair`

**样式**：
| 中文 | tag |
|---|---|
| 披发 | `hair down` |
| 马尾 | `ponytail` / `high ponytail` / `low ponytail` / `side ponytail` |
| 双马尾 | `twintails` / `low twintails` |
| 盘发 / 髻 | `hair bun` / `double bun` / `chignon` |
| 辫子 | `braid` / `single braid` / `twin braids` / `french braid` |
| 高髻（古风） | `hair bun` + `ornamental hairpin` |
| 齐刘海 | `blunt bangs` |
| 碎刘海 | `hair between eyes` |
| 无刘海 | `hair slicked back` |
| 短发齐耳 | `bob cut` |

---

## 五、瞳色与眼型

**瞳色**：`black eyes` / `brown eyes` / `blue eyes` / `green eyes` / `red eyes` / `golden eyes` / `purple eyes` / `heterochromia`

**眼型**：`sharp eyes` / `narrow eyes` / `tareme`（下垂眼）/ `tsurime`（上挑眼）/ `half-closed eyes` / `wide eyes`

---

## 六、表情

`smile` / `gentle smile` / `cold expression` / `expressionless` / `serious` / `angry` / `frown` / `blush` / `smirk` / `sad` / `crying` / `surprised` / `seductive smile` / `smug`

**古风高位者**：`cold expression` / `sharp gaze` / `chin raised` / `calm`

---

## 七、服饰

### 古风 / 汉服
| 中文 | tag |
|---|---|
| 汉服 | `hanfu` / `chinese clothes` |
| 明代 | `ming dynasty` |
| 交领 | `crossed collar` |
| 高领 | `high collar` |
| 宽袖 | `wide sleeves` / `flowing sleeves` |
| 窄袖 | `narrow sleeves` |
| 长袍 | `long robe` / `chinese robe` |
| 裙 | `skirt` / `long skirt` / `pleated skirt` |
| 披帛 | `silk shawl` |
| 腰带 | `sash` / `wide sash` |
| 织金 | `gold embroidery` / `embroidery` |
| 云纹 | `cloud pattern` |
| 凤纹 | `phoenix pattern` |
| 素色 | `plain clothes` |
| 粗布 | `coarse cloth` |
| 寝衣 | `sleepwear` / `loose robe` |
| 朝服 | `ceremonial robe` / `court dress` |
| 铠甲 | `armor` / `chinese armor` / `lamellar armor` |

### 现代
`t-shirt` / `shirt` / `blouse` / `jeans` / `skirt` / `dress` / `suit` / `blazer` / `coat` / `hoodie` / `sweater` / `uniform` / `school uniform` / `office lady`

### 西幻
`medieval dress` / `gown` / `cloak` / `corset` / `leather armor` / `chainmail` / `robe` / `witch hat`

### 民国
`qipao` / `cheongsam` / `republic of china era` / `republic of china uniform`

---

## 八、配饰

**古风**：`hairpin` / `ornamental hairpin` / `phoenix hairpin` / `jade ornament` / `earrings` / `necklace` / `bracelet` / `nail guards`（护甲）/ `hair ornament` / `veil` / `fan` / `folding fan` / `sword` / `jade pendant`

**通用**：`gloves` / `ribbon` / `choker` / `belt` / `hat` / `crown` / `tiara`

---

## 九、姿势 / 动作

`standing` / `sitting` / `kneeling` / `lying` / `walking` / `running` / `leaning` / `arms crossed` / `hands behind back` / `hands on hips` / `holding cup` / `holding fan` / `holding sword` / `looking at viewer` / `looking away` / `looking back` / `head tilt` / `reaching out` / `covering mouth`

---

## 十、景别（**最重要，决定脸大不大**）

| 中文 | tag | 画面范围 |
|---|---|---|
| 全身 | `full body` | 头顶到脚 |
| 七分身 / 大半身 | `cowboy shot` | 头顶到膝盖上方 |
| 半身 | `upper body` | 头顶到腰 |
| 胸像 | `portrait` | 头顶到胸（**容易怼脸，慎用**） |
| 特写 | `close-up` / `face focus` | 只有脸（**别用**） |
| 远景 | `wide shot` / `scenery` | 人物很小 |

**默认用 `cowboy shot`**，这是最稳的。

---

## 十一、机位 / 视角

`from above` / `from below` / `from side` / `from behind` / `dutch angle`（倾斜）/ `front view` / `three-quarter view` / `profile` / `back view` / `fisheye` / `depth of field` / `blurry background` / `bokeh`

---

## 十二、光线

| 中文 | tag |
|---|---|
| 柔光 | `soft lighting` / `soft window light` |
| 硬光 / 侧光 | `hard lighting` / `side lighting` |
| 逆光 | `backlighting` / `rim light` |
| 烛光 | `candlelight` / `warm light` |
| 月光 | `moonlight` / `blue light` |
| 阳光 | `sunlight` / `outdoor sunlight` / `bright` |
| 阴暗 | `dim lighting` / `low key` / `dark` |
| 体积光 | `volumetric lighting` / `god rays` |
| 霓虹 | `neon lights`（现代/赛博） |
| 电影感 | `cinematic lighting` / `dramatic lighting` |
| 色温 | `warm color temperature` / `cold color temperature` |

---

## 十三、场景 / 背景

**古风室内**：`palace` / `throne room` / `red pillars` / `hanging curtains` / `folding screen` / `incense burner` / `candle` / `wooden floor` / `silk cushions` / `bronze mirror`

**古风室外**：`courtyard` / `garden` / `stone path` / `pavilion` / `lotus pond` / `plum blossoms` / `bamboo` / `snow` / `mountain` / `mist`

**现代**：`city` / `street` / `cafe` / `office` / `bedroom` / `classroom` / `rooftop` / `neon signs` / `rain`

**自然**：`forest` / `beach` / `field` / `night sky` / `starry sky` / `sunset` / `snowfield` / `desert`

**抽象**：`simple background` / `white background` / `gradient background` / `blurry background`

---

## 十四、氛围 / 特效

`atmospheric` / `cinematic` / `dramatic` / `oppressive atmosphere` / `melancholic` / `serene` / `tense` / `dust in air` / `floating particles` / `petals` / `falling snow` / `smoke` / `fog` / `rain` / `sparkles` / `wind`

---

## 十五、题材锚（**决定画风跑不跑偏**）

| 题材 | 必加 |
|---|---|
| 古风 / 宫廷 / 仙侠 | `ancient chinese, ming dynasty, hanfu` |
| 现代 / 都市 | `modern, contemporary` |
| 民国 | `republic of china era, qipao` |
| 西幻 / 中世纪 | `fantasy, medieval european` |
| 赛博朋克 | `cyberpunk, neon, futuristic` |
| 和风 | `japanese clothes, kimono` |

**不加题材锚 = 模型自由发挥，大概率跑成现代日系。**

---

## 十六、负面词库（按症状选）

| 症状 | 负面 tag |
|---|---|
| 出特写、脸太大 | `close-up, extreme closeup, face focus, portrait, headshot` |
| 跑成现代 | `modern, contemporary, western clothes, jeans, tshirt, suit` |
| 跑成日系 | `Japanese anime style, anime screencap` |
| 手崩 | `extra fingers, fused fingers, fewer digits, bad hands` |
| 肢体错 | `extra limbs, extra arms, extra legs, missing limbs, bad anatomy` |
| 脸崩 | `deformed face, blurry face, asymmetric eyes, crossed eyes` |
| 塑料感 | `plastic skin, doll face, over-smoothed skin, airbrushed` |
| 糊 | `lowres, blurry, jpeg artifacts` |
| 文字 | `text, watermark, signature, logo, username` |
| 画风脏 | `sketch, monochrome, greyscale, ugly, bad proportions` |
| 现代物件混入 | `car, phone, computer, glasses, watch, sneakers` |

**默认负面已内置一份（见 SKILL.md 第六节）。改的时候只动需要的那几项，别整份重写。**

---

## 十七、一致性（同一角色多张图）

**保持同一个人的方法**：

1. **服装段逐字不动** —— 把服饰那 3~5 个 tag 当成身份证，一个字都不改
2. **发型段逐字不动** —— 长度+颜色+样式三件套
3. **画师串不改** —— 画师串一改，脸型就变了
4. **只改这三样**：表情、动作、场景/光线

**做法**：把角色固定段存成模板，每次只换后面几段。

```
【固定段】1girl, solo, adult, slim, long black hair, hair bun, ornamental hairpin,
          black hanfu, gold embroidery, high collar, wide sleeves
【可变段】<表情>, <动作>, <景别>, <光线>, <场景>
```

同一个角色出十张图，固定段永远是这一串。

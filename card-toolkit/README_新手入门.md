# 新手入门：从零做一张角色卡

> 这份文档假设你什么都没做过。读完你应该能：说清一张卡由什么组成、跑通一次最小流程、在出错时知道该翻哪份文件。
> 想直接看完整生产流程，去 [WORKFLOW.md](WORKFLOW.md)；想看工具箱有什么，去 [README.md](README.md)。

---

## 一、这是什么

一张「角色卡」本质上是一个文件（JSON，或者把 JSON 封进 PNG 的图片）。里面装着几样东西：

| 组成 | 作用 |
|---|---|
| 角色设定 | 这个角色是谁、怎么说话、什么性格 |
| 世界书 | 一大堆「设定条目」，AI 聊到相关话题时才读 |
| 开场白 | 第一次打开对话时显示的内容 |
| 正则 | 对 AI 输出做替换、隐藏或美化 |
| UI | 聊天界面上的面板、按钮、状态条 |
| 变量 | 面板上会变的数字和状态 |

这套工具箱管的是其中最大的一块：**世界书**，以及跟它配套的写作、关键词、预算、装配和验收。

---

## 二、先理解三个词

### 1. 世界书条目

一条世界书就是一个「词条」：

```
keys（触发词）：["酒馆", "灰港"]
content（正文）：灰港的碎锚酒馆……（几百到几千字）
```

AI 每收到一条新消息，宿主会拿 `keys` 去最近几条消息里找。**命中**了，就把这条的 `content` 塞进上下文，AI 就「知道」了这件事。

### 2. 常驻与按需

- **常驻（constant）**：不管说没说，永远在上下文里。适合世界观基调、输出格式、文风。
- **按需（selective）**：命中才进来。适合具体地点、人物、剧情幕。

一张卡的大部分条目都应该按需加载，常驻只放「每轮都必须知道」的东西。

### 3. 分层导引

同一个地方，可以准备几份详略不同的条目：

```
常驻总览：知道有蒙德、璃月……七国
L2 蒙德：国度本身的内容 + 晨曦酒庄、奔狼领各一句基础信息
L4 晨曦酒庄：酒庄里的房间、陈设、人物、事件
L999 迪卢克：这个人的完整档案
```

好处是：**没进到某个分支时，AI 也知道它存在**，只是不知道细节；进到分支后，才展开详细内容。

关键点：上层正文里要写出下层的专名，AI 才会在叙述中提到它，下一轮才可能命中下层条目。**不要指望玩家自己去问「奔狼领是什么」。**

---

## 三、第一次做卡要准备什么

只需要三样：

1. **资料**：原作小说、参考卡、你自己写的设定。放在一个目录里。
2. **模板**：先用 `compact`（紧凑箱庭）或 `standard`（多级大卡），见 [layered_interleaved_preset.json](templates/layered_interleaved_preset.json)。
3. **目标总字数**：这张卡的世界书大概要多少汉字。

其余的东西（题材、玩家身份、原生卡版本）从资料和你的指令里推断，不需要提前填表。

---

## 四、第一次开口：说清楚要做什么

新手不需要敲命令。你只要把要求说清楚，agent 会自己找工具、跑脚本。

一个好指令至少包含四样：

- **资料在哪**：路径，或直接把文本贴进来；
- **做什么类型的卡**：箱庭 / 大世界 / 群像 / 单人；
- **大概多少字**：给一个量级就够；
- **特别要求**：风格、玩法、不能出现的东西。

例：

> 用 `${WORKSPACE}/外部文件夹/某某` 里的资料，做一张大世界卡，世界书目标 20 万字，文风克制，不要出现现代词汇。

然后按这个节奏跟：

1. **先看规划，别急着让它写。** 它会读资料、列结构、分配字数。这一步错了，后面全错。
2. **第一条样稿一定亲自读。** 人物、剧情、地点各一条，这是整张卡的基调。
3. **每批写完抽查两条。** 看有没有编事实、有没有把人物拆碎、有没有写成分类说明。
4. **它说「完成了」不等于完成。** 按第六节自己再看一遍。

不太好的指令长这样：

- 「帮我做张卡」：没有资料、类型、规模，它只能猜；
- 一次抛十个要求：它顾不过来，优先级也乱了；
- 「随便写，你看着办」：它会把你的口味替换成默认值。

## 五、做坏了怎么办

先认症状，再翻对应文件。

| 症状 | 先看 |
|---|---|
| 条目不触发、误触发 | [关键词审查](bundle/rph-keyword-review/SKILL.md) |
| 单轮触发量太大、超预算 | [常驻预算与触发量测算](bundle/rp-worldbook/references/27-常驻预算与单轮触发量测算.md) |
| 内容空洞、像说明书 | [取材与小批写作](references/workflow/09-materials-and-batches.md)，检查派单四件套 |
| 人物拆碎了、外貌语言分开写 | [条目颗粒度与内容归属](bundle/rp-worldbook/references/29-条目颗粒度与内容归属.md) |
| 面具名出现在正文 | [正统面具](bundle/char-mask/SKILL.md) 的三层转译 |
| UI 改了但真机没变 | [rp-ui](bundle/rp-ui/SKILL.md)，先查是不是字段分叉 |
| 写了但完全不生效 | [rp-card-mechanics](bundle/rp-card-mechanics/SKILL.md) 五问 |
| 不知道错在哪 | [INDEX.md](INDEX.md) 按专项找 |

---

## 六、目录地图

```
card-toolkit/
├── README_新手入门.md   ← 你正在看的
├── README.md            能做什么（能力清单）
├── WORKFLOW.md          唯一主流程 G0→G5
├── SKILL.md             工具箱总导引与路由
├── INDEX.md             23 个专项的索引
├── INSTALL.md           安装
├── templates/           预设骨架、内容模板、投料样例
├── bundle/              各专项技能（世界书、面具、UI、关键词……）
├── scripts/             建工程、排任务、门禁、打包、审计
└── references/          工作流细则、PNG 封包、文风等
```

---

## 七、术语表

| 术语 | 意思 |
|---|---|
| **世界书** | 一组条目，宿主按触发词决定要不要塞进上下文 |
| **条目** | 一条 keys + content 的记录 |
| **常驻** | `constant: true`，每轮都在 |
| **扫描深度 scanDepth** | 往回看最近几条消息找触发词；不配默认只看 2 条 |
| **插入位置 position** | 条目塞在消息流的哪一段（system_top、before_char、after_char、at_depth） |
| **插入深度 depth** | 只对 `at_depth` 生效，表示倒数第几条 |
| **排序号 order** | 同一个位置内谁先谁后，跨位置比大小没有意义 |
| **L0 / L1 / L2–L4 / L999** | 分层命名：协议与世界观 / 常驻导引 / 地点各层 / 原子详条 |
| **有效内容占比** | 去掉禁令、免责、模板填充后，真正有用的内容占全卡汉字的比例，门槛 80% |
| **单轮触发量** | 某一轮里所有被触发条目的汉字总数，硬拒绝线 110,000 |
| **派单四件套** | 原句出处、具体场景、必须成立的事实、三句能演的自证 |
| **白名单装配** | 合并外部片段时只采纳本次新增项，同名条目以卡内为准 |
| **门禁** | 自动检查脚本，非零退出即不合格 |

---

## 八、几条最容易踩的坑

1. **别等玩家提问才供给设定。** RP 里玩家不会查资料，上层正文要主动给出下层专名。
2. **别把人物拆成「外貌」「语言」「性格」三条。** 出场时必须一起到达。
3. **子条目的 keys 不要挂父级地名。** 父级可以收录子级 key，反过来不行。
4. **字数不是补写方法。** 不够就补不同维度的信息，不要重复结论。
5. **没跑过的步骤写「未执行」。** 不要用字数占比或「代码能编译」推断真的能用。

---

## 附录：想自己跑命令的人

> agent 会替你跑这些。只有想手动操作、或想看懂它在跑什么的时候才需要。

所有命令都在工具箱根目录执行，`<工程>` 换成你的项目目录。

### 第 1 步：建工程

```bash
python3 -B scripts/init_layered_card.py <工程> <卡名> --preset compact --strict-facts --no-sample-entries
```

你会看到：`<工程>/` 里出现配置、条目目录、任务账本。`--no-sample-entries` 表示不生成示例条目，避免模板槽位混进成品。

### 第 2 步：写投料计划并导入

照着 [投料样例](templates/production_intake.example.json) 写一个 JSON，每条登记 `id/comment/category/template_id/scenario/must_facts/source_refs/dependencies/weight`。

```bash
python3 -B scripts/plan_card.py prepare --root <工程> --intake <投料计划.json>
```

你会看到：任务被拆好、依赖排好。有环或字段缺失会直接报错。

### 第 3 步：领任务

```bash
python3 -B scripts/plan_card.py next --root <工程> --limit 2
```

你会看到：最多两条「现在可以写」的任务。一次只写一两条，写完再审。

### 第 4 步：写条目并过门禁

条目写到 `<工程>/src/entries/<ID>.json`，然后：

```bash
python3 -B scripts/validate_wangchuan_entry.py --root <工程> --prepare
python3 -B scripts/validate_wangchuan_entry.py --root <工程> src/entries/<ID>.json
```

你会看到：字数、占位词、面具模板、引用等逐项检查结果。**非零退出就是没通过**，不要绕过。

### 第 5 步：审稿并记账

```bash
python3 -B scripts/plan_card.py update --root <工程> --task <ID> --state review
python3 -B scripts/plan_card.py update --root <工程> --task <ID> --state passed --review <审稿结果.json>
```

审稿 JSON 至少要有 `task_id`、`verdict:"pass"`、`source_checked:true`、`playable_sentences`（三句实际存在的正文）。

### 第 6 步：全量检查、打包、验收

```bash
python3 -B scripts/plan_card.py reconcile --root <工程>
python3 -B scripts/validate_wangchuan_entry.py --root <工程> --audit --report <工程>/audit_report.json
python3 -B scripts/validate_wangchuan_entry.py --root <工程> --build --out <工程>/outputs/<卡名>_v1.0.json
python3 -B scripts/verify_effective_content.py <工程>/outputs/<卡名>_v1.0.json --standard <工程>/card_standard.json
node scripts/pipeline/card_audit.cjs <工程>/outputs/<卡名>_v1.0.json
node scripts/flow/regex-doctor.mjs <工程>/outputs/<卡名>_v1.0.json
```

全部通过后，`outputs/` 里才是可交付的卡。

---

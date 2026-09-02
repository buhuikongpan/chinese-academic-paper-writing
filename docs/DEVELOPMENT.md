# 开发指南（DEVELOPMENT）

> 给 **agent / 维护者**看的架构与迭代手册。读完本文件，你应能回答三件事：
> **① 这套技能怎么运转？② 想改某个能力该动哪些文件？③ 改动后怎么验证不破坏仓库？**
>
> 对「用户视角」的介绍（这是什么、怎么装）见根目录 [README.md](../README.md)。本文件只谈工程内幕。
> 当前技能版本：**v6.x**（三段式工作流架构）。迭代时先读 [SKILL.md](../SKILL.md) 的 frontmatter `version`，与本仓库 tag 对齐。

---

## 1. 一句话定位

这是一个 **DeepSeek Harness (dsh) 的 Agent 技能包**：给写中文论文/研究报告/本科毕业论文的 AI Agent 提供一套「要被强制执行」的规范——**文献引用按 GB/T 7714-2025、结构按 GB/T 7713.1-2025、去 AI 味、排版按国内高校通行做法**，并用「三段式工作流」把「询问→工作→复核」钉死成流程红线。

关键心智模型：**它不是一段写作提示词，而是一套「规范 + 可执行工具 + 模板」的工程系统**。规范写成 `.md`（references/），可执行逻辑写成 `.py/.js`（tools/），版式沉淀成 `.docx` 模板和 `yaml` 参数（templates/ + config/）。

---

## 2. 目录与职责（先看这张表，定位到文件）

```
chinese-academic-paper-writing/
├── SKILL.md            【入口·指挥中心】触发条件、三步工作流强制、铁律、红线、文档导航
├── config/layout.yaml  【版式参数中心】唯一一套字体/字号/边距/行距取值，按文档类型取
├── templates/
│   ├── standard.docx   【版式标准模板】页面+字体+三线表+参考条目样式，开箱即用
│   ├── make_standard_template.py   生成 standard.docx（可复现）
│   ├── make_format_sample.py       出格式样本
│   └── audit_template.py           版式/规范审计
├── references/         【规范与方法论 .md】按主题拆分，见 §4
├── tools/              【可执行脚本】见 §5
├── pool.json           【文献池清单】预检索候选表（外部使用）
├── README.md           【用户视角简介】（营销版）
└── docs/DEVELOPMENT.md 【本文档】
```

> 🔑 **改版式的唯一入口是 `config/layout.yaml`，不是 references/format-layout.md。**
> `format-layout.md` 是给人读的规范文档，`layout.yaml` 才是机器读取、供生成模块消费的数据。两者改了都要同步，否则文档与实现错位。

---

## 3. 核心运行机制：三段式工作流（v6 的灵魂）

这套系统的一切围绕一个**三阶段流水线**组织，且在流程里嵌了「必须在询问确认后才能继续」的硬门槛：

```
① 询 问（开工前置门槛，未确认完不进入②）
   文档类型 / 篇幅 / 署名 / 文献需求
   ★ 要素确认：摘要关键词(中/英)、目录、封面/致谢/声明/附录
   ★ 去AI味档位：A 人味自然 / B 官方正式
   ★ 参考文献排版：①知网样式+SEQ域联动 ②WPS自动编号悬挂
   ★ 办公软件环境：Word / WPS / 都不确定→自动探测
   ★ 引用联动：①全自动联动(Ctrl+单击跳转) ②纯静态
   章节分页方式（并入决策点）
        │
        ▼
② 工 作（按文档类型分层）
   文献：知网 MCP 主路径 + 透明保险丝(降级不静默)
   生成：先读 environment(装了什么软件=能力) → 决定域联动/COM 路径
   去AI味：按①确认的档位硬约束写作
        │
        ▼
③ 复 核（交付门槛：任一 FAIL 回②）
   引用编号校验(check_docx) / AI味评分(ai_detector) / 查重自检
   → 交付说明 + 清理临时文件
```

**三条铁律**（在 SKILL.md「三段式铁律」里，是本次重构的核心约束）：
1. ① 没问完不进入②——绝不做「不问参数直接生成」。
2. **规范不确定先问**——凡要素在国标/校规/通行做法间有分叉，一律在①逐项确认；未经用户授权不得自行「默认省略」。拿不准宁问勿猜。
3. ③ 未 PASS 不交付——引用编号 / 去AI味 / 查重全过才交。

> 迭代提示：如果你想调整「流程节奏」（比如把「询问」从 8 个决策点收敛成 3 个），改动点在 **SKILL.md** 的三段式正文；若要改某个「决策点的选项值」，改点分散在对应的 references（如去AI味档位 in humanizer-academic.md、参考文献排版 in citation-refs.md §5.3）。

---

## 4. references/ —— 规范与方法论的地图

每个文件**只管一个主题**，靠交叉引用互相衔接。改内容前先确认「这个主题归哪个文件管」。

| 文件 | 管辖 | 关键章节（定位用） | 每次改这想清楚 |
|---|---|---|---|
| `academic-content.md` | 内容层方法论（选题/论证/方法/讨论） | §二 引言漏斗、§三 论证结构 | 支撑抽检「选题意义/逻辑构建/专业能力」 |
| `format-layout.md` | 版式/字体/段落/目录/python-docx 要点 | §四目录、§五 python-docx、§5.2 样式体系化 | ⚠️ 数据取值以 **config/layout.yaml** 为准；本文件要同步 |
| `citation-refs.md` | 引用标注/参考文献格式/诚信红线 | §一标注、§四域联动、§五 GB/T 7714-2025、§5.3 两种排版 | CNKI 导出 vs WPS 自动编号二选一的接口在此 |
| `cnki-workflow.md` | 知网 MCP 工作流/部署/降级 | §0 配置、§2 预检索、§5 核实协议、附录2校验脚本 | MCP 是这个系统最脆的一环，改它务必读「透明保险丝」 |
| `review-writing.md` | 综述写法 | §二述+评、§三引用密度 | 与 citation-refs 编号协作 |
| `humanizer-academic.md` | 去 AI 味规则与改写方向 | 〇·0 双档、§2.6 分级禁用词、§4.1 修复闭环 | ⚠️ 词表与此文件**同步**到 tools/ai_detector.py 的 A_BAD/B_BAD_CTX |
| `ai-detector.md` | AI 味评分脚本说明 | §1 两档阈值 | 阈值即 humanizer 〇·0 档位 |
| `plagiarism-workflow.md` | 查重全周期 | §2 引用标注、§3 PARAPHRASE 五法 | 只教合规手段，红线在 §〇 |
| `engineering-formula-format.md` | 机械类公式/公差格式 | 公式列式、公差标注 | 机械课程设计用 |
| `gbt-7713-2-appendix-b.md` | GB/T 7713.2 附录B字体字号 | 表B.1 | 公开发表期刊论文用 |

> ⚠️ **数据一致性陷阱（踩过的坑）**：
> - `humanizer-academic.md §2.6` 的禁用词表 / 空泛句式阈，和 `tools/ai_detector.py` 的 `A_BAD`、`B_BAD_CTX`、`CONNECTORS`、`THRESHOLDS` 必须**两处同步**——改了词表不改脚本，评分会失效；改了脚本不改文档，维护者会困惑。
> - `format-layout.md` 的字体字号表 / `config/layout.yaml` 也要同步（见 §2 提示）。

---

## 5. tools/ —— 可执行脚本（写代码就改这里）

| 脚本 | 一句话作用 | 用法 | 依赖 |
|---|---|---|---|
| `md_to_docx.py` | **通用 markdown→docx 生成器**（核心入口），读约定文本产出合规 docx | `python md_to_docx.py <content.md> [out.docx]` | python-docx |
| `ref_numberizer.py` | 占位引用法→顺序编号自动分配 | `python ref_numberizer.py 正文.docx 文献池.txt -o out.docx` | python-docx |
| `ai_detector.py` | AI 味五项指标评分 | `python ai_detector.py <d> [--mode thesis\|course]` | python-docx |
| `check_docx.py` | 终稿校验：编号递增/幽灵引用/凑数/上标 | `python check_docx.py <docx>` | python-docx |
| `toc_refresher.py` | 目录/域自动刷新（Word COM） | `python toc_refresher.py <docx>` | pywin32 (Windows) |
| `wps_cross_refs.py` | WPS/Word 通用：正文引用→书签+REF 域联动 | `python wps_cross_refs.py 论文.docx [-o out] [--no-update-fields]` | python-docx |
| `wps_link_refs.py` | 参考文献书签+超链接跳转（备选，蓝色可点样式） | `python wps_link_refs.py 论文.docx [-o out] [--keep-color]` | python-docx |
| `wps_refresh_fields.js` | WPS 一键全量域刷新宏 | WPS 宏执行 | WPS |

> 🔑 **核心生成链路**：`md_to_docx.py`（markdown → 合规 docx，走 templates/standard.docx）
> → 可选 `ref_numberizer.py`（编号）→ 可选 `wps_cross_refs.py`（域联动）/ `wps_link_refs.py`（超链接）
> → **必跑** `check_docx.py` + `ai_detector.py` 才交付。
>
> 想增强「文档生成能力」（如加封面模板、加图表编号）→ 改 `md_to_docx.py`；想做新的质检规则 → 改 `check_docx.py` 或 `ai_detector.py`。

---

## 6. 模板与配置

### 6.1 config/layout.yaml（版式参数中心）

三套预设，按文档类型取：
- `course`: 课程设计/开发报告（字体偏大便于阅卷）
- `undergrad`: 本科毕业论文（各校差异大，以校内模板为准）
- `gbt77132`: GB/T 7713.2 附录B（公开发表期刊论文用）
- `citation`: 引用上标/悬挂缩进参数

每个条目形如 `h1: {zh: 黑体, en: Times New Roman, size: 16, align: center, bold: true}`——中西文分开、字号、对齐、加粗一体定义。

### 6.2 templates/standard.docx（版式标准模板）

由 `make_standard_template.py` 生成（**可复现**），按 GB/T 7713.1-2025 与高校通行做法定义：A4 页面、Normal（宋体小四+TNR、1.5 倍行距、首行缩进 2 字符）、Heading 1/2/3（黑体、一级居中分页）、参考条目（宋体五号、悬挂 0.74cm）、三线表样式。

> 🏗 **模板为什么优于运行时修补**（设计决策）：python-docx 默认模板的 Heading 自带 `w:eastAsiaTheme="majorEastAsia"`，theme 优先级**高于**显式字体——每次手工搭样式都要额外清 theme 标记。把样式固化进 standard.docx，生成步骤零修补。见 `format-layout.md §5.2` 的 `strip_theme_fonts`。
>
> 想调版式数值 → 改 `config/layout.yaml`；想改标准模板结构 → 改 `make_standard_template.py` 后**重新生成** `standard.docx`（不要手改 .docx）。

---

## 7. 标准与规范的「时效」治理（很重要）

这个领域的国标在换版，仓库为此做了显式管理，别踩坑：

| 标准 | 状态 | 依据文件 |
|---|---|---|
| GB/T 7714-2025 | 2026-07-01 实施，全面取代 2015 | citation-refs.md §5.4 列了全部差异 |
| GB/T 7713.1-2025 | 2026-02 实施，取代 2006 | SKILL.md / format-layout.md |
| 字体字号页边距 | **非国标硬性**，国内高校**通行做法** | format-layout.md / layout.yaml |

**优先级原则：GB/T 标准 > 用户校内模板 > 仓库通行值。** 凡遇校内差异，以用户提供的学校规范为准。

---

## 8. 已知红线与反面教材（改动前必读，避免重复踩坑）

每一条都对应一次真实翻车。完整见 `SKILL.md`「反面教材库」与 `humanizer-academic.md`。

| # | 坑 | 避免 |
|---|---|---|
| 1 | 手估目录页码 | 用 TOC 域 + COM 刷新真实页码 |
| 2 | 正文引用乱序 [1,2,5,4,3] | `ref_numberizer.py` 占位引用法 |
| 3 | 文献加「（卷期页码待核）」 | 知网 `[J/OL]` 标准著录，禁自创 |
| 5 | 参考文献加空格美化 | 知网导出紧凑格式 |
| 6 | 不先问直接生成 | 三段式①必问 |
| 8 | WPS 依赖 COM 交叉引用 | 改 python-docx 写 OOXML 域 + JS 宏，或静态 |
| 9 | 知网 MCP 挂断文献链 | 显式降级 + 标 source_degraded |
| 11 | 表题用 `startswith('表')` 误判 | 用 `^表\d+[ 　]` 前缀；`md_to_docx.py` 已内嵌修复 |

---

## 9. 标准迭代流程（怎么安全地改动）

改动这套系统最危险的是「规范文档 ↔ 脚本/参数」**两处不同步**。每次迭代按这个 checklist 走：

1. **定位归属**：这个改动属于内容层 / 版式 / 引用 / 去AI味 / 文献 / 综述 哪一类 → 查 §4 表格对到文件。
2. **如果是数据取值**：改 `config/layout.yaml`，同步 `format-layout.md` 对应表。
3. **如果是词表/阈值**：改 `humanizer-academic.md §2.6`，同步 `tools/ai_detector.py` 的常量。
4. **如果是生成能力**：改 `tools/md_to_docx.py`；新增场景先看它现有约定是否覆盖。
5. **自检**：
   - `python tools/check_docx.py 样.docx`
   - `python tools/ai_detector.py 样.docx --mode thesis`
   - 生成一份 `make_format_sample.py` 的样本人工核对版式。
6. **版本与发布**：SKILL.md frontmatter `version`（patch/minor/major per semver）→ git tag 同名 → gh release。

### 版本号规则
- 修复 bug / 文档 → **patch**（v6.6.0 → v6.6.1）
- 新功能 / 新规范 → **minor**（v6.6.0 → v6.7.0）
- 破坏性架构重构 → **major**（v6 → v7）

---

## 10. 环境依赖

| 组件 | 用途 | 安装 |
|---|---|---|
| Python 3.10+ | cnki MCP / 工具脚本 | 系统装 |
| `cnki-mcp-server` | 知网检索 MCP | `pip install cnki-mcp-server` |
| Playwright + Chromium | 知网真浏览器 | `pip install playwright && playwright install chromium` |
| python-docx | docx 生成/校验 | `pip install python-docx` |
| pywin32 (可选, Windows) | Word COM 自动刷新 | `pip install pywin32` |

自检（Agent 加载技能后）：能列出 `mcp__cnki__*` 工具 → 走知网；为空 → 主动询问配置，**绝不静默跳过**。MCP 需重启 dsh 桌面应用才加载。
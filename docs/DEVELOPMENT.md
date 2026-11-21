# 开发指南（DEVELOPMENT）

> 给 **agent / 维护者**看的架构与迭代手册。读完本文件，你应能回答三件事：
> **① 这套技能怎么运转？② 想改某个能力该动哪些文件？③ 改动后怎么验证不破坏仓库？**
>
> 对「用户视角」的介绍（这是什么、怎么装）见根目录 [README.md](../README.md)。本文件只谈工程内幕。
> 当前技能版本：**v7.x**（三段式工作流 + 单一来源架构）。迭代时先读 [SKILL.md](../SKILL.md) 的 frontmatter `version`，与本仓库 tag 对齐。

---

## 1. 一句话定位

这是一个**Agent 技能包**（pi / dsh 通用）：给写中文论文/研究报告/本科毕业论文的 AI Agent 提供一套「要被强制执行」的规范——**文献引用按 GB/T 7714-2025、结构按 GB/T 7713.1-2025、去 AI 味、版式不设通行值（校发模板或 Word 默认）**，并用「三段式工作流」把「询问→工作→复核」钉死成流程红线。

关键心智模型：**它不是一段写作提示词，而是一套「规范 + 可执行工具 + 模板」的工程系统**。规范写成 `.md`（references/），可执行逻辑写成 `.py/.js`（tools/），版式沉淀成 `.docx` 模板（templates/）。

---

## 2. 目录与职责（先看这张表，定位到文件）

```
chinese-academic-paper-writing/
├── SKILL.md            【入口·指挥中心】自检、三段式强制、三条铁律、优先表、交付清单、导航
├── templates/
│   ├── standard.docx   【可选开箱版式】页面+字体+三线表+参考条目样式（`--template standard`）
│   ├── make_standard_template.py   生成 standard.docx（可复现）
│   ├── make_format_sample.py       出格式样本
│   └── audit_template.py           版式/规范审计
├── references/         【规范与方法论 .md】按主题拆分，见 §4
├── tools/              【可执行脚本】见 §5
├── README.md           【用户视角简介】（营销版）
└── docs/DEVELOPMENT.md 【本文档】
```

> 🔑 **版式不设通行值。** 没有 `config/layout.yaml` 这样的参数中心（v7 已删）：
> 版式优先级是 **校发模板 > 国标明文 > Word 默认**，硬要求只有两条——**表格字体**（表头黑体五号 / 内容宋体五号 / 西文 TNR）与**图题表题位置**（表题在表上、图题在图下），写在 `references/format-layout.md`。
> 想给一个「开箱即用」的版式 → 改 `templates/make_standard_template.py` 并重新生成 `standard.docx`；不要手改 .docx。

---

## 3. 核心运行机制：三段式工作流（v7 的灵魂）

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
| `office-env.md` | environment 唯一来源（Word/WPS/未知 × 联动/静态） | §二 矩阵、§三 只读探测、§四 刷新排错 | 所有「用什么软件→走哪条路」的答案只在这里 |
| `gotchas.md` | 反面教材库（11 条坑） | 坑表、维护两条 | 交付前扫一遍；改 tools/ 前必读 |
| `academic-content.md` | 内容层方法论（选题/论证/方法/讨论） | §二 引言漏斗、§三 论证结构 | 支撑抽检「选题意义/逻辑构建/专业能力」 |
| `format-layout.md` | 版式硬要求：表格字体、图题表题位置、目录页码刷新 | §一 表格、§二 图题表题、§三 目录页码、§四 其余规范在哪 | 只有两条硬要求是「必须」；其余一律让位于校模板 |
| `citation-refs.md` | 引用标注/参考文献格式/诚信红线 | §一标注、§四域联动、§五 GB/T 7714-2025、§5.3 两种排版 | CNKI 导出 vs WPS 自动编号二选一的接口在此 |
| `cnki-workflow.md` | 知网 MCP 工作流/部署/降级 | §0 配置、§2 预检索、§5 核实协议、附录2校验脚本 | MCP 是这个系统最脆的一环，改它务必读「透明保险丝」 |
| `review-writing.md` | 综述写法 | §二述+评、§三引用密度 | 与 citation-refs 编号协作 |
| `humanizer-academic.md` | 去 AI 味规则与改写方向 | 〇·0 双档、§2.6 分级禁用词、§4.1 修复闭环 | ⚠️ 词表与此文件**同步**到 tools/ai_detector.py 的 A_BAD/B_BAD_CTX |
| `ai-detector.md` | AI 味评分脚本说明 | §1 两档阈值 | 阈值即 humanizer 〇·0 档位 |
| `plagiarism-workflow.md` | 查重全周期 | §2 引用标注、§3 PARAPHRASE 五法 | 只教合规手段，红线在 §〇 |
| `engineering-formula-format.md` | 机械类公式/公差格式 | 公式列式、公差标注 | 机械课程设计用 |
| `gbt-7713-2-appendix-b.md` | GB/T 7713.2 附录B字体字号 | 表B.1 | 公开发表期刊论文用 |

> ⚠️ **数据一致性陷阱（踩过的坑）**：
> - `humanizer-academic.md §0.0` 的档位阈值与 `tools/ai_detector.py` 的 `A_BAD`/`B_BAD_CTX`/`CONNECTORS`/`THRESHOLDS` 必须**两处同步**——改了词表不改脚本，评分会失效；改了脚本不改文档，维护者会困惑。
> - 版式数值没有第二处：`format-layout.md` 是唯一来源，`templates/standard.docx` 由脚本生成。想改版式 → 改脚本重生成，**不要**在文档里补一份「参数表」——那正是 v7 删掉 `layout.yaml` 的原因。

---

## 5. tools/ —— 可执行脚本（写代码就改这里）

| 脚本 | 一句话作用 | 用法 | 依赖 |
|---|---|---|---|
| `md_to_docx.py` | **通用 markdown→docx 生成器**（核心入口），读约定文本产出 docx | `python md_to_docx.py <content.md> [out.docx] [--template word\|standard\|<校模板>]` | python-docx |
| `ref_numberizer.py` | 占位引用法→顺序编号自动分配 | `python ref_numberizer.py 正文.docx 文献池.txt -o out.docx` | python-docx |
| `ai_detector.py` | AI 味五项指标评分 | `python ai_detector.py <d> [--mode thesis\|course]` | python-docx |
| `check_docx.py` | 终稿校验：编号递增/幽灵引用/凑数/上标 | `python check_docx.py <docx>` | python-docx |
| `toc_refresher.py` | 目录/域自动刷新（Word COM） | `python toc_refresher.py <docx>` | pywin32 (Windows) |
| `wps_cross_refs.py` | WPS/Word 通用：正文引用→书签+REF 域联动 | `python wps_cross_refs.py 论文.docx [-o out] [--no-update-fields]` | python-docx |
| `wps_link_refs.py` | 参考文献书签+超链接跳转（备选，蓝色可点样式） | `python wps_link_refs.py 论文.docx [-o out] [--keep-color]` | python-docx |
| `wps_refresh_fields.js` | WPS 一键全量域刷新宏 | WPS 宏执行 | WPS |

> 🔑 **核心生成链路**：`md_to_docx.py`（markdown → docx；默认 Word 默认版式，`--template standard` 用 `templates/standard.docx`，`--template <路径>` 用校模板）
> → 可选 `ref_numberizer.py`（编号）→ 可选 `wps_cross_refs.py`（域联动）/ `wps_link_refs.py`（超链接）
> → **必跑** `check_docx.py` + `ai_detector.py` 才交付。
>
> 想增强「文档生成能力」（如加封面模板、加图表编号）→ 改 `md_to_docx.py`；想做新的质检规则 → 改 `check_docx.py` 或 `ai_detector.py`。

---

## 6. 模板：三条版式路径（md_to_docx.py --template）

| 取值 | 起手文档 | 字体字号 | 表格样式 | 适用 |
|---|---|---|---|---|
| `word`（默认） | python-docx 空白模板 | **不写**（用 Word 默认） | `Table Grid` | 没校模板时；交付物能直接被学校模板套用 |
| `standard` | `templates/standard.docx` | 显式写（技能自带版式） | `三线表` | 想开箱即用 |
| `<路径.docx>` | 用户校模板 | **不写**（不覆盖学校版式） | 探测 `三线表`，缺则回退 | 有校发模板时一律走这条 |

三条路径共同的不变量（**不随 template 变**）：表格字体（表头黑体五号 / 内容宋体 / 西文 TNR）、表题在表上居中、TOC 域 + `updateFields`、封面节无页码且正文从 1 起、参考文献自动编号 `[%1]` + 悬挂 0.74cm。

实现要点：`FONT_OVERRIDE`（False 时不写字体字号，只保留加粗）+ `TABLE_STYLE`；表格单元格永远 `force=True` 写字号——**表格字体是硬要求**；`resolve_template()` 返回 `(doc, mode, FONT_OVERRIDE, TABLE_STYLE)`。校模板缺 `Heading 1/2/3` 时 `add_heading()` 退化为手动加粗段落并 stderr 提示（不崩）。

### 6.1 templates/standard.docx（可选开箱版式）

由 `make_standard_template.py` 生成（**可复现**），定义：A4 页面、Normal（宋体小四+TNR、1.5 倍行距、首行缩进 2 字符）、Heading 1/2/3（黑体、一级居中分页）、参考条目（宋体五号、悬挂 0.74cm）、三线表样式。

> 🏗 **模板为什么优于运行时修补**（设计决策）：python-docx 默认模板的 Heading 自带 `w:eastAsiaTheme="majorEastAsia"`，theme 优先级**高于**显式字体——每次手工搭样式都要额外清 theme 标记。把样式固化进 standard.docx，生成步骤零修补。见 `format-layout.md` 的 `strip_theme_fonts`。
>
> 想改标准模板结构 → 改 `make_standard_template.py` 后**重新生成** `standard.docx`（不要手改 .docx）。
> 想让校模板成为默认 —— 不要硬编码；把它作为 `--template <路径>` 传入。

---

## 7. 标准与规范的「时效」治理（很重要）

这个领域的国标在换版，仓库为此做了显式管理，别踩坑：

| 标准 | 状态 | 依据文件 |
|---|---|---|
| GB/T 7714-2025 | 2026-07-01 实施，全面取代 2015 | citation-refs.md §5.4 列了全部差异 |
| GB/T 7713.1-2025 | 2026-02 实施，取代 2006 | SKILL.md / format-layout.md |
| 字体字号页边距 | **不设通行值**：校发模板 > 国标明文 > Word 默认 | format-layout.md |

**优先级原则：学校模板 > 国标明文 > Word 默认。** 只两条硬要求（表格字体、图题表题位置）不随校模板让位。

---

## 8. 已知红线与反面教材（改动前必读，避免重复踩坑）

**唯一来源是 [`references/gotchas.md`](../references/gotchas.md)**（11 条坑 + 每条的正确做法）。本文件不再复制坑表：同一张表存两份，改一份忘另一份，就是下一个坑。

高频三条：手估目录页码（要 TOC 域 + 刷新）、正文引用乱序（要占位引用法 / `ref_numberizer.py`）、表题用 `startswith('表')` 误判（要 `^表\d+[ 　]`，`md_to_docx.py` 已内嵌修复）。

---

## 9. 标准迭代流程（怎么安全地改动）

改动这套系统最危险的是「规范文档 ↔ 脚本/参数」**两处不同步**。每次迭代按这个 checklist 走：

1. **定位归属**：这个改动属于内容层 / 版式 / 引用 / 去AI味 / 文献 / 综述 哪一类 → 查 §4 表格对到文件。
2. **如果是版式**：改 `references/format-layout.md`（唯一来源）；标准模板结构改 `templates/make_standard_template.py` 并重生成。**不要**新开一个参数文件。
3. **如果是词表/阈值**：改 `humanizer-academic.md §0.0`，同步 `tools/ai_detector.py` 的常量。
4. **如果是生成能力**：改 `tools/md_to_docx.py`；新增场景先看它现有约定是否覆盖。
5. **自检**：
   - `python tools/check_docx.py 样.docx`
   - `python tools/ai_detector.py 样.docx --mode thesis`
   - 生成一份 `make_format_sample.py` 的样本人工核对版式。
6. **版本与发布**：SKILL.md frontmatter `version`（patch/minor/major per semver）→ git tag 同名 → gh release。

### 版本号规则
- 修复 bug / 文档 → **patch**（v7.0.0 → v7.0.1）
- 新功能 / 新规范 → **minor**（v7.0.0 → v7.1.0）
- 破坏性架构重构 → **major**（v6 → v7）

### 9.1 单一来源清单（本仓库的铁律）

每个概念**只能有一个家**。改之前先确认它归哪：

| 概念 | 唯一来源 | 其他文件怎么提 |
|---|---|---|
| environment（Word/WPS × 联动/静态） | `references/office-env.md` | 只放一个指针，不写矩阵格 |
| 反面教材（11 条坑） | `references/gotchas.md` | SKILL.md / README / 本文只指向它 |
| 去 AI 味 A/B 档阈值 | `humanizer-academic.md §0.0` | `ai-detector.md` 与 `ai_detector.py` 引用同一套值 |
| 版式硬要求（表格字体、图题表题） | `references/format-layout.md` | 开箱版式固定在 `standard.docx`（脚本生成） |
| 引用联动（REF 域/编号） | `references/citation-refs.md` §四 | SKILL.md 只列选项 |
| 三段式流程 | `SKILL.md` 正文 | 本文 §3 只做复述与工程注解 |

新写一段话之前先问：这句话在哪一个文件里已经有一个「家」？有 → 改成指针。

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
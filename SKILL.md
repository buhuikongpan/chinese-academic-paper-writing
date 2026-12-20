---
name: chinese-academic-paper-writing
description: 写中文论文/研究报告/文献综述/课程报告/课程设计说明书/本科毕业论文。文献走知网 MCP 主路径（预检索→初筛→候选表交用户确认→逐条核实→按首次出现顺序编号，MCP 不可用则显式降级公开渠道），引用依 GB/T 7714-2025、结构依 GB/T 7713.1-2025。版式不设硬约束（校发模板或 Word 默认，只硬性要求表格字体与图题表题位置）。强制三段式「询问→工作→复核」，去 AI 味双档量化质检，交付前跑引用编号/AI 味/查重三项校验。
version: 7.0.0
disable-model-invocation: true   # 保持手动调用：只在 /skill:chinese-academic-paper-writing 时加载
tags:
  - academic
  - paper
  - thesis
  - chinese
  - GB/T7714
  - undergraduate-thesis
  - cnki
  - mcp
related_skills:
  - librarian
---

# 中文论文/研究报告/本科毕业论文写作辅助

## 自检（加载后第一步，详见 `references/cnki-workflow.md` §0）

1. **cnki MCP**：能列出知网检索/详情/导出/下载工具 → 走知网主路径。
   - 关键区分：**检索只需 MCP 可用**；**全文下载另需知网登录态**（`check_cnki_login`）
   - 下载前先确认 `~/.cnki_profile` 已登录（用 `cnki_login` 的专用窗口，**不是普通 Chrome/Edge**）
   - 检索能通但下载报 `need_login` → 不是故障，是没登录/无权限，按 `cnki-workflow.md` §2.6.8 处理并明确告知用户
2. 不可用 → **主动问用户是否配置，绝不静默跳过**；用户同意才装（`pip install cnki-mcp-server` + `playwright install chromium` + 写入 MCP 配置 + 打本地补丁），装完告知需重启宿主，本会话降级公开渠道并标 `source_degraded`。
   > ⚠️ 全文下载与 `export_gbt7714` 是本地补丁，`pip install -U` 会覆盖。备份与重打步骤见 `tools/cnki_mcp_patches/README.md`。
3. 公开渠道兜底（检索式仿知网）；涉及学位论文等高质量资源时问用户知网访问权限。

> 知网前端改版会让选择器失效、`sort="被引"` 可能不生效：MCP 是主路径但不是唯一路径，任一环节失败都**显式降级并标记**，绝不静默损失保真。

---

## 三段式工作流（强制）

### ① 询问 —— 未确认完，不进入 ②

**必问**：文档类型与篇幅 / 署名 / 文献需求（数量·年份范围·外文要不要）/
**文档要素**（逐项确认，不默认省略）：摘要与关键词（中文够不够？英文 Abstract/Keywords 要不要？）· 自动目录（含不含摘要）· 封面·致谢·声明页·附录 · 章节是否各起一页。
**四个技术决策**（各有唯一来源，此处只列选项，不复制细则）：

| 决策 | 选项 | 细则在 |
|---|---|---|
| 去 AI 味档位 | A 人味自然 / B 官方正式 / 按文档类型由我推荐 | `references/humanizer-academic.md` §〇·0 |
| 参考文献排版 | 知网导出样式（顶格不悬挂）/ WPS 自动编号（悬挂 0.74cm）/ 校规 | `references/citation-refs.md` §5.3 |
| 办公软件环境 | 装了 Word / 装了 WPS / 不确定（可多选） | `references/office-env.md` |
| 引用联动 | 全自动联动（编号同步 + Ctrl+单击跳转）/ 纯静态 | `references/citation-refs.md` §四 |

问 environment 要问「**装了什么软件**」，不是「你用什么打开」——装了什么决定能力边界；用户不确定就只读探测（`office-env.md` §三），别启动应用。

产出：参数配置 + 文献池范围 + environment 标记 + 联动模式 + 文档要素清单。

### ② 工作

- **文献**：预检索 → 初筛 → 候选表交用户确认 → 锁定文献池 → 下载全文（可选，需登录）→ 写作 → 终稿核实（`references/cnki-workflow.md` §1–§6）。
- **生成**：按 `environment` 取 `references/office-env.md` 矩阵里的对应格；文档用 `tools/md_to_docx.py`（`--template word` 默认 / `standard` 开箱版式 / `<校模板路径>`）。
- **去 AI 味**：把 ① 所选档位的硬约束**写进当前写作指令**（`references/humanizer-academic.md` §〇），不是写完再对照。
- **内容**：选题、论证、方法、讨论按 `references/academic-content.md`。

### ③ 复核 —— 任一 FAIL 回 ② 重跑

引用编号 `tools/check_docx.py` / AI 味 `tools/ai_detector.py --mode …`（档位对应见 humanizer §〇·0）/ 查重自检 `references/plagiarism-workflow.md`。

全 PASS 才交付；交付说明含目录与引用刷新提示、待知网核对项、「以校模板为准」，并清理临时文件。

---

## 三条铁律

1. **① 没问完不动工**——绝不做「不问参数直接生成」。
2. **规范不确定先问**——要素是否必备、格式取值在国标/校规/通行做法之间有伸缩或分叉时逐项确认；没有用户明确授权（如「你看着办」），不得自行默认为不强制 / 默认省略 / 默认取通行值。
3. **③ 未 PASS 不交付**。

---

## 学位论文分支（本科毕业论文必读）

组成部分（GB/T 7713.1-2025）：
前置：封面 / 中英文题名页 / 原创性声明+版权授权声明 / 中文摘要+关键词 / 英文摘要+关键词 / 目次 /（可选）插图附表清单、注释表
正文：绪论（背景、文献综述、意义、结构安排）/ 主体各章 / 结论
后置：参考文献 / 致谢 /（可选）附录、作者简历

- 声明页、致谢是**学位论文必须有**、课程设计通常不要求；**声明页必须用校内标准模板，禁止自撰**——只留占位并提示「请插入学校标准声明页」。
- 抽检红线（教督〔2020〕5 号，每年抽检不低于 2%，评选题意义/写作安排/逻辑构建/专业能力/学术规范）：禁编造文献、禁编造数据与实验结果、结构须完整（缺致谢或声明页可能判不合规）。
- 与课程设计报告的差异：篇幅 30–60+ 页、多级章节、文献 15–40 条、学术诚信极严。

---

## 规范优先级

| 维度 | 依据 |
|---|---|
| 引用格式 | GB/T 7714-2025（2026-07-01 实施，取代 2015）。校内模板按旧版衍生时**以校为准**，差异见 `citation-refs.md` §5.4 |
| 文档结构 | GB/T 7713.1-2025（2026-02 实施，取代 2006） |
| 版式 | **不设通行值**：有校发模板用校发模板，没有就用 Word 默认 |
| 仅有的两条硬要求 | 表格字体（表头黑体五号、内容宋体五号，西文 Times New Roman）；图题在图下、表题在表上 → `references/format-layout.md` |

优先级：学校模板 > 国标明文 > Word 默认。

---

## 交付前清单

1. 引用按首次出现顺序编号，无跳号、无幽灵引用、无凑数文献，每处引用都上标（`citation-refs.md` §一–§三）。
2. 每条文献核实过、有溯源凭证、文献池经用户确认后锁定（`citation-refs.md` §六）。
3. 版式只用校模板或 Word 默认；表格字体与图题表题位置两条硬要求已过（`format-layout.md`）。
4. AI 味五项指标按所选档位全 PASS（`ai-detector.md`）。
5. 查重自检：引用全标注、无连续 20 字雷同（`plagiarism-workflow.md`）。
6. 扫一遍 `references/gotchas.md`。

---

## 文档导航

| 文件 | 管什么 |
|---|---|
| `references/office-env.md` | environment 唯一来源：Word/WPS/未知 × 联动/静态 → 生成路径与刷新方式 |
| `references/gotchas.md` | 反面教材库（交付前、改动工具前必读） |
| `references/citation-refs.md` | 引用标注、参考文献格式、域联动、诚信红线 |
| `references/cnki-workflow.md` | 知网工作流、MCP 部署与故障、全文下载与登录、透明保险丝 |
| `references/humanizer-academic.md` | 去 AI 味：A/B 档阈值（唯一来源）、分级禁用词、改写方向 |
| `references/ai-detector.md` | AI 味量化评分脚本说明 |
| `references/academic-content.md` | 内容方法论：选题 / 论证 / 方法 / 讨论 |
| `references/review-writing.md` | 综述写作方法 |
| `references/plagiarism-workflow.md` | 查重全周期工作流 |
| `references/format-layout.md` | 表格字体、图题表题位置、目录页码刷新 |
| `references/engineering-formula-format.md` | 机械类公式 / 公差格式 |
| `references/gbt-7713-2-appendix-b.md` | GB/T 7713.2 附录B 字号字体（投期刊时参考） |

`tools/`：`md_to_docx.py`（markdown→docx）· `ref_numberizer.py`（编号分配）· `wps_cross_refs.py`（REF 域联动）· `wps_link_refs.py`（书签超链接，备选）· `toc_refresher.py`（COM 刷新）· `wps_refresh_fields.js`（WPS 宏）· `check_docx.py`（终稿校验）· `ai_detector.py`（AI 味评分）· `cnki_login.py`（知网专用登录窗口）· `cnki_mcp_patches/`（cnki_mcp 本地补丁备份）。用法见 `README.md` 与各脚本 `--help`。

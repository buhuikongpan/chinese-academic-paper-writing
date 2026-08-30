---
name: chinese-academic-paper-writing
description: 中文论文/研究报告/本科毕业论文写作辅助。文献引用格式遵循 GB/T 7714-2025，文档结构参考 GB/T 7713.1-2025。内置知网联动文献工作流（cnki MCP 检索/核实/引用格式化，公开渠道兜底），选题后自动预检索近10年文献、逐条溯源核实、按首次出现顺序编号。字体字号页边距等排版参数汇总国内高校通行做法（非国标硬性规定），使用本科毕业论文模式时请以所在院校最新规范为准。内置去AI味质检，生成内容自动避开 AI 腔调。v6 重构：三段式工作流「询问→工作→复核」、模块化 references。
version: 6.2.0
tags:
  - academic
  - paper
  - thesis
  - chinese
  - GB/T7714
  - undergraduate-thesis
  - cnki
  - 知网
  - mcp
related_skills:
  - librarian
disable-model-invocation: false
---

# 中文论文/研究报告/本科毕业论文写作辅助

## 触发条件

用户要求撰写中文论文、研究报告、综述、课程报告、课程设计说明书、本科毕业论文等学术文档时，加载本技能。

## 环境依赖与自检

加载后**第一步先自检**（详见 `references/cnki-workflow.md`）：

1. **cnki MCP 是否可用**：调 `mcp({server: "cnki"})`；在 dsh 里工具名带 `mcp__cnki__` 命名空间前缀（如 `mcp__cnki__search_cnki / mcp__cnki__export_gbt7714 / mcp__cnki__get_paper_detail`，由 `dsh-mcp-client` 注册，见 `references/cnki-workflow.md` §0）。能列出这些工具 → 正常走知网流程。若工具列表为空/连接失败 → **主动询问用户是否配置（绝不静默跳过）**：
   - 先检测**是否已就绪**（dsh：`~/.dsh/profiles/web/cordis.patch.yml` 已含 `dsh-mcp-client` 的 cnki 实例 + `cnki-mcp-server`/`playwright` 依赖齐 + Chromium 已装）→ 只提示「重启桌面应用即生效」，请用户重启后再试；
   - 若确实缺依赖 → **询问用户**是否要我自动配置（`pip install cnki-mcp-server` + `playwright install chromium` + 备份并写入 MCP 配置），用户**同意**才执行；
   - 明确告知：MCP 需**重启桌面应用**才加载，本次会话先降级公开渠道；
   - 用户**明确拒绝**或安装失败 → 降级公开渠道（这是用户知情后的降级，非静默跳过）。
2. **公开检索兜底**：用当前环境可用的搜索能力（检索式仿知网）。
3. **用户知网访问权限**：涉及学位论文等高质量资源时询问。

> ⚠️ MCP 可持续性认知：知网前端改版会使选择器失效；`sort="被引"` 在当前前端可能不生效。**MCP 是默认主路径，但任一环节失败都应显式降级并标记（见 `references/cnki-workflow.md` 透明保险丝），绝不静默损失保真。**

---

## ★ 三段式工作流（强制执行）

```
① 询 问 （开工前置门槛：未确认完，不进入 ②）
   文档类型 / 篇幅 / 署名 / 文献需求
   ★办公软件环境（问「装了什么软件」而非「用什么打开」——装了哪些决定能否用 COM
     自动刷新目录/编号；可多选，不确定 → 只读自动探测，见 format-layout.md §自动刷新页码）：
     装了 Microsoft Word / 装了 WPS Office / 都不确定 → 帮我检测
   ★引用联动效果（讲行为不讲术语，见 citation-refs.md §四）：
     ① 全自动联动（推荐）：增删/修改任意一条参考文献 → 全文编号+目录页码自动重排同步，
        正文引用还能 Ctrl+单击跳到文末对应文献（REF 域带 \h，Word/WPS 通用）
     ② 纯静态：普通文字不联动不能点，生成最稳定，适合交 PDF/打印等无需点击跳转的场景
   章节分页方式（并入同一决策点）
   → 产出参数配置 + 文献池范围 + environment 标记 + 引用联动模式
        │
        ▼
② 工 作 （按文档类型分层：课程走快速路径 / 毕业论文走全流程）
   文献：知网 MCP 主路径 + 透明保险丝
        预检索 → 初筛 → 候选表交用户确认 → 写作 → 终稿核实
   生成：版式/字体/引用/目录——先读 environment（已装软件=能力，决定生成路径）：
     装有 Word（含双装）→ 域联动默认开 + COM 自动刷新（toc_refresher）；
       用户偏好用 WPS 打开 → 交付说明写 WPS 侧刷新提示（Ctrl+A→F9）
     仅 WPS → 用户选联动：wps_cross_refs（REF 域+updateFields 打开即更新）
       + wps_refresh_fields 宏；选纯静态：不生成域
     都没装/未知 → 纯静态最稳
   去AI味：生成中规避（A级禁用词=0）
        │
        ▼
③ 复 核 （交付门槛：任一 FAIL 回 ② 修复重跑）
   引用编号校验 / AI味评分 / 查重自检
   → 交付说明（目录/引用刷新提示、待知网核对项、以校模板为准）+ 清理临时文件
```

**三段式铁律**：
- ① 未问完不进入 ②（绝不做「不同参数直接生成」）。
- ② 生成前先读 `environment`（装了什么软件=能力，不指用户用什么打开）：装有 Word（含 Word+WPS 双装）→ 域联动默认开 + COM 刷新，产物拿到 WPS 打开照样联动（wps_cross_refs 的 REF 域带 `\h`，Ctrl+单击即跳转）；仅 WPS → 用户选联动时用 `tools/wps_cross_refs.py` 生成 OOXML REF 域 + `<w:updateFields/>`（打开即自动更新，无需 COM），手动全量刷新用 `tools/wps_refresh_fields.js` 宏；用户选纯静态或软件未知 → 不生成域最稳。
- ③ 未 PASS 不交付（引用编号/去AI味/查重 全过才可，见 `references/citation-refs.md` §三、`references/ai-detector.md`、`references/plagiarism-workflow.md`）。

---

## 反面教材库（已发生过的坑，禁止重犯）

| # | 坑 | 正确做法 |
|---|-----|---------|
| 1 | 手动预估目录页码 | TOC 域 + COM 刷新真实页码 |
| 2 | 正文引用编号乱序 [1,2,5,4,3] | 占位引用法 / `tools/ref_numberizer.py` 自动分配 |
| 3 | 参考文献加「（卷期页码待核）」 | 知网 `[J/OL]` 标准著录，禁自创标注 |
| 4 | 用制表位强行对齐 [1]/[10] 文字起点 | 悬挂缩进 0.74cm，编号顶格（起点不同是正常的） |
| 5 | 参考文献加空格美化 | 知网导出紧凑格式，无空格 |
| 6 | 不先问参数直接生成 | 三段式 ① 必问，问完才动工 |
| 7 | 编辑多文件一次改太多导致回滚 | 分块提交，验证后再继续 |
| 8 | WPS 里依赖 COM（InsertCrossReference/Fields.Update）做交叉引用/域刷新 | WPS COM 兼容层无这些接口；改 python-docx 写 OOXML 域（wps_cross_refs.py + updateFields）+ JS 宏（wps_refresh_fields.js），或静态+超链接跳转 |
| 9 | 知网 MCP 挂掉后文献链直接中断 | 显式降级 + 标 `source_degraded`，交付列「待核对项」 |

---

## 去 AI 味内置质检（自动遵循）

生成内容时自动遵循 `references/humanizer-academic.md`（生成时硬约束 §〇 + 事后质检 §四），生成后运行 `references/ai-detector.md` 五项指标全 PASS；查重自检见 `references/plagiarism-workflow.md`。

**检测分档**：本科规范文风（结构严谨、连接词、段落均衡）不应被误判为 AI 味——`ai_detector.py --mode thesis`（默认）放宽连接词/段落方差，仅保留 A 级禁用词（赋能/颠覆/综上所述等）=0、数字密度、无流水账；课程/报告快速路径用 `--mode course` 严格档。

---

## 说明：规范优先级

- **引用格式** → GB/T 7714-2025（2026-07-01 实施，取代 2015；校内模板按旧版时以校为准，差异见 `references/citation-refs.md` §5.4）
- **文档结构** → GB/T 7713.1-2025（2026-02 实施，取代 2006）
- **字体字号页边距** → 国内高校**通行做法**（非国标硬性规定），**务必以院校教务处最新规范为准**（`references/format-layout.md`）
- **排版规范** → `references/format-layout.md`
- **文献/知网工作流** → `references/cnki-workflow.md`
- **综述写法** → `references/review-writing.md`
- **内容方法论（选题/论证/方法/讨论）** → `references/academic-content.md`

> ⚠️ 标准时效（2026-08 核实）：GB/T 7713.1-2025 于 2026-02 实施；GB/T 7714-2025 于 2026-07-01 实施并全面取代 2015——**本技能引用格式已按 7714-2025 著录**。多校校内模板仍按 2015 衍生规范制定：**以新国标为架构、以校内模板定排版细节**；与校内模板冲突时以校为准（差异点：西文作者姓氏大小写、EB 语义为网站/网页、会议录/报告/标准独立格式、术语改名等，见 citation-refs.md §5.4）。

---

## 本科毕业论文适用说明

### 差异 vs 课程设计报告

| 维度 | 课程设计说明书 | 本科毕业论文 |
|------|---------------|-------------|
| 目的 | 展示工程/技术能力 | 展示学术研究能力 |
| 篇幅 | 10-30 页 | 30-60+ 页 |
| 结构 | 2-3 章，扁平 | 多级章节，含中英文摘要、文献综述、结论 |
| 文献量 | 5-15 条 | 15-40 条 |
| 学术诚信 | 相对宽松 | **极严格（抽检直接挂钩）** |

### 学位论文组成部分（GB/T 7713.1-2025）

前置：封面 / 题名页（中英文）/ 原创性声明+版权授权声明 / 中文摘要+关键词 / 英文摘要+关键词 / 目次页 / (可选)插图附表清单、注释表。
正文：绪论（背景、文献综述、意义、结构安排）/ 主体各章 / 结论。
参考：参考文献 / 致谢 / (可选)附录 / (可选)作者简历。

> ⭐ 声明页、致谢为**学位论文必须、课程设计通常不要求**的部分。
> 原创性声明/版权授权声明**须用校内标准模板，禁止 AI 自撰**——生成时只留占位并提示"请插入学校标准声明页"。

### 教育部本科毕业论文抽检（核心红线）

依《本科毕业论文（设计）抽检办法（试行）》（教督〔2020〕5号），每年抽检不低于 2%，评议要素：**选题意义 / 写作安排 / 逻辑构建 / 专业能力 / 学术规范**。
- 严禁编造文献、严禁编造数据/实验结果；文献综述须有真实来源；结构必须完整（缺致谢/声明可能判不合规）。
- 内容层面的写法见 `references/academic-content.md`（选题、论证、方法、讨论是抽检重点）。

---

## 常见错误检查清单（交付前逐项过）

**引用/文献**（详 `references/citation-refs.md`）：
- [ ] 引用是否按首次出现顺序编号、无跳号/无幽灵/无凑数？
- [ ] 全文是否每处引用都做上标（含 bullet/表格脚注）？
- [ ] 参考文献是否知网紧凑格式、无自创「（待核）」、电子资源含 (创建/发布或修改日期)[引用日期]+网址（依需含永久标识符）？
- [ ] 每条文献都核实过、有溯源凭证、文献池经用户确认锁定？

**版式**（详 `references/format-layout.md`）：
- [ ] 字体中西文分开设置？字号/行距/首行缩进符合规范？
- [ ] 一级标题是否居中、每个一级标题是否独立一页（确认分页方式）？
- [ ] 目录是否自动生成、列至三级、页码右对齐+前导符……、页码与正文一致？
- [ ] 页码（封面/摘要/目录不编页码，正文从1开始）？

**内容/质检**：
- [ ] 研究问题可论证、引言有 gap 带文献、每章目标→方法→证据→小结、方法可复现、Discussion 有对比解析？（`references/academic-content.md`）
- [ ] 去 AI 味五项指标全 PASS？（`references/ai-detector.md`）
- [ ] 查重自检：引用全标注、无连续 20 字雷同？（`references/plagiarism-workflow.md`）

**学位论文附加**：完整前置部分 / 声明页用校内模板 / 中英文摘要关键词 / 致谢 / 参考文献在致谢前 / 结构完整。

> 详细检查项与机械类附加项见 `references/format-layout.md`、`references/citation-refs.md` 各章的校验清单。

---

## 文档体系导航

| 文件 | 内容 |
|------|------|
| `SKILL.md` | 本文件：触发、自检、三段式工作流、铁律、红线 |
| `references/format-layout.md` | 版式、字体字号、段落、目录、python-docx 要点、工程类规范 |
| `references/citation-refs.md` | 引用标注、参考文献格式、诚信红线、终稿校验 |
| `references/cnki-workflow.md` | 知网联动文献工作流、MCP 部署与故障、透明保险丝、终稿校验脚本 |
| `references/review-writing.md` | 综述写作方法论 |
| `references/academic-content.md` | ★内容方法论（选题/论证/方法/讨论） |
| `references/humanizer-academic.md` | 去 AI 味规则与改写方向 |
| `references/ai-detector.md` | AI 味量化评分脚本说明 |
| `references/plagiarism-workflow.md` | 查重全周期工作流 |
| `references/engineering-formula-format.md` | 机械类公式/公差格式 |
| `references/gbt-7713-2-appendix-b.md` | GB/T 7713.2-2022 附录B（发表用） |

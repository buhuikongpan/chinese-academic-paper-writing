# chinese-academic-paper-writing

> 中文论文 / 研究报告 / 本科毕业论文写作辅助技能（DeepSeek Harness Skill）。
>
> 别人写论文靠百度文库，你写论文靠这个。它把「查文献→核对→编号→排版→去 AI 味→查重」这条最恶心人的流水线，全包了。

中文 Agent 学术写作的「一条龙包工头」：文献引用按 **GB/T 7714-2025**，文档结构参考 **GB/T 7713.1-2025**，内置知网联动文献工作流（cnki MCP 检索 / 核实 / 格式化，公开渠道兜底）和去 AI 味质检，外加**三段式工作流**强制管理全套流程。

> 本仓库是一份 Agent 技能定义（`SKILL.md` + `references/` + `tools/` + `templates/`）。装到宿主的 skills 目录即可用——pi：`~/.pi/agent/skills/`，dsh：`~/.dsh/skills/`。

## ✨ 它到底能干点啥（装逼版）

**一句话：交一篇能让导师点头、让抽检社死退散的论文。**

- 🧠 **知网联动文献工作流**：不手打字不瞎编。预检索近 10 年文献 → 初筛 → 候选表甩给你确认 → 锁定文献池 → 逐条溯源核实，最后按首次出现顺序自动编号。全程有据可查，文献池经你拍板才动手。
- 🚦 **三段式工作流（死规矩）**：**询问 → 工作 → 复核**。要素不确定就先问，绝不「默默拍板」。没问完不许开工，复核不过不许交货。
- 🧹 **去 AI 味双档**：A 档「人味自然」（本科论文/报告推荐）配 B 档「官方正式」（期刊体/官方口径）。连接词、句首重复、段落方差、禁用词逐项量化，内置 `ai_detector.py` 五指标评分，绝不留一股 ChatGPT 味儿。
- 📚 **参考文献双排版方案**：① 知网导出样式 + SEQ 域联动自动编号（增删条目 F9 自动重排）；② WPS 自动编号（悬挂区编号、续行与作者严格对齐）。
- 🔗 **引用全联动**：正文引用 Ctrl+单击就能跳到文末对应文献（REF 域带 `\h`，Word / WPS 通用）。
- 📄 **两条排版路径**：默认走 **Word 默认版式**（不覆盖任何字体字号）；有校发模板就 `--template <校模板.docx>`，技能只套内容层样式、不碰你学校的版式；想开箱即用可 `--template standard` 套技能自带的 `templates/standard.docx`（三线表、黑体标题、A4 页边距）。
- 🛡️ **诚信红线焊死**：参考文献绝不编造、数据绝不编造；声明页强制用校内模板、禁止 AI 自撰 —— 因为抽检每年咬 2% 的人。

## 📁 仓库架构

```
chinese-academic-paper-writing/
├── SKILL.md                  # 技能主文件（触发、自检、三段式工作流、铁律、红线）
├── references/               # 方法论模块（按主题拆分，见下表）
├── tools/                    # 可执行工具脚本
├── templates/                # 版式模板（standard.docx + 生成脚本）
├── docs/                     # DEVELOPMENT.md（改代码前必读）
└── LICENSE                   # MIT
```

### references/ 方法论模块

| 文件 | 管什么 |
|---|---|
| `office-env.md` | environment 唯一来源：Word/WPS/未知 × 联动/静态 → 生成路径与刷新方式 |
| `gotchas.md` | 反面教材库（交付前、改工具前必读） |
| `academic-content.md` | 内容方法论：选题 / 论证 / 方法 / 讨论 |
| `format-layout.md` | 表格字体、图题表题位置、目录与页码刷新、python-docx 要点 |
| `citation-refs.md` | 引用标注、参考文献格式、诚信红线、终稿校验 |
| `cnki-workflow.md` | 知网联动文献工作流、MCP 部署与故障、透明保险丝 |
| `review-writing.md` | 综述写作方法论 |
| `humanizer-academic.md` | 去 AI 味：A/B 档阈值（唯一来源）、分级禁用词、改写方向 |
| `ai-detector.md` | AI 味量化评分脚本说明 |
| `plagiarism-workflow.md` | 查重全周期工作流 |
| `engineering-formula-format.md` | 机械类公式 / 公差格式 |
| `gbt-7713-2-appendix-b.md` | GB/T 7713.2-2022 附录 B（发表用） |

### tools/ 干活的手脚

| 脚本 | 作用 |
|---|---|
| `ref_numberizer.py` | 占位引用法 → 顺序编号自动分配（终结 [1,2,5,4,3] 惨案） |
| `ai_detector.py` | AI 味量化评分（`--mode thesis` / `--mode course` 两档） |
| `check_docx.py` | 终稿校验：引用编号 / 版本 / 结构 |
| `md_to_docx.py` | 通用 markdown → docx 生成器（`--template word\|standard\|<校模板>`） |
| `toc_refresher.py` | 目录 / 域自动刷新（Word COM） |
| `wps_cross_refs.py` | WPS/Word 通用：书签 + REF 域交叉引用联动 |
| `wps_link_refs.py` | 参考文献书签 + 超链接跳转 |
| `wps_refresh_fields.js` | WPS 一键域全量刷新宏（Ctrl+A → 跑宏） |

## 🚀 三段式工作流（技能强制）

```
① 询问   文档类型 / 篇幅 / 署名 / 文献需求 / 要素清单 / 去AI味档位 / 参考文献排版 /
         办公软件环境 / 引用联动效果 / 章节分页 —— 未问完，不进入 ②
② 工作   文献：知网 MCP 主路径 + 透明保险丝（降级显式标记）
         生成：先读环境（装了什么软件=能力）→ 决定域联动 / COM 刷新路径
         去AI味：按①确认的档位硬约束写作
③ 复核   引用编号校验 / AI味评分 / 查重自检 —— 任一 FAIL 回 ② 重跑
         → 交付说明 + 清理临时文件
```

**三段式铁律**：① 没问完不许动工；要素规范不确定**宁问勿猜**；复核不过**不出货**。

## 适用文档类型

- 中文论文、研究报告、文献综述、课程报告、课程设计说明书
- 本科毕业论文（含教育部抽检应对、学位论文组成部分、声明/致谢红线）

## 依赖与自检

| 组件 | 用途 | 安装 |
|---|---|---|
| Python 3.10+ | 工具脚本 / cnki MCP 运行环境 | 系统安装 |
| `cnki-mcp-server` | 知网检索 MCP 服务器 | `pip install cnki-mcp-server` |
| Playwright + Chromium | 浏览器自动化（知网要真浏览器） | `pip install playwright && playwright install chromium` |

Agent 加载后**优先自检**：能列出 `mcp__cnki__*` 工具 → 走知网流程；为空 → 主动询问配置，绝不静默跳过。MCP 需**重启 dsh 桌面应用**才加载。

## 规范优先级

- **引用格式** → GB/T 7714-2025（2026-07-01 实施，取代 2015）
- **文档结构** → GB/T 7713.1-2025（2026-02 实施，取代 2006）
- **版式** → **不设通行值**：有校发模板用校发模板，没有用 Word 默认。仅两条硬要求：表格字体（表头黑体五号 / 内容宋体五号 / 西文 Times New Roman）、图题在图下表题在表上

优先级：**学校模板 > 国标明文 > Word 默认**。

> ⚠️ 技能已按 7714-2025 著录；校内模板按旧版衍生时以校为准。

## 常见问题（FAQ）

**Q: 知网 MCP 崩了会卡死吗？**
不会。自动降级公开渠道（检索式仿知网），并且**显式标记** `source_degraded`，交付时列出「待核对项」，绝不静默损失保真。

**Q: 参考文献可以编吗？**
绝对不行（红线焊死）。每条引用先核实、有溯源凭证，安全来源优先。抽检每年咬人，别赌。

**Q: 引用编号乱序 / 跳号？**
内置占位引用法 + `ref_numberizer.py` 自动分配，交稿前 `check_docx.py` 兜底，乱序根本出不了厂。

**Q: 各校排版不一样？**
技能不猜版式：默认给 Word 默认版式，你给校发模板就按校模板生成（`--template <路径>`）。它只坚持两条内容层硬要求——表格字体、图题表题位置。

**Q: 已知坑？**
- `sort="被引"` 在当前知网前端可能不生效 → 改 `sort="综合"` 或逐条 `get_paper_detail`
- 知网前端改版会让选择器失效 → 显式降级公开渠道再 `pip install -U cnki-mcp-server`

## 反面教材（踩过的坑，绝不复犯）

全部 11 条坑与正确做法见 **[references/gotchas.md](references/gotchas.md)**——交付前扫一遍，改 `tools/` 前必读。

（单一来源，此处不再复制表格：同一张表写两处，改一处忘一处就是下一个坑。）

## 开发 / 贡献

> 🛠 想在代码层面迭代这套系统？先读 **[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)**——架构图、模块定位表、迭代流程、数据一致性陷阱全覆盖，读完就知道该改哪个文件、怎么验证不翻车。

- 技能格式：dsh skill（frontmatter：`name / description / version / tags / related_skills`）
- 版本号在 `SKILL.md` frontmatter 的 `version` 字段，与 git tag / Release 对齐
- 改动后建议用 dsh 桌面应用实际加载验证

## ⚠️ 安装提示（防呆）

**安装只复制技能本体**：`SKILL.md` + 它实际引用的 `references/`、`tools/`、`templates/`。
**不要把整个仓库解压进技能目录**——多余的 `.md` 会被 agent 加载扫进上下文，污染指令、浪费 token。

## License

[MIT](LICENSE) © buhuikongpan
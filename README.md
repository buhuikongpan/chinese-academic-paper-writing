# chinese-academic-paper-writing

中文论文 / 研究报告 / 本科毕业论文写作规范技能（pi Agent Skill）。

面向 AI Agent 的中文学术写作工作流：文献引用遵循 **GB/T 7714-2025**，文档结构参考 **GB/T 7713.1-2025**，内置**知网联动文献工作流**（cnki MCP 检索 / 核实 / 引用格式化，公开渠道兜底）与**去 AI 味质检**。

> 本仓库是 pi 的 skill 定义（`SKILL.md` + `references/`），可直接放入 `~/.pi/agent/skills/chinese-academic-paper-writing/` 使用。

## 仓库文件清单

| 路径 | 说明 |
|---|---|
| `SKILL.md` | 技能主文件（v6.2.0）：触发条件、自检、三段式工作流、排版规范、引用标注、文献诚信红线、错误检查清单 |
| `references/ai-detector.md` | AI 味评分脚本（五项指标）与去 AI 腔调指南 |
| `references/cnki-workflow.md` | 知网联动文献工作流：MCP 调用链、检索式、核实流程、GB/T 7714 导出、附录脚本 |
| `references/engineering-formula-format.md` | 工程类文档公式格式规范 |
| `references/gbt-7713-2-appendix-b.md` | GB/T 7713.2-2022 附录 B 摘要格式 |
| `references/humanizer-academic.md` | 学术文本人性化改写策略 |
| `references/onnx-model-preprocessing.md` | AI 检测模型预处理参数（onnx） |
| `references/plagiarism-workflow.md` | 查重自检工作流：引用标注率、连续重复控制 |
| `LICENSE` | MIT 许可证 |
| `.gitignore` | 排除临时/环境文件 |

## 适用文档类型

- 中文论文、研究报告、文献综述、课程报告、课程设计说明书
- 本科毕业论文（含教育部抽检制度应对、学位论文组成部分）

## 环境依赖与设置

| 组件 | 用途 | 安装命令 |
|---|---|---|
| Python 3.10+ | cnki MCP 运行环境 | 系统安装 |
| `cnki-mcp-server` | 知网检索 MCP 服务器 | `pip install cnki-mcp-server` |
| Playwright + Chromium | 浏览器自动化（知网需真浏览器） | `pip install playwright && playwright install chromium` |
| anysearch 技能 | 公开检索兜底（cnki MCP 不可用时） | 见 anysearch 技能文档 |

**cnki MCP 注册**：编辑 `~/.pi/agent/mcp.json`，在 `mcpServers` 追加：

```json
{
  "mcpServers": {
    "cnki": {
      "command": "<python绝对路径>",
      "args": ["-m", "cnki_mcp"]
    }
  }
}
```

配置后**必须重启 pi 桌面应用**（MCP 在启动时加载）。

### 自检命令（Agent 加载技能后执行）

```
mcp({server: "cnki"})        # 应列出 11 个工具；为空则降级公开渠道
mcp({search: "cnki"})        # 同上（别名检索）
```

工具清单：`search_cnki` / `get_paper_detail` / `find_best_match` / `export_gbt7714` / `format_citation` 等（11 个）。

## 五步写作流程总纲（强制执行）

1. **需求澄清**：文档类型、篇幅、署名、文献提供/预检索、办公软件环境（装了什么软件 → 决定能否 COM 自动刷新，不确定可只读自动探测：Word / WPS / 都不确定）与引用联动效果（① 全自动联动：增删文献编号与目录页码自动同步 + Ctrl+单击可跳转 / ② 纯静态：交 PDF、打印最稳）
2. **文献工作流**（§6.4）：预检索 → 初筛 → 候选表交用户确认锁定文献池 → 占位引用法写作 → 终稿核实
3. **生成**：TOC 域 + REF 域引用联动（REF 带 `\h`，编号同步 + Ctrl+单击跳转一体）；装有 Word（含双装）用 COM 刷新；仅 WPS → `wps_cross_refs.py` 生成 REF 域（+updateFields 打开自动更新）+ `wps_refresh_fields.js` 宏，或用户选纯静态则不生成域
4. **终稿校验**（全部必跑，FAIL 修复后重跑）：引用编号脚本、AI 味评分五项指标、查重自检
5. **交付**：交付说明（F9 刷新提醒、待知网核对项、以学校模板为准）+ 清理临时文件

## 常见问题（FAQ）

**Q: 知网 MCP 不可用会阻塞写作吗？**
不会。自动降级到公开渠道（anysearch 检索，检索式仿知网），并告知用户"知网插件未生效"。

**Q: 参考文献可以编造吗？**
绝对不行（§6.1 红线）。每次引用前必须核实，安全来源优先。

**Q: 引用编号乱序/跳号怎么办？**
技能内置编号强制管理（§4.4）与终稿自动校验脚本（§4.5），生成 docx 后必须运行。

**Q: 各校排版规范不同怎么办？**
技能汇总的是高校通行做法（非国标硬性规定）；本科毕业论文模式以所在院校最新规范为准。

**Q: 已知问题？**
- `sort="被引"` 在当前知网前端可能不生效（实测返回最新文献）→ 改用 `sort="综合"` 或逐条 `get_paper_detail`
- 知网前端改版会导致选择器失效（最后验证 2025-05-25）→ 先降级公开渠道，再 `pip install -U cnki-mcp-server`

## 常见错误矩阵

| 错误 | 症状 | 修复 |
|---|---|---|
| 章节编号用"X" | 目录/编号混乱 | 按 §12.1 用规范编号体系 |
| 参考文献不在文末 | 不符合结构要求 | 移到文档末尾（§12.2） |
| 西文/数字与中文同字体 | 排版不达标 | 中西文分字体设置（§12.4） |
| 直接操作 docx XML | 文档损坏 | 通过 python-docx / Word API 操作（§12.5） |
| 中文数字编号体系不一致 | 目录与正文对不上 | 统一编号体系（§12.6） |
| 引用未上标 | 格式不合格 | 全部引用必须上标（§4.3） |

## 开发 / 贡献

- 技能格式：pi skill（frontmatter：name / description / version / tags / related_skills）
- 修改后建议用 pi 桌面应用实际加载验证
- 版本号：`SKILL.md` frontmatter 中的 `version` 字段

## License

[MIT](LICENSE) © buhuikongpan

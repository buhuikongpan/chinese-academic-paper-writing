# 知网联动文献工作流（CNKI Workflow）

> 本文档是 SKILL.md 中「知网联动文献工作流」章节的详细执行规范。
> 版本：v3.0 ｜ 适用范围：所有中文论文/报告/毕业论文写作，文献部分一律走此流程。

---

## 0. 首次调用配置 cnki MCP（对应 SKILL.md 自检：先询问，不静默跳过）

目标：首次调用技能时检测 cnki MCP 是否可用；不可用则**主动询问用户**是否配置，**同意才动手**，绝不静默自动配或直接降级。

```
检测 mcp 是否可用
  ├─ 可用 → 正常走知网流程
  └─ 不可用 → 先判定「是否已就绪」：
       已就绪 → 只询问/提示「重启桌面应用即生效」，请用户重启后再试；
       缺依赖 → 询问用户「是否要我自动配置」：
         同意 → ① pip install cnki-mcp-server ∧ ② playwright install chromium
                ③ 备份并写入 MCP 配置（见下「两种宿主」）
                ④ 明确告知需重启桌面应用，本次会话先降级公开渠道
         拒绝 / 失败 → 降级公开渠道（用户知情后的降级，非静默跳过）
```

**两种宿主，写配置的位置不同（先确认宿主）**：

| 宿主 | 配置位置 | 说明 |
|---|---|---|
| **dsh**（deepseek-harness / web GUI） | `~/.dsh/profiles/web/cordis.patch.yml` | 用 `@deepseek-ai/dsh-mcp-client` 插件实例；工具名 `mcp__cnki__<rawName>`（如 `mcp__cnki__search_cnki`） |
| **pi**（旧系统） | `~/.pi/agent/mcp.json` | 用 `{"mcpServers":{"cnki":{...}}}`；工具名即 `search_cnki` 等裸名 |

**dsh 式配置（当前建议）**：在 `~/.dsh/profiles/web/cordis.patch.yml` 追加：
```yaml
- insert:
    - id: mcp-cnki
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: cnki
        transport: stdio
        command: C:/.../Python311/python.exe
        args: ['-m', 'cnki_mcp']
        env: {}
        failOnStartupError: false
```

**判定「已就绪」的检查清单**：
- [ ] dsh：`~/.dsh/profiles/web/cordis.patch.yml` 含 `dsh-mcp-client` 的 cnki 实例 / pi：`~/.pi/agent/mcp.json` 含 `cnki` 条目，命令指向可运行 python
- [ ] `python -c "import cnki_mcp"` 成功（cnki-mcp-server 已装）
- [ ] Chromium 已装：`AppData\Local\ms-playwright\chromium-*` 存在
- [ ] 用 MCP stdio 客户端连服务器能 `initialize` 并 `list_tools`（关键验证，见下）

**关键独立验证（不依赖 dsh 加载）**：用 mcp 库直连服务器确认它真能初始化并列出工具：
```python
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
async def main():
    p = StdioServerParameters(command=r"C:/.../Python311/python.exe", args=["-m","cnki_mcp"])
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print([t.name for t in (await s.list_tools()).tools])
asyncio.run(main())
```
> 实测：Python311 下 cnki_mcp 能 initialize 并列出 11 个工具（search_cnki / get_paper_detail / find_best_match / export_gbt7714 / format_citation / browse_journals / export_papers / download_paper / download_papers / read_pdf_meta / check_cnki_login）。

> ⚠️ **升级即丢**：`export_gbt7714` 与全文下载工具均为本地补丁，直接改在 `site-packages/cnki_mcp/`。
> `pip install -U cnki-mcp-server` 会全部覆盖。备份与重打步骤见
> `tools/cnki_mcp_patches/README.md`；升级后必须重打并重新验证工具数。

> ⚠️ 本轮已知坑：环境中若有 Python311 + Python312 双解释器，`python` 可能解析到 312 而所有包装在 311——先统一到包最全的 311（或让 mcp.json 用 311 绝对路径），再验证。

---

## 1. 文献生命周期总览

```
选题确认
  │
  ▼
① 知网预检索（近10年，MCP 优先 / 公开渠道兜底）
  │
  ▼
② 初筛（期刊分级 + 被引 + 年份 + 资源类型）→ 候选文献池
  │
  ▼
③ 候选文献表交用户确认（增删改）
  │
  ▼
④ 写作（只从文献池引用，编号按首次出现顺序，维护编号映射表）
  │
  ▼
⑤ 终稿核实（find_best_match / 公开检索逐条验证，查不到即删）
```

**铁律：未经核实（检索得到、有出处）的文献一律不写入。** 宁缺毋滥。

---

## 2. 第一步：知网预检索

### 2.1 工具优先级

| 优先级 | 工具 | 说明 |
|--------|------|------|
| 1 | cnki MCP（`search_cnki` 等） | 真知网检索，能拿被引量/下载量/知网链接，**首选** |
| 2 | 公开渠道检索兜底 | MCP 不可用/未配置/被反爬拦截/验证码时启用，检索式仿知网（用当前环境可用的搜索能力） |
| 3 | 用户配合操作 | 让用户登录知网粘贴搜索结果（最后手段，仅在以上都失败时） |

### 2.2 cnki MCP 检索参数规范

```
第1轮 search_cnki(
  query       = 选题核心词
  search_type = "主题"
  sort        = "综合"
  pages       = 2-3
)                                    # 拿最新研究
第2轮 search_cnki(
  query       = "核心词 综述" / "核心词 研究进展" / "核心词 现状与展望"
  search_type = "篇名"
  sort        = "综合"
  pages       = 2
)                                    # 综述导向，高价值文献主来源
第3轮（可选）search_cnki(
  query       = 具体技术点 / 经典文献核实
  search_type = "篇名"
)                                    # 补经典、核实用
```

> ⚠️ **已知问题（2026-08 实测）**：知网前端当前 `sort`（被引/综合/发表时间）多数不生效，返回结果按最新发表排列且被引量常为 0。因此**不要依赖排序筛高被引**，改用「综述导向检索」+ 人工看被引列；个别文献需要真实被引时用 `get_paper_detail` 获取。

**检索式设计（预检索阶段）：**

| 选题类型 | 推荐检索式 | 说明 |
|----------|-----------|------|
| 工程技术类 | `选题核心词 AND 关键技术词`，如 "智能制造 AND 数字孪生" | 主题检索，召回高 |
| 管理/社科类 | 核心概念 + 领域限定词，如 "数字化转型 AND 制造业" | 分概念检索再合并 |
| 学位论文参考 | 用"篇名"检索：`核心词`，筛选硕士/博士论文 | 硕博论文综述质量高 |
| 精确核实 | 用"篇名"检索完整题名 | 核实专用，见 §5 |

**资源类型策略：**
- 预检索阶段：期刊 + 学位论文都要（学位论文的文献综述和参考文献列表是金矿）
- 期刊：优先北大核心/CSSCI/CSCD（见 §3.1 期刊分级）
- 学位论文：优先 985/211 高校

### 2.3 兜底：公开渠道检索（MCP 不可用时）

知网被反爬/验证码拦截时，切换公开渠道，**检索式按知网习惯设计**：

```
示例（工程技术类选题）：
  query = "智能制造 数字孪生 研究"      # 主题词组合
  query = "数字孪生 车间 综述"          # 找综述文献
  query = "《题名》 作者名"             # 核实文献是否存在
```

公开渠道优先级：百度学术 > 万方 > 维普 > 谷歌学术镜像 > Crossref（外文）。

**兜底模式的局限（必须向用户说明）：**
- 拿不到知网被引量/下载量 → 用百度学术被引代替（若能抓到）
- 检索结果不含知网 URL → 溯源凭证用公开页面 URL
- 疑似知网独有资源 → 标记"需用户在校内知网确认"

### 2.4 预检索产出物

每篇候选文献必须记录以下字段（Markdown 表格交用户）：

| 字段 | 说明 |
|------|------|
| 题名 | 完整题名 |
| 作者 | 前3人 |
| 来源 | 期刊名/学校名 |
| 年份 | 发表年 |
| 期刊级别 | 核心/CSSCI/普通（见 §3.1） |
| 被引 | 知网被引量（详情页可得时） |
| 类型 | 期刊[J]/学位论文[D]/会议[C]/报告[R] |
| 溯源 | 知网 URL 或公开页面 URL |
| 初筛结论 | 纳入/剔除+理由 |

### 2.5 详情补全（按需，勿全部调用）

检索结果已含题名/作者/来源/年份的文献，**直接著录即可，不必全部 `get_paper_detail`**。仅以下情况调用详情（并行 3-4 个）：
1. **缺卷期页码**的核心引文（GB/T 7714 期刊条目必须有卷(期):页码）
2. 需要被引量判断影响力时
3. 需要摘要支撑综述写作时（综述段落的“述”需要真实摘要素材）

**在线优先出版（网络首发）文献处理：**
- 一律按 GB/T 7714 电子资源 `[J/OL]` 完整著录：`作者.题名[J/OL].刊名,页码[引用日期].urlid链接`。缺卷期页码时，**用 `export_gbt7714` 一键取知网官方引文补齐**（自动含 `[J/OL]`+页码+引用日期+`link.cnki.net` 链接）。
- ⚠️ **严禁自创括号标注**：不在正文/参考文献中出现「（卷期页码待核）」「（网络首发）」等——GB/T 7714 无此著录要素（见 SKILL 反面教材 #3）。
- 首发日期与正式出版年份可能不同 → **著录以详情页正式出版信息为准**；缺失/存疑字段写入交付「待知网核对」清单（清单在交付说明里，**不进正文著录**）。
- 详情页返回空（页面未抓到）→ 重试一次；仍空则按检索信息著录，把缺字段登记到交付「待知网核对」清单，**不虚构卷期页码**。

---

## 2.6 全文下载（PDF / CAJ）

**何时下载**：候选文献池锁定后（§3.4）、动笔前。目的是拿到正文而不只是检索条目——综述里的"评"要基于真实内容，不能隔着标题写。

**硬前提**：知网全文下载必须有登录态且账号有权限（学校机构 IP / 机构账号 / 个人已购）。
`~/.cnki_profile` 首次使用要登录一次，之后长期免登。**没权限就下不了，这是账号问题不是工具问题。**

### 2.6.1 单篇

```
download_paper(url=<详情页URL>, prefer="auto", out_dir="")
```

- 成功返回 `{ok, path, bytes, format, meta}`，`meta` 含 title/authors/source/year/volume/issue/pages/doi
- `meta` 是**从详情页当场读的**，比 PDF 内嵌元数据可靠，可直接用作著录核对（配合 §6 导出规则）
- 失败返回 `{isError, error}`；需登录返回 `{isError, need_login, error}`
- 默认保存到 `~/Downloads/cnki_papers`

### 2.6.2 批量（文献池）

```
download_papers(papers=<search_cnki 结果的 papers 数组 JSON>, interval_sec=0)
```

- 一次启动浏览器，逐篇下，**篇间随机 8–15 秒**防风控（`interval_sec=0` 即默认）
- 中途登录失效会暂停等待用户在弹窗内登录；超时则剩余标 `skipped`
- 返回 `files[] / failures[] / skipped_items[]`
- 有失败/跳过项时，会自动落盘 `<out_dir>/待下载清单.txt`（每行 `URL\t题名\t原因`），方便换环境重跑
- **`failures` / `skipped_items` 不删文献**，写进交付的「待人工获取」清单

### 2.6.3 格式与文件

| 情况 | 行为 |
|---|---|
| `prefer="auto"`（默认） | 先 PDF，页面无 PDF 按钮再 CAJ |
| 只有 CAJ（老文献、部分学位论文） | 返回 `format=caj`，需 CAJViewer 打开；`read_pdf_meta` 无法解析 CAJ |
| 下载文件 < 10KB | 视为错误页 / 无权限占位页，**自动删除并报错** |
| 同名文件已存在 | 自动加 `_2`、`_3`，不覆盖 |

### 2.6.4 下载后取信息

```
read_pdf_meta(path=<pdf路径>, head_chars=600)
```

返回 `pages / pdf_title / pdf_author / first_page_head / citation_hint`。

| 字段 | 用途 |
|---|---|
| `first_page_head` | 首页文本（真实摘要开头，避免转述失真） |
| `citation_hint` | **官方「引用格式」（见下）** |
| `pages` / `bytes` | 确认下载完整（对比知网页面显示的页数） |

### 2.6.5 网络首发文献的白送福利：PDF 首页自带引用格式

知网**网络首发**论文的 PDF 首页会印：

```
《中国涂料》网络首发论文
题目： ...
作者： 蓝席建，孙葆森，侯文虎，吴晓明，何一芳，王银璐
收稿日期： 2026-04-29
网络首发日期： 2026-11-30
引用格式： 蓝席建，孙葆森，侯文虎，吴晓明，何一芳，王银璐．宁波涂料与涂装行业
“十四五”发展回顾及“十五五”展望[J/OL]．中国涂料. https://link.cnki.net/urlid/11.3544.tq.20261130.1149.006
```

`read_pdf_meta().citation_hint` 会把这段“引用格式”抽出来（已去除尾部说明段落）。

**这是网络首发文献最好的著录来源**：
- 比点“引用”按钮稳——不触发验证码、不需额外交互
- 自带 `[J/OL]` + `link.cnki.net/urlid` 或 DOI，正好是 GB/T 7714 网络首发的必需元素
- 还需要人工洗一遍：全角句号 `．` → 半角 `.`，作者超 3 人加“等”，按 §6.1/§6.2 规则

**非网络首发文献没有这段**，`citation_hint` 为空，此时才用 `export_gbt7714`。

### 2.6.6 红线

- **下载失败 ≠ 文献不存在**：权限/网络问题不能当删除文献的理由，只能标"待人工获取"
- **不把 PDF 正文整段搬进论文**：查重红线，见 §8
- **不压缩下载间隔**：知网有频控，别为了快把 `interval_sec` 设成 1，触发风控后整批都难办
- **验证码/登录弹窗要等用户**：不要绕过，也不要静默重试

### 2.6.7 登录自检与专用登录窗口

```
check_cnki_login()   →   {logged_in: true/false}
cnki_login()         →   拉起专用登录窗口，等你登录并持久化
```

> ⚠️ **最大的坑：在普通浏览器（Chrome/Edge）里登录完全无效。**
> 工具用的是 Playwright 独立 Chromium 用户目录 `~/.cnki_profile`，与日常浏览器隔离，
> 读不到你的 cookie。必须用 `cnki_login()`（或 `tools/cnki_login.py`）弹出的**那个窗口**登录。
> 实测：登录成功后 `~/.cnki_profile` 会出现 `Ecp_LoginStuts`（含 `UserName` 与
> `ShowName: 机构名`）、`c_m_LinID`、`cas.<学校>.edu.cn` 等 cookie。
> 未登录时这个 cookie 根本不存在——所以“cookie 库里没有 `Ecp_LoginStuts`”就是未登录。

登录一次长期免登（实测有效期约 1 个月）。`logged_in=false` 时停下来请用户登录，
**不要反复重试下载**。

### 2.6.8 没有权限时怎么做（未连校园网 / 无机构账号）

这是**常见状态**，不是异常。正确处理：

1. 先跑 `check_cnki_login`，确认到底缺什么
2. **不要反复重试下载**——每次都会失败，白耗时间还可能触发知网风控
3. 候选表保留知网详情页 URL，写作阶段**不依赖全文**，只靠检索条目 + 摘要
4. 批量时 `skipped_items` 自动汇成 `待下载清单.txt`，交给用户在校园网环境拿着清单重跑 `download_papers`
5. **交付说明里必须写明「全文未下载，待校园网环境补取」**——不能让用户误以为全文已核实

> ⚠️ 全文未下载 ≠ 文献可以编造。著录信息仍须过 §5 核实（检索得到 + 有溯源 URL），
> 只是“没读过正文”的引述要更保守，不要写具体实验数字或结论细节。

### 2.6.9 验证状态（交付前看这一行）

| 环节 | 状态 |
|---|---|
| 详情页打开、`#pdfDown` / `#cajDown` 定位 | ✅ 实测 |
| 无登录态 → 跳 `login.cnki.net` → `need_login` 判定 | ✅ 实测 |
| 登录态识别（`Ecp_LoginStuts.UserName` 非空） | ✅ 实测（哈工程机构账号） |
| **登录后真正下载到 PDF** | ✅ 实测：566KB/7页、1.6MB/10页、1.2MB/16页、1.5MB/22页 |
| 元数据提取（题名/作者/刊/年卷期页） | ✅ 实测：`机床与液压 2026,54(21):57-66` 全字段正确 |
| `citation_hint`（网络首发首页引用格式） | ✅ 实测两篇均抽取成功 |
| 批量下载 + 间隔 + 待下载清单 | ✅ 实测 2/2 成功，间隔生效 |
| 文件名清洗（去 `附视频`、非法字符、超长） | ✅ 实测 |

已知边界：
- 网络首发文献的 `year/volume/issue/pages` 为空是**正确行为**（知网本身就没这些字段），用 `citation_hint` 补
- CAJ 分支的**落盘**未单独实测（当前测试的文献都有 PDF，没走到 CAJ 分支）
- 未登录且无权限时必然下不了，这是账号/网络问题

---

## 3. 第二步：初筛规则（优秀研究生标准）

### 3.1 期刊质量分级（国内语境）

| 级别 | 说明 | 取舍 |
|------|------|------|
| A+ | SCI/EI 收录、中科院一区/二区 | 有则必纳（但外文默认不引，见 §4） |
| A | 北大核心、CSSCI（南大核心）、CSCD | **优先纳入**，文献池主力 |
| B | 高校学报、普通统计源期刊 | 适量纳入（补齐研究脉络） |
| C | 普通期刊、增刊、无刊号"水刊" | **剔除**，除非用户坚持 |

> ⚠️ 判断期刊是否核心时**不要凭记忆猜**：拿不准的用 `browse_journals`（MCP）或公开检索确认该刊是否在最新版核心目录（北大核心 2023 版、CSSCI 2025-2026 目录等）。

### 3.2 年份策略

- 默认近 10 年；**近 5 年文献占比建议 ≥ 50%**（导师高频要求）
- 经典文献（奠基性理论/方法）不受年份限制，但每篇都要能说清"为什么老还值得引"
- 预检索排序："被引"轮拿经典 + "发表时间"轮拿最新，两轮合并去重

### 3.3 数量建议（按文档类型）

| 文档类型 | 参考文献量 | 结构建议 |
|----------|-----------|---------|
| 课程设计/开发报告 | 5-15 条 | 期刊为主，可含少量教材/标准 |
| 课程论文/综述 | 10-20 条 | 期刊为主 |
| 本科毕业论文 | 15-40 条 | 期刊 ≥70%，学位论文适量，近5年 ≥50% |

### 3.4 文献池锁定

- 初筛结果**必须交用户确认**（删除/增补/换文献）
- 用户确认后文献池锁定：写作阶段只从池中引用，**不得临时新增未核实的文献**
- 写作中发现必须补引 → 回到预检索流程补一篇核实的，再入池

---

## 4. 外文文献默认策略

**默认不主动引外文文献。** 以下情况才引入：
- 用户明确要求（如导师要求国际研究现状）
- 选题核心理论源自国外（如某项国外提出理论），且中文文献无法完整覆盖

引入时限制：
- 数量 ≤ 参考文献总量的 20%（毕业论文 ≤ 5 条外文）
- 必须核实：Crossref / 谷歌学术 / 知网外文库 / 百度学术能检索到
- 外文著录必须符合 GB/T 7714-2025 西文规则（见 §6.2）

---

## 5. 第五步：文献核实协议

**每篇参考文献写入前必须过核实。** 核实 = 检索得到该文献真实存在、信息一致。

### 5.1 核实路径（按优先级）

| 来源 | 核实方式 | 判定 |
|------|---------|------|
| 知网（MCP） | `find_best_match(完整题名)` 或 `search_cnki(题名, search_type="篇名")` | 题名匹配 + 作者/年份一致 → 通过 |
| 知网（用户配合） | 用户登录知网按题名检索 | 用户反馈"搜到了" → 通过 |
| 公开渠道 | 公开渠道搜 `题名 作者` | 出现于百度学术/万方/维普/期刊官网 → 通过 |
| 外文 | Crossref / 谷歌学术 / 期刊官网 | DOI 或题名+作者匹配 → 通过 |
| 政府文件 | 政府官网/国务院官网 | 能打开原文 → 通过 |

### 5.2 判定规则

- **通过** → 记录溯源凭证（URL），可写入
- **存疑**（题名对但卷期页码对不上）→ 标记"信息存疑"，写入交付「待知网核对」清单，优先以检索结果为准确认（**争议字段只进清单，不在正文著录里加自创标注**）
- **查不到** → 删除该文献，正文对应调整；向用户说明

### 5.3 被引量信息的使用

- 被引量高 → 该文献影响力大，综述中可作重点评述
- 被引量低且年份新 → 可能为新发表文献，正常
- 被引量低且年份老 → 警惕（水刊/无价值文献），优先剔除

---

## 6. 知网导出文本处理规则

用户粘贴知网「导出与分析」的文献列表时：**知网导出的就是标准格式，直接照抄使用，不要自行“美化”加空格**（知网导出 = 紧凑无空格风格，详见 `gotchas.md`「文献加空格美化」）。仅下列情况需人工处理：

### 6.1 常见处理对照表

| # | 情况 | 处理 |
|---|------|------|
| 1 | `张三,李四,王五,等.` 作者多于3人 | ✅ 已正确（前3人+等），不动 |
| 2 | 作者仅1人时带“等” | 去掉“等” |
| 3 | 网络首发带 `[J/OL]` + 页码(1-32) + 引用日期 + urlid URL | ✅ **正确格式，保留**（这是网络首发的标准著录，不是错误） |
| 4 | 英文题名全大写/全小写 | 改为首词大写其余小写（专有名词除外） |
| 5 | 学位论文缺城市 | 补城市：`作者. 题名[D]. 城市: 学校, 年份.` |
| 6 | 英文作者姓在前后置 | 姓在前：`Einstein A.`（2025：姓氏首字母大写，非全大写） |
| 7 | 超过3人作者全列 | 只列前3，第4人起用“等”/“et al.” |
| 8 | 已正式刊出的文献仍带 `[J/OL]` 和网址 | 改为 `[J]` + 卷(期):页码，去网址 |

### 6.2 西文文献著录规则（GB/T 7714-2025）

- **著者**：姓在前、名缩写在后，姓后不加逗号；`Einstein A.` / `Smith J K.`（多字名缩写时可连写）——全篇一致即可。⚠️ **2025 版：西文姓氏首字母大写、其余小写**（2015 版曾要求全大写 `EINSTEIN A`；知网旧库导出可能仍是大写，清洗时改为 `Einstein A`）；汉语拼音人名：姓全大写、名取拼音首字母（`Li Jiangning` → `LI J N`）
- **多著者**：列前3人，之后 `, et al.`
- **题名**：首词首字母大写，其余小写（专有名词、缩写除外）
- **期刊名**：可全称或 ISO 缩写，全篇统一一种
- **示例**：
  ```
  Grieves M, Vickers J. Digital twin: mitigating unpredictable, undesirable emergent behavior in complex systems[M]//Kahlen F J, Flumerfelt S, Alves A. Transdisciplinary perspectives on complex systems. Cham: Springer, 2017: 85-113.
  ```

### 6.3 学位论文 [D] 格式

```
作者. 题名[D]. 城市: 学校, 年份.
例：王某某. 基于数字孪生的车间调度优化研究[D]. 武汉: 华中科技大学, 2023.
```
（城市为学校所在地；知网导出若无城市则补）

---

## 7. 综述写作辅助（研究生水平）

### 7.1 三种组织方式（按选题性质选一种为主）

| 方式 | 适用 | 结构 |
|------|------|------|
| 按时间线 | 技术/方法演进类选题 | 早期探索 → 发展阶段 → 近年突破 |
| 按流派/观点 | 存在争论的选题 | 观点A及支持者 → 观点B及支持者 → 争论焦点与评析 |
| 按主题/维度 | 覆盖面广的选题 | 维度1 → 维度2 → 维度3，各维度下再按时间或观点 |

### 7.2 段落写法："述"+"评"结构

每个综述段落 = 述（谁做了什么/结论是什么）+ 评（贡献/局限/争议/关联）：

```
❌ 流水账反例：
"张三研究了A问题[1]。李四研究了B问题[2]。王五研究了C问题[3]。"

✅ 研究生水平正例：
"围绕数字孪生车间建模，早期研究集中于单设备级仿真[1]，其后逐步扩展到产线级
集成[2-3]，但已有工作大多假设数据质量稳定，对现场数据缺失场景的鲁棒性考虑
不足，这也是本文拟解决的问题。"
```

- 多篇文献支撑同一结论 → 连续编号 `[2-3]`，不要每句一个文献
- 每个小节结尾有小结句（该维度的现状总结）
- 综述结尾必须有**研究空白（gap）段**：指出已有研究不足 → 引出本文选题

### 7.3 引用密度

- 综述章节是全文中引用密度最高的部分，**几乎每句都要有出处**
- 无出处的主观论断不得出现在综述中（那是"我的观点"而非"研究现状"）

### 7.4 学位论文综述的额外要求

- 学位论文综述需分**国内外研究现状**（部分高校要求分开写）
- 国外部分若外文文献不足 → 用国内学者对国外研究的介绍性文献过渡，并向用户说明外文文献缺口

---

## 8. 查重与 AIGC 检测（国内环境）

### 8.1 知网查重认知

- 知网查重按**连续 13 字符**相似判定标红（本科版 CNKI 系统）
- 检测报告分：总文字复制比、去除引用复制比、去除本人文献复制比
- **规范引用**（正确标注上标）的句子会被识别为"引用"，计入引用率、不计入抄袭率——**正确标注本身就能降重**

### 8.2 合理降重（合规手段）

| 手段 | 说明 |
|------|------|
| 规范引用标注 | 上标 + 引文准确，知网识别为引用 |
| 改写替代摘抄 | 用自己的话转述他人观点（paraphrase） |
| 控制连续重复 | 单处连续相同文字 ≤ 20 字 |
| 调整句式结构 | 换主谓顺序、拆长句、改主动被动 |
| 数据真实呈现 | 实验/调研数据必须真实，用图表呈现降低文字重复 |

### 8.3 ⚠️ 学术诚信红线（技能强制）

- **禁止**教用户规避查重的作弊手段（改字符、插空格、截图代替文字等）——一经发现即拒绝
- **禁止**教用户规避 AIGC 检测的作弊手段
- 正确路径：规范引用 + 真实数据 + 人工深度修改 + 诚实标注 AI 辅助
- 如用户要求"帮我躲查重"，明确拒绝并解释风险（抽检直接挂钩、后果严重）

### 8.4 AIGC 检测认知

- 知网 AIGC 检测（AIGC 疑似率）与"去 AI 味"直接相关，遵循 `references/humanizer-academic.md` 全部规则
- AIGC 检测报告为绿（低风险）/黄（中）/红（高风险）提示
- 合理流程：AI 辅助起草 → 用户人工深度修改（补充个人实践细节、真实数据、个性化表达）→ 自查去 AI 味 → 提交

---

## 9. MCP 工具速查（cnki 服务器）
| 工具 | 用途 | 关键参数 |
|------|------|---------|
| `search_cnki` | 检索文献 | query / search_type（主题、篇名、作者…）/ pages / sort（相关度、发表时间、被引、下载、综合） |
| `get_paper_detail` | 文献详情 | url（知网详情页链接）→ 含摘要/关键词/DOI/被引/下载/基金 |
| `find_best_match` | 核实文献 | query（完整题名）→ 返回最匹配的题名+URL |
| `export_gbt7714` | **知网官方引文（v3.3+ 新增）** | url（详情页）→ 自动点“引用”→点“复制”→读剪贴板，返回知网 GB/T 7714-2025 引文（含页码/引用日期/link.cnki 链接） |
| `format_citation` | 生成引文 | title/authors/source/year/volume/issue/pages/doi + style=`gbt7714` |
| `browse_journals` | 期刊查询 | action=list_categories / search_journals / recent_articles |
| `download_paper` | **单篇全文下载（v3.1 新增）** | url / out_dir / prefer=auto\|pdf\|caj / wait_login → 返回 path + meta |
| `download_papers` | **批量下载文献池（v3.1 新增）** | papers（search_cnki 的 papers JSON）/ interval_sec（0=随机8-15s） |
| `read_pdf_meta` | **本地 PDF 元数据（v3.1 新增）** | path → pages/pdf_title/pdf_author/first_page_head/**citation_hint**（网络首发首页引用格式） |
| `check_cnki_login` | **登录态自检（v3.1 新增）** | 无参 → logged_in；下载/引文导出失败先跑这个 |
| `cnki_login` | **专用登录窗口（v3.1 新增）** | 拉起 ~/.cnki_profile 的浏览器等你登录并持久化 |

**工具调用顺序（写作流程中）：**
1. 预检索：`search_cnki`（主题+综合排序 → 篇名+综述导向）
2. 详情补全：`get_paper_detail`（缺卷期页码时）
3. 核实：`find_best_match`（每条写入前）
4. **全文下载：`download_paper` / `download_papers`**（候选池锁定后，见 §2.6）
5. **引文获取（按优先级）**：
   - 已下载 PDF 且是网络首发 → `read_pdf_meta().citation_hint`（最稳，不触发验证码）
   - 其他情况 → `export_gbt7714`（点“引用”按钮拿官方引文）
6. 引文格式化兜底：`format_citation(style="gbt7714")`（仅当以上都不可用时）

> ⚠️ **export_gbt7714 使用注意**：
> - 使用有头浏览器 + 持久化 profile（`~/.cnki_profile`），**首次或验证码过期时会弹出浏览器窗口**，需用户手动完成一次安全验证，之后一段时间免验证（cookie 持久化）
> - 已加 `--no-proxy-server`：用户开加速器/代理时禁用代理直连，避免知网判定跨境导致频繁验证码
> - 频繁批量导出会触发知网频率风控（验证码）：**连续导出之间间隔 8-15 秒**，或单次会话内逐篇处理
> - 返回 `need_verify: true` 时提示用户完成验证码后重试

> ⚠️ MCP 不可用时的降级路径：search_cnki → 公开渠道检索 → 用户知网配合。
> ⚠️ 知网前端改版会导致选择器失效（本项目最后验证 2025-05-25），如遇报错先试公开渠道兜底，再尝试更新插件。
> ⚠️ **已知问题（2026-08 实测）**：`sort="被引"` 在当前知网前端可能不生效（实测返回的是最新发表文献、被引全为 0）。高被引筛选策略改为：`sort="综合"` 或多翻几页人工看被引列，或对候选文献逐条 `get_paper_detail` 获取真实被引量后再排序。

---

## 附录：他机部署完整步骤（给其他 agent/机器用）

### 前置检查

```bash
python --version        # 需 3.10+
pip show cnki-mcp-server  # 已装会显示版本
playwright --version    # 已装会显示版本
```

### 安装

```bash
pip install cnki-mcp-server
playwright install chromium   # 若 `playwright install` 失败，可指定镜像：
#   $env:PLAYWRIGHT_DOWNLOAD_HOST="https://npmmirror.com/mirrors/playwright"  (Windows PowerShell)
```

### 注册到 pi 的 MCP

编辑 `~/.pi/agent/mcp.json`（Windows: `C:/Users/Administrator/.pi/agent/mcp.json`）：

```json
{
  "mcpServers": {
    "cnki": {
      "command": "C:/Users/Administrator/AppData/Local/Programs/Python/Python311/python.exe",
      "args": ["-m", "cnki_mcp"]
    }
  }
}
```

> `command` 建议写 python 绝对路径（`where python` 查看），避免 PATH 里多个 Python 干扰。

### 生效与验证

1. **重启桌面应用**（MCP 配置在启动时加载，不热更新）
2. 验证：`mcp({server: "cnki"})` 应列出 11 个工具（含 download_paper / download_papers / read_pdf_meta / check_cnki_login）
3. 冒烟测试：`mcp({tool: "cnki_search_cnki", args: '{"query": "数字孪生", "sort": "综合", "pages": 1}'})` 应返回真实论文列表

### 常见故障

| 现象 | 原因 | 处理 |
|------|------|------|
| 工具列表为空 | 未重启 / mcp.json 写错 | 重启；检查 JSON 合法性与路径 |
| search_cnki 报错/返回空 | 知网反爬或前端改版 | 降级公开渠道检索；`pip install -U cnki-mcp-server` |
| 打开知网要求登录 | 未登录访问受限 | 用户在浏览器登录一次知网（插件复用 Chromium 登录态） |
| 被引全为 0 | sort=被引 未生效 | 用 sort=综合 + 详情页补被引 |
| 验证码弹窗 | 反爬 | 等待自动处理或降级公开渠道 |
| 下载报「需要登录」/ 点下载跳登录页 | `~/.cnki_profile` 无登录态 | 跑 `cnki_login`，在**弹出的那个窗口**里登录 |
| 明明登录了但工具说未登录 | 在普通 Chrome/Edge 里登录的 | 两者 profile 隔离，必须用 `cnki_login` 的专用窗口 |
| 下载报「来源应用不正确(01)」 | 直接 GET 了 `bar.cnki.net` 下载链接 | 已知限制：必须真实点击按钮，不能直连下载地址 |
| 下载到的是 HTML 页面 | 无全文权限 / 未登录 / 被频控拦 | 工具会按文件头识别并自动删除；换有权限的账号或校内 IP |
| 升级后 `download_paper` 消失 | `pip install -U` 覆盖了 site-packages 补丁 | 按 `tools/cnki_mcp_patches/README.md` 重打补丁 |
| 下载与引文导出同时调用报 profile 锁冲突 | Chromium 同 user_data_dir 不能双开 | 已用 `profile_lock.py` 串行化；若仍报错，说明改包时漏了该文件 |

---

## 附录2：终稿校验脚本（每次生成 docx 后必跑）

> 可执行脚本见 **`tools/check_docx.py`**（本附录保留源码示例供参考，实际运行用 tools/ 版本）。

保存为 `check_docx.py`，用 `python check_docx.py <文件路径>` 运行。检查项：引用编号递增、幽灵引用、字数、AI腔禁用词。**任一 FAIL 必须修复后重新生成。**

```python
# -*- coding: utf-8 -*-
import re, sys
from docx import Document

path = sys.argv[1] if len(sys.argv) > 1 else r"C:/path/to/report.docx"
doc = Document(path)
paras = [p.text for p in doc.paragraphs]

# 定位正文区间（起于第一章标题，止于参考文献）
start = next((i for i, t in enumerate(paras) if t.strip().startswith(('一、', '1 ', '1.', '第一章'))), 0)
end = next((i for i, t in enumerate(paras) if t.strip() == '参考文献'), len(paras))
body = ''.join(paras[start:end])

# 1. 引用编号首次出现顺序（严格递增连续）
order = []
for m in re.finditer(r'\[(\d+(?:[-,]\d+)*)\]', body):
    for part in m.group(1).split(','):
        if '-' in part:
            a, b = part.split('-'); order += list(range(int(a), int(b) + 1))
        else:
            order.append(int(part))
first, seen = [], set()
for n in order:
    if n not in seen:
        seen.add(n); first.append(n)
ok1 = first == sorted(first) and first == list(range(1, len(first) + 1))
print('编号递增连续:', 'PASS' if ok1 else 'FAIL', first)

# 2. 幽灵引用 / 凑数文献
refs = [re.match(r'^\[(\d+)\]', t).group(1) for t in paras if re.match(r'^\[\d+\]', t.strip())]
ref_nums = set(range(1, len(refs) + 1))
used = set(order)
ok2 = ref_nums == used
print('引用-列表一一对应(无幽灵/无凑数):', 'PASS' if ok2 else 'FAIL', '列表', sorted(ref_nums), '正文用', sorted(used))

# 3. 字数
cjk = len(re.findall(r'[\u4e00-\u9fff]', body))
print('正文汉字数:', cjk)

# 4. AI腔禁用词
bad = ['随着', '综上所述', '赋能', '颠覆', '里程碑', '深刻', '众所周知', '总而言之', '值得一提的是']
hit = [w for w in bad if w in body]
print('AI腔禁用词:', hit if hit else '无')

# 5. 上标引用存在性抽查
sup = sum(1 for p in doc.paragraphs for r in p.runs if r.font.superscript)
print('上标引用 run 数:', sup)

all_ok = ok1 and ok2 and not hit
print('\n总体:', '全部 PASS，可交付' if all_ok else '存在 FAIL，需修复')
```

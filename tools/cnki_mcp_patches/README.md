# cnki_mcp 本地补丁（全文下载 + 引文导出）

`cnki-mcp-server`（PyPI 版）本身**没有**全文下载能力，`export_gbt7714` 也是本地加的。
这两个补丁直接改在 `site-packages/cnki_mcp/` 里，**`pip install -U cnki-mcp-server` 会被覆盖丢失**。
本目录是备份 + 重装脚本，升级后照下面步骤再打一次。

## 文件对照

| 文件 | 状态 | 内容 |
|---|---|---|
| `download.py` | 🆕 新增 | 全文下载（PDF/CAJ）、批量下载、PDF 元数据抽取 |
| `profile_lock.py` | 🆕 新增 | `~/.cnki_profile` 互斥锁（Chromium 同一 user_data_dir 不能双开） |
| `server.py` | ✏️ 改写 | 注册 4 个新工具 + `export_gbt7714` |
| `citation_export.py` | ✏️ 改写 | `export_gbt7714` 实现，已加 PROFILE_LOCK |

基线版本：`cnki-mcp-server==0.2.1`，Python 3.11（`C:/Users/Administrator/AppData/Local/Programs/Python/Python311`）。
当前共 **12 个工具**。

## 新增的 4 个 MCP 工具

| 工具 | 用途 |
|---|---|
| `download_paper(url, out_dir, prefer, wait_login)` | 单篇全文下载。`prefer`: auto/pdf/caj |
| `download_papers(papers, out_dir, prefer, interval_sec)` | 批量下载文献池，篇间随机 8–15 秒防风控 |
| `read_pdf_meta(path)` | 读本地 PDF 页数/元数据/首页文本/**citation_hint** |
| `check_cnki_login()` | 检查 `~/.cnki_profile` 登录态 |
| `cnki_login(wait_sec)` | 拉起专用登录窗口，持久化登录态 |

## pip 升级后重新打补丁

```bash
SP="C:/Users/Administrator/AppData/Local/Programs/Python/Python311/Lib/site-packages/cnki_mcp"
DST="C:/Users/Administrator/.agents/skills/chinese-academic-paper-writing/tools/cnki_mcp_patches"
cp "$DST/download.py" "$DST/profile_lock.py" "$DST/citation_export.py" "$SP/"
```

`server.py` **不要直接覆盖**——若上游改了工具注册，直接覆盖会丢新版本功能。
正确做法是全新安装后把本目录 `server.py` 里的这几段合并进去：

1. `from cnki_mcp.download import (...)` 的 import 块
2. `# ==================== 全文下载 ====================` 整段（6 个 `@mcp.tool()`：download_paper /
download_papers / read_pdf_meta / check_cnki_login / cnki_login，以及下载工具本体）
3. `get_server_status` 的 `tools` 列表
4. `instructions` 文本里的工具说明

合并后验证：

```bash
cd "C:/Users/Administrator/.pi/workplace"
python -c "
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
async def main():
    p = StdioServerParameters(command=r'C:/Users/Administrator/AppData/Local/Programs/Python/Python311/python.exe', args=['-m','cnki_mcp'])
    async with stdio_client(p) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            print([t.name for t in (await s.list_tools()).tools])
asyncio.run(main())
"
```

期望输出 12 个工具：search_cnki / get_paper_detail / find_best_match / export_gbt7714 /
format_citation / browse_journals / export_papers / download_paper / download_papers /
read_pdf_meta / check_cnki_login / cnki_login。

## 实测记录（2026-08，知网当前前端）

- 下载按钮：`a#pdfDown`（PDF）、`a#cajDown`（CAJ），父节点 `li.btn-dlpdf` / `li.btn-dlcaj`。
- 两个按钮 href 都指向 `https://bar.cnki.net/bar/download/order?id=...`，**不能直接 GET**：
  服务端校验来源，直接请求 302 到 `bar/ErrorMsg.html?ErrMsg=来源应用不正确(01)`。
  必须真实点击按钮，由页面发起下载。
- 无登录态时点击会**新开页跳** `login.cnki.net/login/?platform=nxgp&returnUrl=...`。
  登录后 returnUrl 会把流程带回下载，自动触发文件流。
- 详情页 `headless=True` 不触发验证码，但**下载授权必须有头 + 持久化 profile**。
- 登录态存在 `~/.cnki_profile`（与 `export_gbt7714` 共用），登录一次长期免登。

## 登录相关实测（关键）

- 登录态 cookie 是 `.cnki.net/Ecp_LoginStuts`，值为 JSON：
  `{"IsAutoLogin":false,"UserName":"DX0437","ShowName":"哈尔滨工程大学","UserType":"bk",...}`
  **没有 `Login` 字段**，判据是 `UserName` 非空。未登录时此 cookie 不存在。
- **在普通 Chrome/Edge 里登录无效**：Playwright 用独立 user_data_dir，与其隔离。
  必须用 `cnki_login`（或 `tools/cnki_login.py`）弹出的窗口登录。
- 元数据提取实测（`_read_meta`）：
  - 标题：`.wx-tit h1` 取最长节点再清 `附视频` 等标签与空白
  - 作者：`h3.author a` 克隆后删 `<sup>` 角标，再过滤含“大学/学院/研究所”等机构条目
  - 年卷期页：对 `div.top-tip` 全文正则 `(19|20)\d{2}\s*,?\s*(\d+)?\s*\(([\w-]+)\)\s*[:：]\s*([\w-–—+]+)`
  - 网络首发文献无卷期页码 → 字段为空是正确行为，用 `citation_hint` 补

## 已知边界

- CAJ 分支的落盘未单独实测（测试时命中的文献都有 PDF）
- 网络首发的 `year/volume/issue/pages` 必为空，不要当 bug 改
- `bar.cnki.net` 下载链接不可直连（来源校验），只能真实点击

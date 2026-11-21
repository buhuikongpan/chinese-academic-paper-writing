# 办公软件环境（environment）：唯一来源

> 本文件是 `environment` 的**唯一来源**。SKILL.md、citation-refs.md、README 提到 environment 时一律指回这里，不复制矩阵——改一处即全局生效。

---

## 一、environment 是什么

`environment` = 机器上**装了哪些**办公软件，不是用户「打算用什么打开」。

装了什么决定能力边界：

- **Word 装没装** → 能否用 COM 自动刷新目录/页码/域（`tools/toc_refresher.py`）。
- **WPS 在不在** → 是否走 `tools/wps_cross_refs.py`（纯 OOXML 写域，不经 COM）+ `tools/wps_refresh_fields.js` 宏刷新。

---

## 二、四态 × 两模式矩阵

| environment | 联动模式 | 生成路径 | 刷新方式 | 交付说明 |
|---|---|---|---|---|
| 装了 Word（含 Word+WPS 双装） | 全自动联动（默认） | `wps_cross_refs.py` 写 REF 域 + `<w:updateFields/>` | `toc_refresher.py` 走 Word COM | 用户偏好用 WPS 打开 → 写一条 Ctrl+A→F9 提示 |
| 仅 WPS | 用户二选一 | 联动 → `wps_cross_refs.py`（REF 带 `\h`）+ `<w:updateFields/>`；纯静态 → 不生成域 | 无 COM：`wps_refresh_fields.js` 宏，或 Ctrl+A→F9 | 写清「打开时按提示更新域」 |
| 都没装 | 纯静态 | 不生成域，普通上标引用 | 无 | 交 PDF / 打印友好 |
| 不确定 | 纯静态（最稳） | 同上 | 无 | 说明可后续补联动 |

- **纯静态** = 编号是死文字，增删文献须重新生成 docx。
- 双装机器上域联动照样在 WPS 里生效——REF 域带 `\h`，Ctrl+单击即跳转（见 `citation-refs.md` §四）。

---

## 三、怎么问、怎么探

**问法**（问装了什么，可多选，不说「你用什么打开」）：

> 装了 Microsoft Word / 装了 WPS Office / 都不确定 → 帮我检测

**探测**（**只读**：查文件与注册表，不要 `Dispatch` 或启动应用——那会拉起进程甚至弹窗）：

```powershell
# Word
Test-Path "C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"
Test-Path "C:\Program Files (x86)\Microsoft Office\root\Office16\WINWORD.EXE"
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\winword.exe' -EA SilentlyContinue

# WPS
Test-Path "$env:LOCALAPPDATA\Kingsoft\WPS Office\ksolaunch.exe"
Test-Path "C:\Program Files\WPS Office\office6\wps.exe"
Test-Path "C:\Program Files (x86)\WPS Office\office6\wps.exe"
```

- 任一命中 → 记为「已装」。
- 全不命中 → 按「不确定」处理（纯静态），交付说明里提示后续可补联动。

---

## 四、刷新与排错

- **Word**：`python tools/toc_refresher.py 论文.docx`（探测顺序 Word COM → WPS COM → LibreOffice headless，全不可用则提示用户手动 Ctrl+A→F9）。
- **WPS**：`tools/wps_refresh_fields.js` 宏，或 Ctrl+A→F9。
- 目录空白、页码错、引用编号还是旧值 → 先怀疑「域没刷新」，不要手估目录页码（`gotchas.md` #1）。
- WPS 的 COM 兼容层没有 `InsertCrossReference` / `Fields.Update`，但**文件格式支持**书签 + REF 域（`gotchas.md` #8）。

# 版式、字体与目录规范（format-layout）

> 来源：原 SKILL.md 第 一/二/三/八/九/十/十一 章 合并整理。
> 优先级：**GB/T 标准 > 用户校内模板 > 本文通行值**。凡遇校际差异，以用户提供的学校规范为准。
> 中英文字体必须分开设置：`run.font.name`（西文 Times New Roman）+ `w:eastAsia`（中文宋体/黑体）。

---

## 一、页面设置（A4）

| 项目 | 课程设计/报告 | 本科毕业论文（各校差异大，以模板为准） |
|------|--------------|-------------------------------------|
| 纸张 | A4 | A4 |
| 上边距 | 2.54cm | 2.5-3.0cm（常见 2.54 或 2.5） |
| 下边距 | 2.54cm | 2.0-2.5cm（常见 2.54 或 2.0） |
| 左边距 | 3.17cm | 2.5-3.0cm（部分含装订线 0.5cm） |
| 右边距 | 3.17cm | 2.0-2.5cm（常见 2.5） |
| 装订线 | 无 | 可选 0.5-1.0cm，常用左侧 0.5cm |

> ⚠️ 封面、页眉页脚、页码编排各校差异极大。**必须索取校内模板/规范**，不能仅凭通行值生成。

---

## 二、字体与字号

**关键**：西文/数字/符号用 Times New Roman，中文用宋体/黑体。python-docx 中分别设 `run.font.name` 与 `w:eastAsia`。

### 2.1 课程设计/开发报告（推荐值，字体偏大便于阅卷）

| 用途 | 中文 | 西文 | 字号 | 对齐 | 加粗 |
|------|------|------|------|------|------|
| 封面主标题 | 黑体 | TNR | 二号22pt | 居中 | 是 |
| 封面副标题 | 黑体 | TNR | 三号16pt | 居中 | 是 |
| 一级标题 | 黑体 | TNR | 三号16pt | 居中 | 是 |
| 二级标题 | 黑体 | TNR | 四号14pt | 左对齐 | 是 |
| 三级标题 | 黑体 | TNR | 小四12pt | 左对齐 | 是 |
| 正文 | 宋体 | TNR | 小四12pt | 两端 | 否 |
| 参考文献条目 | 宋体 | TNR | 五号10.5pt | 左对齐 | 否 |
| 表格表头 | 黑体 | TNR | 五号10.5pt | 居中 | 是 |
| 表格内容 | 宋体 | TNR | 五号10.5pt | 居中 | 否 |
| 页眉页码 | 宋体 | TNR | 五号10.5pt | 居中 | 否 |

### 2.2 本科毕业论文（通行范围）

| 用途 | 中文 | 字号 | 加粗 |
|------|------|------|------|
| 论文题名（封面） | 黑体 | 二号22或小二18 | 是 |
| 一级标题（章） | 黑体 | 三号16或小三15 | 是 |
| 二级标题（节） | 黑体 | 四号14或小四12 | 是 |
| 三级标题（条） | 黑体 | 小四12 | 是/否 |
| 正文 | 宋体 | 小四12 | 否 |
| 摘要标题 | 黑体 | 三号16 | 是 |
| 摘要正文 | 宋体 | 五号10.5或小四12 | 否 |
| 关键词标题 | 黑体 | 四号14或小四12 | 是 |
| 关键词内容 | 宋体 | 小四12或五号10.5 | 否 |
| 参考文献条目 | 宋体 | 五号10.5 | 否 |
| 致谢正文 | 宋体 | 小四12 | 否 |
| 页眉 | 宋体 | 五号10.5 | 否 |
| 页码 | — | 五号10.5 | 否 |
| 表格表头 | 黑体 | 五号10.5 | 是 |
| 表格内容 | 宋体 | 五号10.5 | 否 |
| 图题 | 宋体 | 五号10.5 | 否 |

> ⚠️ 部分高校要求摘要正文用仿宋/楷体；目录章节编号用阿拉伯数字（1、1.1），而非中文数字——**以校内为准**。

### 2.3 GB/T 7713.2-2022 附录B（公开发表期刊论文用）

前置：中文题名小2黑体、作者小4楷体、摘要引题小5黑体/内容小5仿宋。正文：章编号小4黑体、正文5宋体。详见 `references/gbt-7713-2-appendix-b.md`。

---

## 二·补、摘要与关键词（GB/T 7713.1-2025 必要要素）

> **是否必备随文档类型伸缩**（学位/学术论文必含；课程/实习报告依校规）。⚠️ 教训：曾默认「报告不强制」漏加摘要/关键词被用户纠正——**是否含摘要、是否要英文摘要，必须在三段式 ① 询问中逐项确认，不确定不默认省略**（见 SKILL.md 铁律「规范不确定先问」与反面教材 #10）。

### 版式（通行做法）
| 要素 | 格式 |
|---|---|
| 摘要标题「摘  要」 | 黑体三号16pt，居中，另起页（题名页后、目次前），**不进目录**（以校规为准） |
| 摘要正文 | 宋体小四12pt，两端对齐，首行缩进 2 字符，一般 150～400 字 |
| 关键词 | 「关键词：」黑体小四加粗 + 关键词宋体小四；3～5 个、分号分隔 |
| 英文摘要（如需要） | Abstract 标题 Times New Roman 加粗居中；正文 Times New Roman 小四，Keywords 同关键词版式 |

### 页码
学位论文前置（摘要/目次）用罗马数字、正文从 1 起，以校规为准；课程/实习报告可全文连续阿拉伯数字。

---

## 三、段落格式

- 首行缩进 2 字符（小四 24pt ≈ 0.85cm）
- 行距 1.5 倍（全文统一）
- 段前段后：一级标题段前18pt段后12pt；二级段前12pt段后6pt；正文段前0段后2pt
- **章节分页**：每个一级标题（章）另起一页（含绪论/结论/参考文献/致谢同级标题）。用 `page_break_before`，**不用空段落撑页**：
  ```python
  heading_para.paragraph_format.page_break_before = True
  # 或样式级设置（改一处全文生效）：
  h1 = doc.styles['Heading 1']; h1.paragraph_format.page_break_before = True
  ```
  ⚠️ 若封面/摘要/目录后不想再空页，确认分节结构，或对第一处一级标题取消该属性。

---

## 三·补、标点 / 引号 / 括号 / 加粗规范

### 标点与引号
- 中文正文一律**全角**标点。引号：双引号用 `“ ”`，单引号用 `‘ ’`。**禁止**半角 `" '`，也**不要**把 `“”` 误写成英文弯引号 `“ ”`（Word/WPS 智能引号 & 自动更正易出错）。
- 书名/期刊名用《》，篇名/条目名用〈〉或引号；数字范围用全角波浪号「～」（如 2020～2023，不用英文连字符 `-`）。
- 破折号用「——」（两个全角），省略号用「……」（两个全角三点）。

### 括号
- 圆括号 `（ ）` 用于中文夹注；方括号 `[ ]` **仅**用于文献标注（`[J/OL]`、引用日期、序号）。两者**不混用**，也**不混入半角** `()` `[]`。
- 首次出现的术语可用圆括号标注英文或简称，如「支持向量机（Support Vector Machine, SVM）」——这**符合学术规范**，但**要克制**：只在首次出现或确有析义必要时用，避免满屏夹注。
- **禁止**「（即……）」「（说白了……）」「（大概……）」这类口语化解释夹注——不属于学术规范。

### 加粗边界
- 允许加粗：各级标题、表格表头、关键词/摘要小标题、封面题名。**黑体标题不必再叠加 `bold`**（黑体本身即粗，再加会过重）。
- 正文、图表内容、参考文献条目、致谢**一律不加粗**。
- 需强调的术语用**着重号或下划线**，不要用加粗打断正文节奏。

---

## 四、目次（目录）格式

### 4.1 国标要求（GB/T 7713.1-2025）
- 术语：目次 = 学位论文各章节的次序及相应起始页码的列表。
- 2025 版将目次页由「可选」升为「**必备**」；明确要求「**自动生成**」（TOC 域），不能手写。
- 建议列至三级标题。

### 4.2 目录要素
- 列至二级，建议三级；标题文字与正文**逐字一致**；页码右对齐用前导符「……」连接。
- 覆盖：从中文摘要/Abstract 起，到致谢止（含正文各章、参考文献、附录、致谢）。

### 4.3 排版（通行做法）
| 层级 | 中文 | 字号 | 对齐 | 缩进 | 加粗 |
|------|------|------|------|------|------|
| 一级 | 黑体 | 小四12 | 左 | 0 | 是 |
| 二级 | 宋体 | 小四12或五号10.5 | 左 | 2字符≈1.5cm | 否 |
| 三级 | 宋体 | 五号10.5 | 左 | 4字符≈3.0cm | 否 |
| 页码 | — | 五号10.5 | 右 | — | 否 |

- 行距：全文目录 1.5 倍（部分校要求固定值 20 磅）。
- 前导符：标题与页码间用「……」，通过**制表符前导符**实现（段落→制表位→前导符 2……）。

### 4.4 页码编排体系
| 部分 | 页码形式 | 起始值 |
|------|---------|--------|
| 封面 | 不编页码 | — |
| 原创性声明/版权页 | 不编页码 | — |
| 中英文摘要 | 罗马数字 Ⅰ、Ⅱ… | 从Ⅰ |
| 目次页 | 罗马数字 ⅰ、ⅱ… 或不编页码（多数校要求不编） | 连续/独立 |
| 正文 | 阿拉伯数字 1、2、3… | 从1 |
| 参考文献/附录/致谢 | 阿拉伯数字 | 正文连续 |

> ⚠️ 各校差异大，务必以校内规范为准。

### 4.5 python-docx 实现
**默认方法一：TOC 域自动目录。** 前提：标题必须带大纲级别（`w:outlineLvl` 或内置 Heading 样式），否则 TOC 只取文字无页码。

```python
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def add_toc(doc):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run()
    fld_b = OxmlElement('w:fldChar'); fld_b.set(qn('w:fldCharType'), 'begin'); run._r.append(fld_b)
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'; run._r.append(instr)
    fld_s = OxmlElement('w:fldChar'); fld_s.set(qn('w:fldCharType'), 'separate'); run._r.append(fld_s)
    # 占位文本 = 刷新指令（自我说明设计）：自动更新成功则被真实目录替换、用户看不到；
    # 自动更新失败（WPS 常静默）则用户一打开就看到此指令，照做即可。
    run2 = paragraph.add_run('（目录未刷新：请全选按 Ctrl+A 再按 F9，或运行 wps_refresh_fields.js 刷新）')
    run2.font.size = Pt(10.5); run2.font.color.rgb = RGBColor(0x99,0x99,0x99)
    fld_e = OxmlElement('w:fldChar'); fld_e.set(qn('w:fldCharType'), 'end')
    paragraph.runs[-1]._r.append(fld_e)
```

**自动刷新页码**（探测 Word → WPS；均无则提示手动）。WPS **COM 兼容层**不支持 `InsertCrossReference` 与 `Fields.Update`（编程接口缺失），但 OOXML 书签+REF 域文件 WPS **能正常显示、可「Ctrl+A→F9」或右键「更新域」刷新**——WPS 环境的域联动用 `tools/wps_cross_refs.py` 生成（自动写入 `<w:updateFields/>`，打开即提示更新），手动一键全量刷新用 `tools/wps_refresh_fields.js`（WPS JS 宏）/VBA，替代 COM。

**轻量探测（只读，供三段式 ① 询问自动检测）**：① 问「装了什么软件」时用户可能不确定，由 agent 直接检测——**查注册表/环境变量，不启动进程、不改动系统**，探测结果默认静默，仅用户不确定时提示：

| 软件 | 只读探测点（任一命中即视为已装） |
|---|---|
| Word | 注册表 `HKCR\Word.Application`；`HKLM\SOFTWARE\Microsoft\Office\ClickToRun\Configuration`（含 WORD）；`C:\Program Files\Microsoft Office\root\Office*\WINWORD.EXE` |
| WPS | 注册表 `HKCR\KWPS.Application`；`HKCU\SOFTWARE\Kingsoft\Office\*`；`%APPDATA%\Kingsoft\WPS Office\*\office6\wps.exe` |

```python
# detect_office.py（Windows 只读注册表，不启动进程；结果只回答「装了哪些」）
import winreg
def has_key(root, sub):
    try: winreg.OpenKey(root, sub).Close(); return True
    except OSError: return False
def detect():
    res = []
    if has_key(winreg.HKEY_CLASSES_ROOT, 'Word.Application'): res.append('Word')
    if has_key(winreg.HKEY_CLASSES_ROOT, 'KWPS.Application'): res.append('WPS')
    return res or ['未探测到 Word/WPS（可能装了 LibreOffice 等开源套件——走 UNO 而非 COM，暂不纳入自动链路；按纯静态或用户回答处理）']
if __name__ == '__main__': print(detect())
```

> 探测 ≠ 生成路径决定：「能否 COM 自动刷新」最终以能否 `Dispatch` 成功为准（下方 refresh_toc.py）；LibreOffice/OnlyOffice 走 UNO API 非 COM，进程连接脆、跨版本兼容差，现实不纳入 COM 自动刷新链路。

```python
# refresh_toc.py
import sys, win32com.client as win32
def refresh_docx(path):
    app = None
    for prog in ['Word.Application', 'KWPS.Application']:
        try: app = win32.DispatchEx(prog); break
        except Exception: continue
    if app is None:
        print('未检测到 Word/WPS COM，请手动：打开→右键目录→更新域'); return False
    app.Visible = False; app.DisplayAlerts = 0
    d = app.Documents.Open(path)
    try:
        if d.TablesOfContents.Count > 0: d.TablesOfContents(1).Update()
        d.Fields.Update(); d.Repaginate(); d.Save()
        print('目录页码已刷新:', prog); return True
    finally:
        d.Close(False)
        try: app.Quit()
        except Exception: pass
if __name__ == '__main__': refresh_docx(sys.argv[1])
```
依赖 `pip install pywin32`（仅 Windows）；无 COM 时降级为「手动 F9」提示。

**方法二：手动模拟目录**（不依赖域，输出即用；缺点：页码是预估、不随正文自动更新）。适合课程设计说明书或页码要求不严格场景。

---

## 五、python-docx 通用要点

> 🏗 **模板优先（推荐路径）**：版式样式不要用代码逐个重建——技能内置 `templates/standard.docx`
> （由 `templates/make_standard_template.py` 生成，可复现），页面/标题（黑体、rFonts 无 theme 标记）/
> 正文/参考文献/三线表样式均已按国标定义好。生成文档一律 `doc = Document(模板路径)` 后填充内容，
> 无需任何运行时字体/边框修补。**仅当手头没有模板、必须从默认模板手工搭样式时**，才用下方的
> set_font / 样式代码——此时注意 Heading 自带 `w:eastAsiaTheme="majorEastAsia"`，设置显式字体后
> 必须 `strip_theme_fonts` 清除（§5.2），否则黑体被主题字体覆盖。

```python
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.shared import Pt, Cm
# 页面
sec = doc.sections[0]
sec.top_margin = Cm(2.54); sec.left_margin = Cm(3.17)
# 字体（中西文分开）；⚠️ 必须顺带清除 rFonts 上的主题字体标记（见 strip_theme_fonts），
# 否则 python-docx 默认模板/复制 run 自带的 w:eastAsiaTheme 会覆盖显式字体
def set_font(run, western='Times New Roman', chinese='宋体', size=12, bold=False):
    run.font.size = Pt(size); run.bold = bold
    run.font.name = western
    run.element.rPr.rFonts.set(qn('w:eastAsia'), chinese)
    strip_theme_fonts(run.element.rPr)
# 上标引用：与正文同号(12pt)，仅位置为上标；括号与数字都要设上标
run.font.superscript = True; run.font.size = Pt(12)
# 行距
pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE; pf.line_spacing = 1.5
# 悬挂缩进（参考文献）
p.paragraph_format.left_indent = Cm(0.74); p.paragraph_format.first_line_indent = Cm(-0.74)
```

### 5.1 图/表/公式自动编号（SEQ 域）
```python
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
BS = chr(92)
def _seq_field(p, label):
    run = p.add_run()
    fld_b = OxmlElement('w:fldChar'); fld_b.set(qn('w:fldCharType'),'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'),'preserve'); instr.text = f'SEQ {label} {BS}* ARABIC'
    fld_s = OxmlElement('w:fldChar'); fld_s.set(qn('w:fldCharType'),'separate')
    fld_e = OxmlElement('w:fldChar'); fld_e.set(qn('w:fldCharType'),'end')
    txt = OxmlElement('w:t'); txt.text = '1'
    run._r.append(fld_b); run._r.append(instr); run._r.append(fld_s)
    r2 = p.add_run(); r2._r.append(txt); r2._r.append(fld_e); return run
```
正文「如图1所示」处用书签+REF 域指向题注编号（同引用联动机制），图号变动自动同步；生成后 COM 刷新全部域。

### 5.2 样式体系化（改一处全文变）
```python
from docx.enum.style import WD_STYLE_TYPE

def strip_theme_fonts(rPr):
    """⚠️ 清除 rFonts 上的主题字体标记（asciiTheme/hAnsiTheme/eastAsiaTheme/cstheme）。

    python-docx 默认模板的 Heading 样式自带 w:eastAsiaTheme="majorEastAsia"，
    OOXML 规范中 theme 标记优先级**高于**显式 w:eastAsia —— 只 set(w:eastAsia,'黑体')
    会被主题字体覆盖，WPS/Word 仍按「等线 Light」渲染标题（表现为黑体不生效）。
    设置显式字体后必须调用本函数清除 theme 标记。
    """
    if rPr is None:
        return
    rf = rPr.rFonts
    if rf is None:
        return
    for _a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        _q = qn(_a)
        if _q in rf.attrib:
            del rf.attrib[_q]

def setup_styles(doc):
    styles = doc.styles
    from docx.shared import RGBColor
    # 标题**必须显式设黑色**：否则继承 Word 模板 Heading 的蓝/紫主题色（常见「标题变蓝」根因）。
    h1 = styles['Heading 1']; h1.font.size = Pt(16); h1.font.bold = True
    h1.font.name = 'Times New Roman'; h1.element.rPr.rFonts.set(qn('w:eastAsia'),'黑体')
    strip_theme_fonts(h1.element.rPr)   # ← 必须：不清除则黑体被主题字体覆盖
    h1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.first_line_indent = Pt(0)   # 标题不缩进（防继承 Normal 首行缩进）
    for _lvl in ('Heading 2', 'Heading 3'):
        _h = styles[_lvl]; _h.font.name = 'Times New Roman'
        _h.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        strip_theme_fonts(_h.element.rPr)   # ← 必须
        _h.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        _h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT   # 二三级标题顶格
        _h.paragraph_format.first_line_indent = Pt(0)
    n = styles['Normal']; n.font.size = Pt(12); n.font.name = 'Times New Roman'
    n.element.rPr.rFonts.set(qn('w:eastAsia'),'宋体')
    strip_theme_fonts(n.element.rPr)   # 推荐
    n.paragraph_format.first_line_indent = Pt(24); n.paragraph_format.line_spacing = 1.5
    rs = styles.add_style('参考文献', WD_STYLE_TYPE.PARAGRAPH)
    rs.font.size = Pt(10.5); rs.font.name = 'Times New Roman'
    rs.element.rPr.rFonts.set(qn('w:eastAsia'),'宋体')
    strip_theme_fonts(rs.element.rPr)   # 推荐
    rs.paragraph_format.left_indent = Cm(0.74); rs.paragraph_format.first_line_indent = Cm(-0.74)
    return {'h1': h1, 'normal': n, 'ref': rs}
```
标题用内置 Heading 样式自带大纲级别，TOC 域可直接关联页码。

### 5.3 附录代码格式
- 附录标题黑体、与一级标题一致；代码内容西文/数字 Times New Roman、中文注释宋体、五号（10.5pt）；保留前导空格（`<w:t xml:space="preserve">`）。
- ❌ 不要用 Courier New 等宽（非国标要求，且与全文不统一）；不要只设 `run.font.name` 不设 `w:eastAsia`。

---

## 六、机械/工程类课程设计特殊规范

- **只分两章**：第一章 工艺规程设计；第二章 夹具设计。零件分析、毛坯、基准、工艺路线等归入第一章二级/三级标题。
- **公式列式**：必须写完整表达式（`tm1 = L/(n·f) = 40/(0.45×1000) = 0.089min = 5.34s`），不能只写结果（`Tj=5.34s`）。公式列式从源文件逐字拷贝，不只能改数字。
- **式中变量定义**：每条独立成行，`式中 Fc——圆周切削分力；`，末条句号。
- **公差标注**：用显式上下偏差（`Φ20⁺⁰·⁰⁴⁵`），**不用 H8 等字母代号**；上偏差 superscript。
- **字体**：正文西文 TNR + 中文宋体；标题黑体；表头黑体。
- 优先级：GB/T 标准 > 用户自定义排版 > 默认样式。
- 详细公式变量下标/几何公差规范见 `references/engineering-formula-format.md`。

### 常见陷阱
- 章节编号不能用「X」「Chapter」；必须一、二、三（中文数字）或 1、2、3（阿拉伯数字），体系全程一致（正文用「一、」则二级用「1.1」，不可混用）。
- 参考文献必须是全文**最后一个**章节；在任何时候往文档插新章节都插到参考文献之前。
- 修改已有 .docx 章节顺序**不要操作 XML**（删除/移动/插入 paragraph 极易损坏结构）→ **重新从头生成整个文档**。
- 文件被 WPS/Word 锁定：提醒用户关闭或 `taskkill` 进程，**不要自作主张建 `_v2`/`_复原版`**。
- 封面副标题与文档类型匹配（开发报告写「开 发 报 告」，不能照抄模板）。
- **表题识别禁用 `startswith('表')`**：解析文本/markdown 生成表题时用「表+序号+空格」前缀（`^表\d+[ 　]`）。曾踩坑：「表面完整性…」以「表」开头被误判为表题，整段被居中黑体加粗五号、正文引用未转上标（反面教材 #11）。
- **三线表单元格需清除首行缩进**：单元格段落继承 Normal 的 2 字符首行缩进时，内容视觉上呈缩进/悬挂，与「内容居中」冲突。生成时对每个单元格 `paragraph_format.first_line_indent = Pt(0)`（配套 `left_indent = Pt(0)`）。
- 通用 markdown→docx 生成器用 `tools/md_to_docx.py`（已内置上述两条修复），用法见其文件头 docstring。

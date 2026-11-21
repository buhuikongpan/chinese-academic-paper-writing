# -*- coding: utf-8 -*-
"""生成技能内置的国标标准模板 templates/standard.docx（一次性运行）。

模板内已定义好全套样式（版式是技能自定，非国标通行值；校模板优先），此后生成文档一律
`Document(模板路径)` 填充内容，不再需要任何运行时样式修补：
  - 页面：A4，上/下 2.54cm、左/右 3.17cm
  - Normal：宋体小四(12pt)，西文 Times New Roman，1.5 倍行距，首行缩进 2 字符
  - Heading 1/2/3：黑体 三号16 / 四号14 / 小四12，Heading 1 居中+分页；西文 TNR
    （显式 w:eastAsia，rFonts 上无 theme 标记——杜绝“黑体被主题字体覆盖”）
  - 参考条目：宋体五号(10.5pt)，悬挂缩进 0.74cm
  - 三线表（表格样式『三线表』）：顶线/底线 1.5 磅、表头栏目线 0.75 磅，
    无竖线、无底纹（GB/T 制表规范）；表头黑体五号加粗、内容宋体五号（样式级默认）
"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import zipfile


def strip_theme_fonts(rPr):
    """清除 rFonts 上的主题字体标记（asciiTheme/hAnsiTheme/eastAsiaTheme/cstheme）。
    python-docx 默认模板 Heading 自带 w:eastAsiaTheme="majorEastAsia"，theme 优先级
    高于显式 w:eastAsia——清除后显式黑体才生效。仅在模板制作阶段调用一次。"""
    if rPr is None:
        return
    rf = rPr.rFonts
    if rf is None:
        return
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        q = qn(a)
        if q in rf.attrib:
            del rf.attrib[q]


def style_fonts(style, chinese_face, size, western='Times New Roman', bold=False):
    style.font.name = western
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    rpr = style.element.get_or_add_rPr()
    # szCs 与 sz 保持一致（默认模板 Heading 会残留旧的 szCs 值，需一并覆盖）
    for tag in ('w:sz', 'w:szCs'):
        el = rpr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rpr.append(el)
        el.set(qn('w:val'), str(int(size * 2)))
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.insert(0, rfonts)
    rfonts.set(qn('w:ascii'), western)
    rfonts.set(qn('w:hAnsi'), western)
    rfonts.set(qn('w:eastAsia'), chinese_face)
    rfonts.set(qn('w:hint'), 'eastAsia')   # 中文按东亚字体渲染，避免个别渲染器取西文字体
    strip_theme_fonts(rpr)


def fix_doc_defaults(doc):
    """docDefaults 兜底：未显式设字体的 run 默认 TNR+宋体小四，杜绝漏网渲染成等线。"""
    dd = doc.styles.element.find(qn('w:docDefaults'))
    rprd = dd.find(qn('w:rPrDefault')).find(qn('w:rPr'))
    rf = rprd.find(qn('w:rFonts'))
    if rf is not None:
        rprd.remove(rf)
    rfonts = OxmlElement('w:rFonts')
    rfonts.set(qn('w:ascii'), 'Times New Roman')
    rfonts.set(qn('w:hAnsi'), 'Times New Roman')
    rfonts.set(qn('w:eastAsia'), '宋体')
    rfonts.set(qn('w:hint'), 'eastAsia')
    rprd.insert(0, rfonts)
    strip_theme_fonts(rprd)
    for tag in ('w:sz', 'w:szCs'):
        el = rprd.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rprd.append(el)
        el.set(qn('w:val'), '24')
    # pPr 默认：1.5 倍行距 / 段后 2pt（与 Normal 一致，覆盖默认 1.15 倍/10pt）
    ppr = dd.find(qn('w:pPrDefault')).find(qn('w:pPr'))
    spacing = ppr.find(qn('w:spacing'))
    if spacing is None:
        spacing = OxmlElement('w:spacing')
        ppr.insert(0, spacing)
    spacing.set(qn('w:after'), '40')
    spacing.set(qn('w:line'), '360')
    spacing.set(qn('w:lineRule'), 'auto')


def _no_first_indent(style):
    """清除 firstLineChars 字符缩进（不动 firstLine，前者优先级更高）。

    ⚠️ firstLineChars（字符单位）优先级高于 firstLine（twips）。基于 Normal 的样式
    若不显式清零 firstLineChars，会继承 Normal 的字符缩进——表现为标题/表题不顶格、
    参考文献悬挂失效（WPS 实测）。firstLine 由调用处各自设置（标题=0，参考条目=-420）。"""
    ppr = style.element.get_or_add_pPr()
    ind = ppr.find(qn('w:ind'))
    if ind is None:
        ind = OxmlElement('w:ind')
        ppr.insert(0, ind)
    ind.set(qn('w:firstLineChars'), '0')


def set_border(el, edge, val='single', sz='12'):
    b = OxmlElement('w:%s' % edge)
    b.set(qn('w:val'), val)
    b.set(qn('w:sz'), sz)
    b.set(qn('w:space'), '0')
    b.set(qn('w:color'), 'auto')
    el.append(b)


def make_rpr(face, bold):
    """表格样式默认 run 格式：字体（黑体/宋体，含中文 hint）+ 五号(21 半磅) + 可选加粗。"""
    rpr = OxmlElement('w:rPr')
    rfonts = OxmlElement('w:rFonts')
    rfonts.set(qn('w:ascii'), 'Times New Roman')
    rfonts.set(qn('w:hAnsi'), 'Times New Roman')
    rfonts.set(qn('w:eastAsia'), face)
    rfonts.set(qn('w:hint'), 'eastAsia')
    rpr.append(rfonts)
    for tag in ('w:sz', 'w:szCs'):
        sz = OxmlElement(tag)
        sz.set(qn('w:val'), '21')
        rpr.append(sz)
    if bold:
        rpr.append(OxmlElement('w:b'))
    return rpr


def add_ref_numbering(doc):
    """新增参考文献自动编号定义：格式 [%1]，编号在悬挂区外、文本从 0.74cm 起、续行与正文对齐。

    返回 numId（WPS/Word 打开即自动编号，增删条目编号自动重排）。
    这是标准做法——编号作为列表编号渲染在文本区外，不参与正文文本编排。"""
    numbering = doc.part.numbering_part.element
    abstract_num = OxmlElement('w:abstractNum')
    ids = [int(el.get(qn('w:abstractNumId'))) for el in numbering.findall(qn('w:abstractNum'))]
    aid = (max(ids) + 1) if ids else 0
    abstract_num.set(qn('w:abstractNumId'), str(aid))
    nsid = OxmlElement('w:nsid')
    nsid.set(qn('w:val'), '%08X' % (0x4D5A0000 + aid))
    abstract_num.append(nsid)
    ml = OxmlElement('w:multiLevelType')
    ml.set(qn('w:val'), 'singleLevel')
    abstract_num.append(ml)
    lvl = OxmlElement('w:lvl')
    lvl.set(qn('w:ilvl'), '0')
    for tag, val in (('w:start', '1'), ('w:numFmt', 'decimal'), ('w:lvlText', '[%1]'), ('w:lvlJc', 'left')):
        el = OxmlElement(tag)
        el.set(qn('w:val'), val)
        lvl.append(el)
    ppr = OxmlElement('w:pPr')
    ind = OxmlElement('w:ind')
    ind.set(qn('w:left'), '420')      # 文本起点 0.74cm
    ind.set(qn('w:hanging'), '420')   # 编号外置：首行编号在文本区外，续行与正文对齐
    ppr.append(ind)
    lvl.append(ppr)
    abstract_num.append(lvl)
    numbering.append(abstract_num)
    num = OxmlElement('w:num')
    nums = [int(el.get(qn('w:numId'))) for el in numbering.findall(qn('w:num'))]
    nid = (max(nums) + 1) if nums else 1
    num.set(qn('w:numId'), str(nid))
    ab = OxmlElement('w:abstractNumId')
    ab.set(qn('w:val'), str(aid))
    num.append(ab)
    numbering.append(num)
    return nid


def main():
    doc = Document()
    fix_doc_defaults(doc)
    doc.core_properties.creator = ''   # 不残留 python-docx 元数据（作者留空由用户填写）
    doc.core_properties.last_modified_by = ''   # lastModifiedBy 同样清空
    add_ref_numbering(doc)   # [%1] 参考文献自动编号（编号外置、续行与正文对齐）

    # ---- 页面：A4 上下2.54 左右3.17（报告/论文通行值） ----
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.17)
    sec.right_margin = Cm(3.17)

    # ---- Normal：宋体小四 TNR 1.5 倍行距 首行缩进2字符 两端对齐 ----
    n = doc.styles['Normal']
    style_fonts(n, '宋体', 12)
    n.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY   # 正文两端对齐
    # 首行缩进2字符：仅用 firstLine=480（twips，与参考文件/Word 默认一致）。
    # ⚠️ 不加 firstLineChars=200：字符单位会被子样式继承，破坏标题顶格与参考文献悬挂。
    n.paragraph_format.first_line_indent = Pt(24)
    n.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    n.paragraph_format.line_spacing = 1.5
    n.paragraph_format.space_after = Pt(2)

    # ---- Heading 1/2/3：黑体，一级居中+分页，二三级左对齐顶格 ----
    # ⚠️ 标题均 basedOn Normal，而 Normal 带首行缩进 2 字符——若不显式清 0，
    #    二级/三级标题会继承缩进、不顶格（国标章条标题应顶格编排）。
    h1 = doc.styles['Heading 1']
    style_fonts(h1, '黑体', 16, bold=True)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.page_break_before = True
    h1.paragraph_format.first_line_indent = Pt(0)
    _no_first_indent(h1)
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(12)
    for name, size, before, after in (('Heading 2', 14, 12, 6),
                                      ('Heading 3', 12, 6, 3)):
        h = doc.styles[name]
        style_fonts(h, '黑体', size, bold=True)
        h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h.paragraph_format.first_line_indent = Pt(0)
        _no_first_indent(h)
        h.paragraph_format.space_before = Pt(before)
        h.paragraph_format.space_after = Pt(after)

    # ---- 参考条目：五号 悬挂缩进0.74cm ----
    rs = doc.styles.add_style('参考条目', WD_STYLE_TYPE.PARAGRAPH)
    style_fonts(rs, '宋体', 10.5)
    # 缩进/编号一律交给自动编号定义（add_ref_numbering 的 lvl ind），样式只承载字体行距，
    # 避免「样式 left + 列表 lvl ind」叠加成双倍缩进
    rs.paragraph_format.left_indent = Cm(0)
    rs.paragraph_format.first_line_indent = Pt(0)
    _no_first_indent(rs)
    rs.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    rs.paragraph_format.line_spacing = 1.5

    # ---- 图表题（表题/图题）：宋体五号居中，段前6段后3 ----
    cs = doc.styles.add_style('图表题', WD_STYLE_TYPE.PARAGRAPH)
    style_fonts(cs, '宋体', 10.5)
    cs.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cs.paragraph_format.first_line_indent = Pt(0)
    _no_first_indent(cs)
    cs.paragraph_format.space_before = Pt(6)
    cs.paragraph_format.space_after = Pt(3)
    cs.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    cs.paragraph_format.line_spacing = 1.5

    # ---- 目录样式 TOC 1/2/3（通行：一级黑体小四、二级宋体小四、三级宋体五号；
    #      缩进 0/1.5/3.0cm；页码右对齐+点线前导符） ----
    for _name, _size, _face, _indent in (('TOC 1', 12, '黑体', 0.0),
                                         ('TOC 2', 12, '宋体', 1.5),
                                         ('TOC 3', 10.5, '宋体', 3.0)):
        try:
            _s = doc.styles[_name]
        except KeyError:
            _s = doc.styles.add_style(_name, WD_STYLE_TYPE.PARAGRAPH)
        style_fonts(_s, _face, _size, bold=(_face == '黑体'))
        _pf = _s.paragraph_format
        _pf.left_indent = Cm(_indent)
        _pf.first_line_indent = Pt(0)
        _no_first_indent(_s)
        _pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        _pf.line_spacing = 1.5
        _pf.tab_stops.add_tab_stop(Cm(14.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    # ---- 页脚页码：居中，五号 TNR；首页（标题页）不编页码 ----
    sec.different_first_page_header_footer = True
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    rpr = OxmlElement('w:rPr')
    rfonts = OxmlElement('w:rFonts')
    rfonts.set(qn('w:ascii'), 'Times New Roman')
    rfonts.set(qn('w:hAnsi'), 'Times New Roman')
    rfonts.set(qn('w:eastAsia'), '宋体')
    rfonts.set(qn('w:hint'), 'eastAsia')
    rpr.append(rfonts)
    for _tag, _val in (('w:sz', '21'), ('w:szCs', '21')):
        _sz = OxmlElement(_tag)
        _sz.set(qn('w:val'), _val)
        rpr.append(_sz)
    run._r.insert(0, rpr)
    fb = OxmlElement('w:fldChar'); fb.set(qn('w:fldCharType'), 'begin')
    run._r.append(fb)
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve')
    it.text = ' PAGE '
    run._r.append(it)
    fe = OxmlElement('w:fldChar'); fe.set(qn('w:fldCharType'), 'end')
    run._r.append(fe)

    # ---- 三线表表格样式（顶线/底线1.5磅、表头栏目线0.75磅，无竖线、无底纹） ----
    ts = doc.styles.add_style('三线表', WD_STYLE_TYPE.TABLE)
    ts.quick_style = True
    # 表格样式段落属性：单元格内容无首行缩进（防继承 Normal 的 2 字符缩进）
    ppr = OxmlElement('w:pPr')
    ind = OxmlElement('w:ind')
    ind.set(qn('w:firstLine'), '0')
    ind.set(qn('w:firstLineChars'), '0')
    ppr.append(ind)
    ts.element.insert(1, ppr)
    tblPr = OxmlElement('w:tblPr')
    borders = OxmlElement('w:tblBorders')
    set_border(borders, 'top', sz='12')      # 顶线 1.5 磅
    set_border(borders, 'bottom', sz='12')   # 底线 1.5 磅
    for edge in ('left', 'right', 'insideH', 'insideV'):
        set_border(borders, edge, val='none', sz='0')
    tblPr.append(borders)
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')   # 固定布局：列宽严格按 gridCol/tcW，防 WPS 自动布局按内容重排
    tblPr.append(layout)
    ts.element.insert(2, tblPr)              # pPr 之后（顺序：name/pPr/tblPr）

    def tbl_style_pr(ptype, rpr, tcpr_extra=None):
        sp = OxmlElement('w:tblStylePr')
        sp.set(qn('w:type'), ptype)
        sp.append(rpr)
        if tcpr_extra:
            tcpr = OxmlElement('w:tcPr')
            tcb = OxmlElement('w:tcBorders')
            set_border(tcb, 'bottom', sz=tcpr_extra)
            tcpr.append(tcb)
            sp.append(tcpr)
        ts.element.append(sp)

    tbl_style_pr('wholeTable', make_rpr('宋体', bold=False))
    tbl_style_pr('firstRow', make_rpr('黑体', bold=True), tcpr_extra='6')

    doc.save('standard.docx')
    # 同步 stylesWithEffects.xml：该兼容部件在 WPS 个别版本会被读取，若不与 styles.xml
    # 一致（默认模板残留主题字体）会导致黑体标题仍被主题字体覆盖。生成后直接覆写。
    with zipfile.ZipFile('standard.docx') as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}
    data['word/stylesWithEffects.xml'] = data['word/styles.xml']
    # core.xml：清掉 python-docx 默认的 dc:creator 与 dc:description（空串 setter 不生效，直接改 XML）
    core = data.get('docProps/core.xml', b'').decode('utf-8')
    core = core.replace('<dc:creator>python-docx</dc:creator>', '<dc:creator/>')
    core = core.replace('<dc:description>generated by python-docx</dc:description>', '<dc:description/>')
    data['docProps/core.xml'] = core.encode('utf-8')
    with zipfile.ZipFile('standard.docx', 'w', zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(n, data[n])
    print('已生成 templates/standard.docx')


if __name__ == '__main__':
    main()
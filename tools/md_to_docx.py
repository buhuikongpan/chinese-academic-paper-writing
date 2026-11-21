# -*- coding: utf-8 -*-
"""通用 markdown → docx 生成器（chinese-academic-paper-writing 技能内置）

用法：
    python md_to_docx.py <content.md> [输出.docx] [--template word|standard|<路径.docx>]
    输出缺省 = 输入文件名去 .md 加 .docx（生成在输入同目录）

--template 三条路径（详见 templates/README.md）：
    word      默认。python-docx 空白模板 = Word 默认版式，标题走内置 Heading 1/2/3，表格走 Word 网格表
    standard  技能自带开箱版式 templates/standard.docx（三线表、黑体标题、A4 页边距）
    <路径>    用户校发模板；样式名探测（Heading 1..3 / 三线表 / Table Grid），缺则回退并提示

三条路径共同执行的**内容层要求**（不随 template 变）：
    表格字体（表头黑体五号、内容宋体五号、西文 Times New Roman）／图题表题位置（表题在表上、居中）
    ／TOC 域 + <w:updateFields/>／封面节不编页码、正文节从 1 起／引用上标／参考文献自动编号

输入 content.md 约定（与技能工作流配套）：
    __COVER__       简单封面（不署名）：首行主标题、次行副标题，其后「实习单位：…」「报告日期：…」等居中信息行
    __END_COVER__
    __ABSTRACT__    中文摘要：首行「摘要：…」，末行「关键词：…」
    __END_ABSTRACT__
    # / ## / ###    三级标题（Heading 1/2/3，1 级进 TOC）
    表格行          表题行用「表N …」开头，其后连续「|a|b|c|」行渲染为表格
    正文段          普通段落；「[数字]」引用自动转上标（纯静态，不联动；要联动再跑 wps_cross_refs.py）
    __REFERENCES__  其后每行一条参考文献（自动编号 [%1]，悬挂 0.74cm）
    __END__

内置修复（反面教材 #11，见 references/gotchas.md）：
    1) 表题识别用 ^表\\d+[ 　] 前缀，禁用 startswith('表')——「表面完整性…」不会被误判为表题；
    2) 表格单元格段落显式清除 Normal 首行缩进（first_line_indent=0），内容正常居中不悬挂。

依赖：python-docx（pip install python-docx）。
"""
import argparse
import os
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
STANDARD_TPL = os.path.join(TOOLS_DIR, '..', 'templates', 'standard.docx')

CITE = re.compile(r'\[(\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)\]')
TABLE_CAPTION = re.compile(r'^表\d+[ 　]')

# 由 main() 按 --template 设定
FONT_OVERRIDE = True      # True = 显式写字体字号（standard 模板路径，或用户模板里自带同名样式时）
TABLE_STYLE = '三线表'     # 表格样式名；None = 不套样式


def set_font(run, western='Times New Roman', chinese='宋体', size=12, bold=False, force=False):
    """写字号/字体。FONT_OVERRIDE 关闭时只保留 bold 这类内容层强调（force=True 可强制写）。"""
    if not force and not FONT_OVERRIDE:
        if bold:
            run.bold = True
        return
    run.font.size = Pt(size)
    run.bold = bold
    run.font.name = western
    rpr = run._element.get_or_add_rPr()
    rf = rpr.get_or_add_rFonts()
    rf.set(qn('w:eastAsia'), chinese)


def add_toc(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    fld_b = OxmlElement('w:fldChar'); fld_b.set(qn('w:fldCharType'), 'begin'); run._r.append(fld_b)
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'; run._r.append(instr)
    fld_s = OxmlElement('w:fldChar'); fld_s.set(qn('w:fldCharType'), 'separate'); run._r.append(fld_s)
    run2 = p.add_run('（目录未刷新：打开后按提示更新域，或全选按 Ctrl+A 再按 F9）')
    set_font(run2, size=10.5)
    fld_e = OxmlElement('w:fldChar'); fld_e.set(qn('w:fldCharType'), 'end')
    p.runs[-1]._r.append(fld_e)


def enable_update_fields(doc):
    settings = doc.settings.element
    if settings.find(qn('w:updateFields')) is None:
        uf = OxmlElement('w:updateFields'); uf.set(qn('w:val'), 'true')
        settings.append(uf)


def restart_page_number(sec):
    sect_pr = sec._sectPr
    pg = sect_pr.find(qn('w:pgNumType'))
    if pg is None:
        pg = OxmlElement('w:pgNumType'); sect_pr.append(pg)
    pg.set(qn('w:start'), '1')


def add_page_footer(sec):
    sec.footer.is_linked_to_previous = False
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_b = OxmlElement('w:fldChar'); fld_b.set(qn('w:fldCharType'), 'begin'); run._r.append(fld_b)
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = 'PAGE'
    run._r.append(instr)
    fld_s = OxmlElement('w:fldChar'); fld_s.set(qn('w:fldCharType'), 'separate'); run._r.append(fld_s)
    t = OxmlElement('w:t'); t.text = '1'; run._r.append(t)
    fld_e = OxmlElement('w:fldChar'); fld_e.set(qn('w:fldCharType'), 'end'); run._r.append(fld_e)
    rpr = run._r.get_or_add_rPr()
    for tag in ('w:sz', 'w:szCs'):
        el = OxmlElement(tag); el.set(qn('w:val'), '21'); rpr.append(el)


def setup_ref_numbering(doc):
    """参考文献自动编号：decimal 编号 [%1]，悬挂 0.74cm（=420twips）"""
    numbering = doc.part.numbering_part.element
    ids = []
    for a in numbering.findall(qn('w:abstractNum')):
        v = a.get(qn('w:abstractNumId'))
        if v:
            ids.append(int(v))
    for n in numbering.findall(qn('w:num')):
        v = n.get(qn('w:numId'))
        if v:
            ids.append(int(v))
    aid = (max(ids) + 1) if ids else 1
    nid = aid
    abstract = OxmlElement('w:abstractNum'); abstract.set(qn('w:abstractNumId'), str(aid))
    mtl = OxmlElement('w:multiLevelType'); mtl.set(qn('w:val'), 'hybridMultilevel'); abstract.append(mtl)
    lvl = OxmlElement('w:lvl'); lvl.set(qn('w:ilvl'), '0')
    start = OxmlElement('w:start'); start.set(qn('w:val'), '1'); lvl.append(start)
    fmt = OxmlElement('w:numFmt'); fmt.set(qn('w:val'), 'decimal'); lvl.append(fmt)
    txt = OxmlElement('w:lvlText'); txt.set(qn('w:val'), '[%1]'); lvl.append(txt)
    jc = OxmlElement('w:lvlJc'); jc.set(qn('w:val'), 'left'); lvl.append(jc)
    ppr = OxmlElement('w:pPr')
    ind = OxmlElement('w:ind'); ind.set(qn('w:left'), '420'); ind.set(qn('w:hanging'), '420'); ppr.append(ind)
    lvl.append(ppr)
    abstract.append(lvl)
    numbering.append(abstract)
    num = OxmlElement('w:num'); num.set(qn('w:numId'), str(nid))
    ref = OxmlElement('w:abstractNumId'); ref.set(qn('w:val'), str(aid)); num.append(ref)
    numbering.append(num)
    return str(nid)


def add_body_para(doc, text, style=None):
    """正文段落；[数字] 引用自动转上标（纯静态）"""
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    pos = 0
    for m in CITE.finditer(text):
        if m.start() > pos:
            p.add_run(text[pos:m.start()])
        r = p.add_run(m.group(0))
        r.font.superscript = True
        if FONT_OVERRIDE:
            r.font.size = Pt(12)
        pos = m.end()
    if pos < len(text):
        p.add_run(text[pos:])
    return p


def add_heading(doc, text, level):
    """优先用 Heading 样式（进 TOC）；模板缺该样式时退化为手动加粗段落并提示"""
    name = 'Heading %d' % level
    if _has_style(doc, name):
        return add_body_para(doc, text, style=name)
    if not getattr(add_heading, '_warned', False):
        print('提示: 模板缺 %r 等标题样式，标题退化为手动格式（目录域将为空，请改用含标题样式的校模板）' % name,
              file=sys.stderr)
        add_heading._warned = True
    p = doc.add_paragraph()
    sizes = {1: 16, 2: 14, 3: 12}
    set_font(p.add_run(text), chinese='黑体', size=sizes.get(level, 12), bold=True, force=True)
    return p


def render_table(doc, rows):
    if not rows:
        return
    cols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=cols)
    if TABLE_STYLE:
        try:
            tbl.style = TABLE_STYLE
        except KeyError:
            print('warn: 模板中无表格样式 %r，改用 Word 默认网格表' % TABLE_STYLE, file=sys.stderr)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j in range(cols):
            cell = tbl.cell(i, j)
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 修复 #11-2：清除 Normal 首行缩进，防表格内容悬挂
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.left_indent = Pt(0)
            txt = row[j] if j < len(row) else ''
            run = para.add_run(txt)
            # 表格字体是硬要求：永远显式写（force=True）
            set_font(run, chinese='黑体' if i == 0 else '宋体', size=10.5, bold=(i == 0), force=True)


def parse_md(path):
    with open(path, encoding='utf-8') as f:
        lines = [l.rstrip('\n') for l in f]
    cover, abstract, refs, body = [], [], [], []
    section = None
    for l in lines:
        s = l.strip()
        if s == '__COVER__': section = 'cover'; continue
        if s == '__END_COVER__': section = None; continue
        if s == '__ABSTRACT__': section = 'abstract'; continue
        if s == '__END_ABSTRACT__': section = None; continue
        if s == '__REFERENCES__': section = 'refs'; continue
        if s == '__END__': section = None; continue
        if section == 'cover': cover.append(s)
        elif section == 'abstract': abstract.append(s)
        elif section == 'refs':
            if s: refs.append(s)
        else: body.append(s)
    return cover, abstract, body, refs


def _has_style(doc, name):
    return any(s.name == name for s in doc.styles)


def _pick_table_style(doc, preferred, fallbacks):
    for name in [preferred] + list(fallbacks):
        if name and _has_style(doc, name):
            return name
    return None


def resolve_template(value):
    """返回 (Document 实例, 实际模式名, FONT_OVERRIDE, TABLE_STYLE)"""
    if value in (None, '', 'word'):
        doc = Document()
        return doc, 'word', False, _pick_table_style(doc, 'Table Grid', ['网格表', '网格型', '三线表'])
    if value == 'standard':
        tpl = os.path.abspath(STANDARD_TPL)
        if not os.path.exists(tpl):
            sys.exit('找不到技能内置模板：%s' % tpl)
        doc = Document(tpl)
        return doc, 'standard', True, _pick_table_style(doc, '三线表', ['Table Grid'])
    tpl = os.path.abspath(value)
    if not os.path.exists(tpl):
        sys.exit('找不到模板文件：%s' % tpl)
    doc = Document(tpl)
    style = _pick_table_style(doc, '三线表', ['Table Grid', '网格表', '网格型'])
    if style != '三线表':
        print('提示: 校模板无「三线表」样式，已回退到 %r；若学校要求三线表，请在模板里定义' % style,
              file=sys.stderr)
    for h in ('Heading 1', 'Heading 2', 'Heading 3'):
        if not _has_style(doc, h):
            print('提示: 校模板缺样式 %r，将用 Word 默认同名样式' % h, file=sys.stderr)
    return doc, 'custom', False, style


def main():
    ap = argparse.ArgumentParser(description='markdown → docx（中文论文/报告）')
    ap.add_argument('md', help='content.md 路径')
    ap.add_argument('out', nargs='?', help='输出 docx（缺省 = 同名 .docx）')
    ap.add_argument('--template', default='word',
                    help="word（默认，Word 默认版式）| standard（技能自带开箱版式）| <路径.docx>（校模板）")
    args = ap.parse_args()

    global FONT_OVERRIDE, TABLE_STYLE
    doc, mode, FONT_OVERRIDE, TABLE_STYLE = resolve_template(args.template)

    md_path = os.path.abspath(args.md)
    out_path = os.path.abspath(args.out) if args.out else (
        md_path[:-3] + '.docx' if md_path.lower().endswith('.md') else md_path + '.docx')
    cover, abstract, body, refs = parse_md(md_path)

    # 封面节（无页码）
    sec0 = doc.sections[0]
    sec0.footer.is_linked_to_previous = False
    for _ in range(5):
        doc.add_paragraph()
    if cover:
        if FONT_OVERRIDE:
            title = doc.add_paragraph(); title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(title.add_run(cover[0]), chinese='黑体', size=22, bold=True)
        else:
            title = doc.add_paragraph(style='Title') if _has_style(doc, 'Title') else doc.add_paragraph()
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            title.add_run(cover[0])
        if len(cover) > 1:
            if FONT_OVERRIDE:
                sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_font(sub.add_run(cover[1]), chinese='黑体', size=16, bold=True)
            else:
                sub = doc.add_paragraph(style='Subtitle') if _has_style(doc, 'Subtitle') else doc.add_paragraph()
                sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
                sub.add_run(cover[1])
        for _ in range(8):
            doc.add_paragraph()
        for item in cover[2:]:
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(item), size=14)

    # 正文节（页码从 1）
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    restart_page_number(sec1)
    add_page_footer(sec1)

    # 摘要
    add_heading(doc, '摘  要', 1)
    for l in abstract:
        if l.startswith('摘要：'):
            add_body_para(doc, l[3:].strip())
        elif l.startswith('关键词：'):
            p = doc.add_paragraph()
            r = p.add_run('关键词：'); set_font(r, chinese='黑体', size=12, bold=True)
            r = p.add_run(l[4:].strip()); set_font(r, size=12)

    # 目录
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if FONT_OVERRIDE:
        p.paragraph_format.space_before = Pt(18); p.paragraph_format.space_after = Pt(12)
        set_font(p.add_run('目  录'), chinese='黑体', size=16, bold=True)
    else:
        p.add_run('目  录').bold = True
    add_toc(doc)

    # 正文
    table_buf, in_table = [], False
    for l in body:
        if l.startswith('# '):
            add_heading(doc, l[2:].strip(), 1)
        elif l.startswith('## '):
            add_heading(doc, l[3:].strip(), 2)
        elif l.startswith('### '):
            add_heading(doc, l[4:].strip(), 3)
        elif l.startswith('|'):
            in_table = True
            table_buf.append([c.strip() for c in l.strip('|').split('|')])
        else:
            if in_table:
                render_table(doc, table_buf)
                table_buf, in_table = [], False
            # 修复 #11-1：表题识别用「表+数字+空格」前缀
            if TABLE_CAPTION.match(l) and '|' not in l:
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_font(p.add_run(l), chinese='黑体', size=10.5, bold=True)
            elif l:
                add_body_para(doc, l)
    if in_table:
        render_table(doc, table_buf)

    # 参考文献（自动编号，悬挂 0.74cm）
    add_heading(doc, '参考文献', 1)
    num_id = setup_ref_numbering(doc)
    for ref in refs:
        p = doc.add_paragraph()
        ppr = p._p.get_or_add_pPr()
        numpr = OxmlElement('w:numPr')
        ilvl = OxmlElement('w:ilvl'); ilvl.set(qn('w:val'), '0')
        numid = OxmlElement('w:numId'); numid.set(qn('w:val'), num_id)
        numpr.append(ilvl); numpr.append(numid)
        ppr.append(numpr)
        set_font(p.add_run(ref), size=10.5)
        if FONT_OVERRIDE:
            p.paragraph_format.line_spacing = 1.5

    enable_update_fields(doc)
    doc.save(out_path)
    print('saved: %s  (template=%s)' % (out_path, mode))


if __name__ == '__main__':
    main()

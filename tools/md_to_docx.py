# -*- coding: utf-8 -*-
"""通用 markdown → docx 生成器（chinese-academic-paper-writing 技能内置）

用法：
    python md_to_docx.py <content.md> [输出.docx]
    输出缺省 = 输入文件名去 .md 加 .docx（生成在输入同目录）

输入 content.md 约定（与技能工作流配套）：
    __COVER__       简单封面（不署名）：首行主标题、次行副标题、其后「实习单位：…」「报告日期：…」等居中信息行
    __END_COVER__
    __ABSTRACT__    中文摘要：首行「摘要：…」，末行「关键词：…」（关键词标题黑体加粗）
    __END_ABSTRACT__
    # / ## / ###    三级标题（Heading 1/2/3，1 级居中分页并进 TOC）
    表格行          表格题注行用「表N …」开头（表题黑体加粗五号居中），其后连续「|a|b|c|」行渲染为三线表
    正文段          普通段落；「[数字]」引用自动转上标（纯静态，不联动）
    __REFERENCES__  其后每行一条参考文献（WPS 自动编号 [%1]，悬挂 0.74cm）
    __END__

内置修复（反面教材 #11）：
    1) 表题识别用 ^表\d+[ 　] 前缀，禁用 startswith('表')——「表面完整性…」不会被误判为表题；
    2) 三线表单元格段落显式清除 Normal 首行缩进（first_line_indent=0），内容正常居中不悬挂。

版式来源：技能 templates/standard.docx（页面/字体/标题/三线表样式已按 GB/T 7713.1-2025 与高校通行做法定义）。
目录：TOC 域 + <w:updateFields/>（WPS/Word 打开提示更新即自动生成）；页码：封面节不编，正文节从 1 起。
依赖：python-docx（pip install python-docx）。
"""
import re
import os
import sys
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(TOOLS_DIR, '..', 'templates', 'standard.docx')

CITE = re.compile(r'\[(\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)\]')
TABLE_CAPTION = re.compile(r'^表\d+[ 　]')


def set_font(run, western='Times New Roman', chinese='宋体', size=12, bold=False):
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
    """WPS 自动编号：decimal 编号 [%1]，悬挂 0.74cm（=420twips）"""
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
        r.font.size = Pt(12)
        pos = m.end()
    if pos < len(text):
        p.add_run(text[pos:])
    return p


def render_table(doc, rows):
    if not rows:
        return
    cols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=cols)
    tbl.style = '三线表'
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
            set_font(run, chinese='黑体' if i == 0 else '宋体', size=10.5, bold=(i == 0))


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


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    md_path = os.path.abspath(sys.argv[1])
    out_path = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else (
        md_path[:-3] + '.docx' if md_path.lower().endswith('.md') else md_path + '.docx')
    cover, abstract, body, refs = parse_md(md_path)
    doc = Document(TPL)
    # 封面节（无页码）
    sec0 = doc.sections[0]
    sec0.footer.is_linked_to_previous = False
    for _ in range(5):
        doc.add_paragraph()
    title = doc.add_paragraph(); title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run(cover[0]); set_font(r, chinese='黑体', size=22, bold=True)
    if len(cover) > 1:
        sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = sub.add_run(cover[1]); set_font(r, chinese='黑体', size=16, bold=True)
    for _ in range(8):
        doc.add_paragraph()
    for item in cover[2:]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(item); set_font(r, size=14)
    # 正文节（页码从 1）
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    restart_page_number(sec1)
    add_page_footer(sec1)
    # 摘要
    add_body_para(doc, '摘  要', style='Heading 1')
    for l in abstract:
        if l.startswith('摘要：'):
            add_body_para(doc, l[3:].strip())
        elif l.startswith('关键词：'):
            p = doc.add_paragraph()
            r = p.add_run('关键词：'); set_font(r, chinese='黑体', size=12, bold=True)
            r = p.add_run(l[4:].strip()); set_font(r, size=12)
    # 目录
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18); p.paragraph_format.space_after = Pt(12)
    r = p.add_run('目  录'); set_font(r, chinese='黑体', size=16, bold=True)
    add_toc(doc)
    # 正文
    table_buf, in_table = [], False
    for l in body:
        if l.startswith('# '):
            add_body_para(doc, l[2:].strip(), style='Heading 1')
        elif l.startswith('## '):
            add_body_para(doc, l[3:].strip(), style='Heading 2')
        elif l.startswith('### '):
            add_body_para(doc, l[4:].strip(), style='Heading 3')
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
                r = p.add_run(l); set_font(r, chinese='黑体', size=10.5, bold=True)
            elif l:
                add_body_para(doc, l)
    if in_table:
        render_table(doc, table_buf)
    # 参考文献（WPS 自动编号悬挂）
    add_body_para(doc, '参考文献', style='Heading 1')
    num_id = setup_ref_numbering(doc)
    for ref in refs:
        p = doc.add_paragraph()
        ppr = p._p.get_or_add_pPr()
        numpr = OxmlElement('w:numPr')
        ilvl = OxmlElement('w:ilvl'); ilvl.set(qn('w:val'), '0')
        numid = OxmlElement('w:numId'); numid.set(qn('w:val'), num_id)
        numpr.append(ilvl); numpr.append(numid)
        ppr.append(numpr)
        r = p.add_run(ref); set_font(r, size=10.5)
        p.paragraph_format.line_spacing = 1.5
    enable_update_fields(doc)
    doc.save(out_path)
    print('saved:', out_path)


if __name__ == '__main__':
    main()
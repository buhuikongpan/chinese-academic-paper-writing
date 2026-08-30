# -*- coding: utf-8 -*-
"""生成「格式样板.docx」：空内容、保留技能国标模板的全部格式（可复现）。

用途：直观对照国标/高校通行格式的样式展示——每种样式一段占位内容，
正式写作时按模板样式直接写即可。内容均为示例文字（已标注"示例"），
不含任何真实论文内容。

使用：
    python make_format_sample.py            # 在运行目录生成 格式样板.docx
    python make_format_sample.py 输出路径   # 指定输出

随后可运行 tools/wps_cross_refs.py 生成域联动版（演示正文引用跳转）。
输出后建议用 templates/audit_template.py --doc 复核格式项。
"""
import os
import re
import sys

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'standard.docx')
OUT = sys.argv[1] if len(sys.argv) > 1 else '格式样板.docx'

TITLE = '《基于小华智能体的制造业特化智能体构想研究》\n格式样板（空内容·保留全部格式）'

REF_EXAMPLES = [
    '示例作者一,示例作者二,等.示例期刊论文题名[J].示例刊名,2025,40(5):12-34.',
    '示例作者.示例网络首发论文题名[J/OL].示例学报,1-10[2026-08-30].https://link.cnki.net/urlid/示例.',
    '示例作者.示例学位论文题名[D].北京:示例大学,2025:20-30.',
    '示例作者.示例专著书名[M].北京:示例出版社,2023.',
    '示例标准号 示例标准名称[S].',
]

CIT_RE = re.compile(r'(\[\d+(?:[-,]\d+)*\])')


def find_ref_num_id(doc):
    """在模板 numbering 中查找 [%1] 自动编号的 numId。"""
    numbering = doc.part.numbering_part.element
    for num in numbering.findall(qn('w:num')):
        abid = num.find(qn('w:abstractNumId')).get(qn('w:val'))
        for ab in numbering.findall(qn('w:abstractNum')):
            if ab.get(qn('w:abstractNumId')) == abid:
                lvl = ab.find(qn('w:lvl'))
                lt = lvl.find(qn('w:lvlText')) if lvl is not None else None
                if lt is not None and lt.get(qn('w:val')) == '[%1]':
                    return num.get(qn('w:numId'))
    return None


def set_font(run, western='Times New Roman', chinese='宋体', size=12, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = western
    run.element.rPr.rFonts.set(qn('w:eastAsia'), chinese)


def add_body(doc, text):
    """正文段落：普通 run + 上标引用 run（引用标记为独立 run，供域联动转换）。"""
    p = doc.add_paragraph()
    pos = 0
    for m in CIT_RE.finditer(text):
        if m.start() > pos:
            set_font(p.add_run(text[pos:m.start()]))
        r = p.add_run(m.group(1))
        set_font(r)
        r.font.superscript = True
        pos = m.end()
    if pos < len(text):
        set_font(p.add_run(text[pos:]))
    return p


def add_table_sample(doc):
    doc.add_paragraph('表1 三线表示例（表题：宋体五号居中）', style='图表题')
    tbl = doc.add_table(rows=3, cols=3)
    tbl.style = '三线表'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [Cm(2.6), Cm(8.2), Cm(3.8)]
    rows = [['表头一', '表头二', '表头三'],
            ['示例单元格', '示例单元格', '示例单元格'],
            ['示例单元格', '示例单元格', '示例单元格']]
    for ci, w in enumerate(widths):
        tbl.columns[ci].width = w
    for ri, row in enumerate(rows):
        for ci, cell in enumerate(row):
            c = tbl.cell(ri, ci)
            c.width = widths[ci]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cp = c.paragraphs[0]
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.first_line_indent = Pt(0)
            rr = cp.add_run(cell)
            set_font(rr, size=10.5, bold=(ri == 0))
            if ri == 0:
                rr.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')


def add_toc(doc):
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.page_break_before = True
    tr = tp.add_run('目  录')
    set_font(tr, chinese='黑体', size=16, bold=True)
    toc_p = doc.add_paragraph()
    run = toc_p.add_run()
    fld_b = OxmlElement('w:fldChar'); fld_b.set(qn('w:fldCharType'), 'begin'); run._r.append(fld_b)
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve')
    instr.text = ' TOC \\o "1-3" \\h \\z \\u \\t "Heading 1;1;Heading 2;2;Heading 3;3" '
    run._r.append(instr)
    fld_s = OxmlElement('w:fldChar'); fld_s.set(qn('w:fldCharType'), 'separate'); run._r.append(fld_s)
    run2 = toc_p.add_run('（目录刷新：全选后 Ctrl+A → F9）')
    set_font(run2, size=10.5)
    fld_e = OxmlElement('w:fldChar'); fld_e.set(qn('w:fldCharType'), 'end')
    toc_p.runs[-1]._r.append(fld_e)


def main():
    doc = Document(TEMPLATE)
    doc.core_properties.title = TITLE.split('\n')[0]

    # 首页标题
    for i, line in enumerate(TITLE.split('\n')):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(24 if i == 0 else 6)
        p.paragraph_format.space_after = Pt(18 if i == 0 else 0)
        set_font(p.add_run(line), chinese='黑体', size=22 if i == 0 else 16, bold=True)

    add_toc(doc)

    # 摘要页示例（题名页后另起页；不进目录）
    ap = doc.add_paragraph()
    ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ap.paragraph_format.page_break_before = True
    ap.paragraph_format.space_before = Pt(12)
    ap.paragraph_format.space_after = Pt(12)
    set_font(ap.add_run('摘  要'), chinese='黑体', size=16, bold=True)
    add_body(doc, '（摘要示例文字：宋体小四、两端对齐、首行缩进，概括报告的研究对象、方法与结论，'
                  '一般 150～400 字。正式写作时替换为真实摘要。）')
    kp = doc.add_paragraph()
    set_font(kp.add_run('关键词：'), chinese='黑体', bold=True)
    set_font(kp.add_run('示例关键词一；示例关键词二；示例关键词三'))

    doc.add_paragraph('前言', style='Heading 1')
    add_body(doc, '本文件为「空内容·保留全部格式」的格式样板，用于对照国标与高校通行版式逐项核对。'
                  '下列各段落分别展示一级标题、二级标题、三级标题、正文、上标引用、表题、三线表、参考文献条目的实际样式，'
                  '正文文字均为示例，正式写作时替换为真实内容即可。样例索引参照 GB/T 7713.1-2025 结构要素[1]。')

    doc.add_paragraph('1 标题层级与正文示例', style='Heading 1')
    doc.add_paragraph('1.1 二级标题示例（黑体四号，左对齐顶格）', style='Heading 2')
    doc.add_paragraph('1.1.1 三级标题示例（黑体小四，左对齐顶格）', style='Heading 3')
    add_body(doc, '正文示例第一段：宋体小四、西文 Times New Roman、两端对齐、1.5 倍行距、首行缩进 2 字符。'
                  '标点示例：“全角双引号”、“全角单引号”、破折号——、范围号 2020～2025、百分比 12.5%、'
                  '术语首现括号注英文（Model Context Protocol, MCP）。')
    add_body(doc, '正文示例第二段：本段较短，用于演示段落长短节奏；其中含上标引用示例[1][2]，'
                  '引用编号位于句末标点之前[1]。域联动版本中 Ctrl+单击可跳转至文末对应文献。')

    add_table_sample(doc)
    doc.add_paragraph('图题/表题样式示例（宋体五号居中，不加粗）', style='图表题')

    doc.add_paragraph('参考文献', style='Heading 1')
    for i, item in enumerate(REF_EXAMPLES, 1):
        p = doc.add_paragraph(style='参考条目')
        pPr = p._p.get_or_add_pPr()
        numPr = OxmlElement('w:numPr')
        ilvl = OxmlElement('w:ilvl'); ilvl.set(qn('w:val'), '0')
        numId = OxmlElement('w:numId'); numId.set(qn('w:val'), str(find_ref_num_id(doc)))
        numPr.append(ilvl); numPr.append(numId)
        pPr.insert(1, numPr)
        set_font(p.add_run(item), size=10.5)
    add_body(doc, '注：以上为 GB/T 7714-2025 各文献类型著录骨架示例（[J]期刊、[J/OL]网络首发、[D]学位论文、'
                  '[M]图书、[S]标准），正式使用时一律替换为经知网核实的真实文献引文，不得直接沿用示例文字。')

    doc.save(OUT)
    print('已生成:', OUT)


if __name__ == '__main__':
    main()
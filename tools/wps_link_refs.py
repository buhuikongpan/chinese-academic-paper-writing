# -*- coding: utf-8 -*-
"""参考文献点击跳转（书签＋超链接）——wps_link_refs

适用：**备选方案**——仅当用户明确要「蓝色可点超链接」样式（如电子演示强调可点性）时使用；
域联动方案（wps_cross_refs 的 REF 域带 \h）已自带 Ctrl+单击跳转，一般无需本脚本（见
citation-refs.md §四·补）。
本脚本用 OOXML 原生书签（w:bookmarkStart/End）＋内部超链接（w:hyperlink w:anchor）实现
「点正文引用 → 跳参考文献编号」，Word/WPS 均支持；不做编号同步，编号变更走重新生成。

用法：
    python wps_link_refs.py 论文.docx [-o 论文_跳转.docx] [--keep-color]

输入约定：
    1) 正文引用标记为独立 run（本技能生成脚本 gen_docx 用 CIT.split 切分，满足）；
    2) 参考文献条目以 "[n]" 开头，位于标题为「参考文献」的段落之后；
    3) 表格单元格内的引用同样处理。
输出：新 docx（默认在原名后追加「_跳转」后缀），不修改输入文件。
默认把超链接文字保持黑色无下划线（学术文档观感）；加 --keep-color 保留默认超链接
蓝色下划线样式以强调可点击。
"""
import re
import sys
import argparse
import copy
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

CIT = re.compile(r'(\[\d+(?:[-,]\d+)*\])')
REF_LINE = re.compile(r'^\[\d+\]')


def plainify_rpr(rpr):
    """超链接 run 保持黑色无下划线（默认——学术文档正文引文不加彩色）。"""
    if rpr is None:
        return
    c = rpr.find(qn('w:color'))
    if c is None:
        c = OxmlElement('w:color')
        rpr.append(c)
    c.set(qn('w:val'), '000000')
    u = rpr.find(qn('w:u'))
    if u is not None:
        rpr.remove(u)


def first_num(text):
    return int(re.match(r'\[(\d+)', text).group(1))


def wrap_link(parent, run_el, anchor, tooltip, keep_color):
    """在 run 当前位置插入超链接容器，再把 run 移入其中（保持 rPr 与上标）。"""
    link = OxmlElement('w:hyperlink')
    link.set(qn('w:anchor'), anchor)
    link.set(qn('w:tooltip'), tooltip)
    rpr = run_el.find(qn('w:rPr'))
    if not keep_color:
        plainify_rpr(rpr)
    parent.replace(run_el, link)  # run 此刻仍是 parent 的子节点
    link.append(run_el)
    return link


def linkify_paragraph(p, keep_color, count):
    """处理一个段落的全部 w:r：全匹配的引用标记整体转超链接；混合文本按标记切分。"""
    for run in list(p.findall(qn('w:r'))):
        text = ''.join(t.text or '' for t in run.findall(qn('w:t')))
        if not text:
            continue
        if CIT.fullmatch(text):
            n = first_num(text)
            wrap_link(run.getparent(), run, 'Ref%d' % n, '跳转文献[%d]' % n, keep_color)
            count[0] += 1
            continue
        parts = CIT.split(text)
        if len(parts) <= 1:
            continue
        rpr = run.find(qn('w:rPr'))
        parent = run.getparent()
        idx = parent.index(run)
        parent.remove(run)
        for k, part in enumerate(parts):
            if not part:
                continue
            nr = OxmlElement('w:r')
            if rpr is not None:
                nr.append(copy.deepcopy(rpr))
                if not keep_color:
                    plainify_rpr(nr.find(qn('w:rPr')))
            t = OxmlElement('w:t')
            t.set(qn('xml:space'), 'preserve')
            t.text = part
            nr.append(t)
            parent.insert(idx + k, nr)
            if CIT.fullmatch(part):
                wrap_link(parent, nr, 'Ref%d' % first_num(part),
                          '跳转文献[%d]' % first_num(part), keep_color)
                count[0] += 1


def main():
    ap = argparse.ArgumentParser(description='WPS 参考文献点击跳转（书签＋超链接）')
    ap.add_argument('src', help='输入 docx')
    ap.add_argument('-o', '--out', help='输出 docx（缺省：原名_跳转.docx）')
    ap.add_argument('--keep-color', action='store_true',
                    help='保留超链接蓝色下划线外观（默认黑字无下划线）')
    args = ap.parse_args()

    doc = Document(args.src)
    paras = doc.paragraphs

    ref_idx = next((i for i, t in enumerate(paras) if t.text.strip() == '参考文献'), None)
    if ref_idx is None:
        sys.exit('未找到标题为「参考文献」的段落，无法定位文献条目，退出。')

    # 1) 参考文献条目加书签 Ref{n}
    bid = 0
    bookmarks = 0
    for p in paras[ref_idx + 1:]:
        m = REF_LINE.match(p.text.strip())
        if not m or not p.runs:
            continue
        n = int(m.group(0)[1:-1])
        bid += 1
        add_start = OxmlElement('w:bookmarkStart')
        add_start.set(qn('w:id'), str(bid))
        add_start.set(qn('w:name'), 'Ref%d' % n)
        add_end = OxmlElement('w:bookmarkEnd')
        add_end.set(qn('w:id'), str(bid))
        el = p._p
        if el.pPr is not None:
            el.pPr.addnext(add_start)
        else:
            el.insert(0, add_start)
        el.append(add_end)
        bookmarks += 1

    # 2) 正文段落（参考文献之前）的引用标记 → 内部超链接
    count = [0]
    for p in paras[:ref_idx]:
        linkify_paragraph(p._p, args.keep_color, count)

    # 3) 表格单元格内的引用标记同样处理
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    linkify_paragraph(p._p, args.keep_color, count)

    out = args.out or (args.src[:-5] + '_跳转.docx')
    doc.save(out)
    print('完成: 书签 %d 个，正文超链接 %d 处' % (bookmarks, count[0]))
    print('输出:', out)


if __name__ == '__main__':
    main()
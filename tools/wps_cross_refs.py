# -*- coding: utf-8 -*-
"""WPS/Word 通用：正文引用 → 书签+REF 域（交叉引用联动）——wps_cross_refs

背景：WPS 的 COM 兼容层没有 InsertCrossReference / Fields.Update 接口，但「书签+REF 域」
的 OOXML 文件在 WPS 中同样能正常显示、可「更新域」（F9 或右键）。本工具不经过 COM，
直接改写 OOXML 实现论文里最常见的交叉引用场景——参考文献编号联动：
  1) 参考文献条目编号 [n] 的数字部分用书签 BkLit{n} 包裹（括号保持静态文本）；
  2) 正文上标引用 [n] / [2-5] / [3,6,9] 转换为：`[` + REF{BkLit}域 + `]`
     （编号来自域，改参考文献编号后刷新域即全文同步；范围/混合引用拆多个 REF）；
  3) 在 word/settings.xml 写入 <w:updateFields w:val="true"/>：Word/WPS 打开文档即自动
     提示更新所有域（目录、交叉引用、图/表 SEQ 编号一并刷新），无需手动 F9。

用法：
    python wps_cross_refs.py 论文.docx [-o 论文_域联动.docx] [--no-update-fields]

输入约定（与 tools/wps_link_refs.py 一致）：
    1) 正文引用标记为独立 run（本技能生成脚本用 CIT.split 切分，满足）；
    2) 参考文献条目以 "[n]" 开头，位于标题为「参考文献」的段落之后；
    3) 表格单元格内的引用同样处理。
输出：默认生成新文件（原名 + "_域联动"），不修改输入文件。

本工具生成的 REF 域带 `\h` 开关：编号自动同步 + Ctrl+单击跳转一体自带（Word「插入交叉引用」原生
结构），无需再叠加 wps_link_refs.py 的超链接包装（REF 域结果 run 无法再包超链接，叠加会冲突）。
联动（本工具）／纯静态（不生成域）选型在技能三段式 ① 询问时确认。

校验：生成后照常跑 tools/check_docx.py——REF 域缓存文本为原编号，段落 run 文本不变，
不影响编号递增/幽灵引用/上标抽查结果。
"""
import re
import sys

# Windows 控制台默认 GBK：emoji（✅❌⚠）会 UnicodeEncodeError → 降级为 '?'，不让评分脚本崩在打印上
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors='replace')
    except Exception:
        pass
import copy
import argparse
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

CIT = re.compile(r'(\[\d+(?:[-,]\d+)*\])')
REF_LINE = re.compile(r'^\[\d+\]')


def _make_run(rpr_src=None):
    r = OxmlElement('w:r')
    if rpr_src is not None:
        r.append(copy.deepcopy(rpr_src))
    return r


def make_text_run(text, rpr_src=None):
    """静态文本 run（保留来源 run 的 rPr，含上标设置）。"""
    r = _make_run(rpr_src)
    t = OxmlElement('w:t')
    t.set(qn('xml:space'), 'preserve')
    t.text = text
    r.append(t)
    return r


def make_ref_field(num, rpr_src=None):
    """单个 REF 域 run：BEGIN + instrText 'REF BkLit{n} \\h' + SEPARATE + 缓存数字 + END。

    缓存结果填原编号数字，域未刷新时文档显示也正确；刷新后显示书签内的最新编号。
    ⚠️ `\* MERGEFORMAT` 必须带：域刷新时会把结果 run 格式重置（实测 Word 无此开关时
    更新后结果 run 变无上标无字号；带开关则保留上标与字号——见 citation-refs.md §四）。
    """
    r = _make_run(rpr_src)
    fld_b = OxmlElement('w:fldChar')
    fld_b.set(qn('w:fldCharType'), 'begin')
    fld_b.set(qn('w:dirty'), 'true')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' REF BkLit{0} \\h \\* MERGEFORMAT '.format(num)
    fld_s = OxmlElement('w:fldChar')
    fld_s.set(qn('w:fldCharType'), 'separate')
    t = OxmlElement('w:t')
    t.text = str(num)
    fld_e = OxmlElement('w:fldChar')
    fld_e.set(qn('w:fldCharType'), 'end')
    for el in (fld_b, instr, fld_s, t, fld_e):
        r.append(el)
    return r


def citation_to_fragments(text, rpr_src):
    """'[2-5]' → ['[', REF(2), '-', REF(5), ']'] 的元素列表（静态文本用 run，编号用域）。

    注意：原实现按字符遍历，两位数编号（如 [10]）会把 nums 消耗两次导致 IndexError
    （文献量 ≥10 时必现）——现改为按连续数字串整体消费一个 REF 域。
    """
    nums = [int(n) for n in re.findall(r'\d+', text)]
    frags = []
    i = 0
    j = 0
    while j < len(text):
        ch = text[j]
        if ch == '[' or ch == ']':
            frags.append(make_text_run(ch, rpr_src))
            j += 1
        elif ch.isdigit():
            m = re.match(r'\d+', text[j:])
            frags.append(make_ref_field(nums[i], rpr_src))
            i += 1
            j += m.end()
        else:  # '-' 或 ','
            frags.append(make_text_run(ch, rpr_src))
            j += 1
    return frags


def replace_run_with(parent, run_el, new_els):
    """用新的元素序列替换一个 w:r（保持顺序与位置）。"""
    idx = parent.index(run_el)
    parent.remove(run_el)
    for k, el in enumerate(new_els):
        parent.insert(idx + k, el)


def linkify_paragraph(p, count):
    """处理一个段落的全部 w:r：全匹配的引用标记整段转域序列；混合文本按标记切分。"""
    for run in list(p.findall(qn('w:r'))):
        text = ''.join(t.text or '' for t in run.findall(qn('w:t')))
        if not text:
            continue
        rpr = run.find(qn('w:rPr'))
        if CIT.fullmatch(text):
            replace_run_with(p, run, citation_to_fragments(text, rpr))
            count[0] += 1
            continue
        parts = CIT.split(text)
        if len(parts) <= 1:
            continue
        parent = run.getparent()
        idx = parent.index(run)
        parent.remove(run)
        new_els = []
        for part in parts:
            if not part:
                continue
            if CIT.fullmatch(part):
                new_els.extend(citation_to_fragments(part, rpr))
                count[0] += 1
            else:
                new_els.append(make_text_run(part, rpr))
        for k, el in enumerate(new_els):
            parent.insert(idx + k, el)


def next_bookmark_id(doc):
    """文档现有书签最大 id + 1，避免与已有书签（wps_link_refs 生成的 Ref{n}）冲突。"""
    max_id = 0
    for el in doc.element.body.iter(qn('w:bookmarkStart')):
        try:
            max_id = max(max_id, int(el.get(qn('w:id'))))
        except (TypeError, ValueError):
            pass
    return max_id + 1


def bookmark_ref_numbers(doc, paras, ref_idx, bid):
    """参考文献条目 [n] 的数字部分用书签包裹；[、] 保持静态文本。返回（书签数, 起始id）。"""
    done = 0
    for p in paras[ref_idx + 1:]:
        m = REF_LINE.match(p.text.strip())
        if not m or not p.runs:
            continue
        n = int(m.group(0)[1:-1])
        el = p._p
        # 找到包含 ^[n] 前缀的 run，拆成 '[' + 数字(书签) + ']尾文'
        found = False
        for run in list(el.findall(qn('w:r'))):
            text = ''.join(t.text or '' for t in run.findall(qn('w:t')))
            mm = re.match(r'^\[(\d+)\]', text)
            if not mm:
                continue
            num = mm.group(1)
            head = '[' + num + ']'
            tail = text[len(head):]
            rpr = run.find(qn('w:rPr'))
            parent = run.getparent()
            idx = parent.index(run)
            parent.remove(run)
            num_el = make_text_run(num, rpr)
            # 书签起止必须与数字 run 相邻（REF 只取书签内含文本）
            b_start = OxmlElement('w:bookmarkStart')
            b_start.set(qn('w:id'), str(bid))
            b_start.set(qn('w:name'), 'BkLit%d' % n)
            b_end = OxmlElement('w:bookmarkEnd')
            b_end.set(qn('w:id'), str(bid))
            seq = [make_text_run('[', rpr), b_start, num_el, b_end, make_text_run(']', rpr)]
            if tail:
                seq.append(make_text_run(tail, rpr))
            for k, eln in enumerate(seq):
                parent.insert(idx + k, eln)
            bid += 1
            done += 1
            found = True
            break
        # 兼容：编号 run 与正文内容混在同一 run 但开头不是 [n]（异常结构，跳过并警告）
        if not found:
            print('  ⚠️ 跳过无法书签化的条目: %s' % p.text[:30])
    return done, bid


def enable_update_fields(doc):
    """word/settings.xml 写 <w:updateFields w:val="true"/>：打开文档即提示更新全部域。"""
    settings = doc.settings.element
    if settings.find(qn('w:updateFields')) is not None:
        return False
    uf = OxmlElement('w:updateFields')
    uf.set(qn('w:val'), 'true')
    compat = settings.find(qn('w:compat'))
    if compat is not None:
        compat.addprevious(uf)
    else:
        settings.append(uf)
    return True


def main():
    ap = argparse.ArgumentParser(description='WPS/Word 参考文献交叉引用（书签+REF 域）')
    ap.add_argument('src', help='输入 docx')
    ap.add_argument('-o', '--out', help='输出 docx（缺省：原名_域联动.docx）')
    ap.add_argument('--no-update-fields', action='store_true',
                    help='不写入 <w:updateFields>（打开文档不自动提示更新域）')
    args = ap.parse_args()

    doc = Document(args.src)
    paras = doc.paragraphs
    ref_idx = next((i for i, t in enumerate(paras) if t.text.strip() == '参考文献'), None)
    if ref_idx is None:
        sys.exit('未找到标题为「参考文献」的段落，无法定位文献条目，退出。')

    # 1) 参考文献条目编号书签化
    bid = next_bookmark_id(doc)
    bookmarks, bid = bookmark_ref_numbers(doc, paras, ref_idx, bid)

    # 2) 正文引用 → REF 域（参考文献之前的所有正文段落）
    count = [0]
    for p in paras[:ref_idx]:
        linkify_paragraph(p._p, count)

    # 3) 表格单元格内的引用同样处理
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    linkify_paragraph(p._p, count)

    # 4) settings.xml 写入 updateFields
    uf = not args.no_update_fields and enable_update_fields(doc)

    out = args.out or (args.src[:-5] + '_域联动.docx')
    doc.save(out)
    print('完成: 文献书签 %d 个，正文 REF 域 %d 处%s' % (
        bookmarks, count[0], '，已写 <w:updateFields/>（打开自动更新）' if uf else ''))
    print('输出:', out)
    print('提示: WPS/Word 打开后按 Ctrl+A → F9（或运行 tools/wps_refresh_fields.js 宏）可再手动刷新')


if __name__ == '__main__':
    main()

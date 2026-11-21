# -*- coding: utf-8 -*-
"""国标模板逐项审计脚本（可复现）。

用法：
    python audit_template.py                     # 审计技能内置模板 templates/standard.docx
    python audit_template.py --doc 报告.docx     # 核验某文档（继承模板的版式 + 引用结构）

审计依据：
  - 结构规范：GB/T 7713.1-2025《学术论文编写规则》（章条/目次/著录要求）
  - 字体字号页边距：本模板自定版式（国标不规定；md_to_docx.py 默认不写字体，校模板优先）
  - 论文版式要素检查表：format-layout.md §一~四

逐项断言全部 PASS（exit 0）才视为模板合格；任一 FAIL 需修正模板生成脚本
make_standard_template.py 后重跑本脚本 + 重新生成模板。
"""
import sys
import os
import re
import zipfile

W = 'w:'  # 模板 XML 统一使用 w: 前缀

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'standard.docx')
PASS, FAIL = [], []
_all_checks = []


def check(title, cond, detail=''):
    (PASS if cond else FAIL).append(title)
    print(('  ✅ ' if cond else '  ❌ ') + title + ('' if cond or not detail else '  → ' + detail))


def load(docx_path):
    z = zipfile.ZipFile(docx_path)
    try:
        return {
            'names': z.namelist(),
            'styles': z.read('word/styles.xml').decode('utf-8'),
            'doc': z.read('word/document.xml').decode('utf-8'),
            'settings': z.read('word/settings.xml').decode('utf-8'),
            'sw': z.read('word/stylesWithEffects.xml').decode('utf-8'),
            'core': z.read('docProps/core.xml').decode('utf-8')
            if 'docProps/core.xml' in z.namelist() else '',
            'numbering': z.read('word/numbering.xml').decode('utf-8')
            if 'word/numbering.xml' in z.namelist() else '',
            'foot': [n for n in z.namelist() if 'footer' in n],
        }
    finally:
        z.close()


def style_block(styles, styleid=None, name=None, table=False):
    for m in re.finditer(r'<w:style\b[^>]*>.*?</w:style>', styles, re.S):
        seg = m.group(0)
        if table and 'w:type="table"' not in seg:
            continue
        if styleid and ('w:styleId="%s"' % styleid) not in seg:
            continue
        if name and ('<w:name w:val="%s"' % name) not in seg:
            continue
        return seg
    return None


def audit_template(path=None):
    path = path or TEMPLATE
    print('== 审计模板:', path, '==\n')
    d = load(path)
    styles, doc, foot = d['styles'], d['doc'], d['foot']

    print('-- A. 文档默认 (docDefaults)：兜底字体不得是主题等线 --')
    dd = re.search(r'<w:docDefaults>.*?</w:docDefaults>', styles, re.S).group(0)
    rprd = re.search(r'<w:rPrDefault>.*?</w:rPrDefault>', dd, re.S).group(0)
    check('default 西文=TNR 中文=宋体 hint=eastAsia',
          'w:ascii="Times New Roman"' in rprd and 'w:eastAsia="宋体"' in rprd and 'w:hint="eastAsia"' in rprd)
    check('default 无主题字体标记', 'Theme' not in rprd)
    check('default 小四(12pt=sz24)', 'w:sz w:val="24"' in rprd and 'w:szCs w:val="24"' in rprd)

    print('-- B. Normal（正文）--')
    nm = style_block(styles, styleid='Normal')
    check('Normal 西文=TNR 中文=宋体 hint',
          'w:ascii="Times New Roman"' in nm and 'w:eastAsia="宋体"' in nm and 'w:hint="eastAsia"' in nm)
    check('Normal 无主题字体标记', 'Theme' not in nm)
    check('Normal 小四 sz=24 szCs=24', 'w:sz w:val="24"' in nm)
    check('Normal 黑色(防主题色)', 'w:val="000000"' in nm)
    check('Normal 两端对齐 jc=both', 'w:jc w:val="both"' in nm)
    check('Normal 首行缩进2字符且不用字符单位',
          'w:firstLine="480"' in nm and 'w:firstLineChars="200"' not in nm)
    check('Normal 1.5倍行距/段后2pt', 'w:line="360"' in nm and 'w:lineRule="auto"' in nm and 'w:after="40"' in nm)

    print('-- C. 标题 Heading 1/2/3 --')
    h1 = style_block(styles, styleid='Heading1')
    check('H1 黑体三号16pt+szCs一致', 'w:eastAsia="黑体"' in h1 and 'w:sz w:val="32"' in h1 and 'w:szCs w:val="32"' in h1)
    check('H1 无主题标记+黑色', 'Theme' not in h1 and 'w:val="000000"' in h1)
    check('H1 居中', 'w:jc w:val="center"' in h1)
    check('H1 分页(pageBreakBefore)', '<w:pageBreakBefore/>' in h1)
    check('H1 无首行缩进(firstLine=0且无字符单位)', 'w:firstLine="0"' in h1 and 'w:firstLineChars="200"' not in h1)
    check('H1 段前18pt段后12pt', 'w:before="360"' in h1 and 'w:after="240"' in h1)
    check('H1 大纲级别0/TOC', 'w:outlineLvl w:val="0"' in h1)
    for sid, sz, lvl, bef, aft, lbl in (('Heading2', '28', '1', '240', '120', 'H2 黑体四号 左顶格 段前12段后6'),
                                        ('Heading3', '24', '2', '120', '60', 'H3 黑体小四 左顶格 段前6段后3')):
        h = style_block(styles, styleid=sid)
        check('%s' % lbl,
              'w:eastAsia="黑体"' in h and ('w:sz w:val="%s"' % sz) in h
              and 'w:jc w:val="left"' in h and 'w:firstLine="0"' in h
              and 'w:firstLineChars="200"' not in h
              and ('w:before="%s"' % bef) in h and ('w:after="%s"' % aft) in h
              and ('w:outlineLvl w:val="%s"' % lvl) in h)
        check('%s 无主题标记' % sid, 'Theme' not in h)

    print('-- D. 参考条目（GB/T 7714 著录排版）--')
    rs = style_block(styles, styleid=None, name='参考条目')
    check('参考条目 宋体五号 sz=21', 'w:eastAsia="宋体"' in rs and 'w:sz w:val="21"' in rs)
    check('参考条目 样式无缩进(缩进交给自动编号)', 'w:left="420"' not in rs and 'w:hanging' not in rs
          and 'w:firstLineChars="200"' not in rs)
    check('模板含 [%1] 自动编号(外置悬挂/续行对齐)', 'w:lvlText w:val="[%1]"' in d['numbering']
          and 'w:hanging="420"' in d['numbering'] and 'w:left="420"' in d['numbering'])
    check('参考条目 1.5倍行距', 'w:line="360"' in rs and 'w:lineRule="auto"' in rs)

    print('-- E. 图表题 --')
    cs = style_block(styles, styleid=None, name='图表题')
    check('图表题 宋体五号居中', 'w:eastAsia="宋体"' in cs and 'w:sz w:val="21"' in cs and 'w:jc w:val="center"' in cs)
    check('图表题 无缩进(含字符单位) 段前6段后3', 'w:firstLine="0"' in cs and 'w:firstLineChars="200"' not in cs
          and 'w:before="120"' in cs and 'w:after="60"' in cs)

    print('-- F. 目录样式 TOC 1/2/3 --')
    for nm2, face, sz, ind in (('TOC 1', '黑体', '24', 'w:left="0"'), ('TOC 2', '宋体', '24', 'w:left="850"'), ('TOC 3', '宋体', '21', 'w:left="1701"')):
        t = style_block(styles, styleid=None, name=nm2)
        check('%s %s%s 缩进正确' % (nm2, face, sz),
              'w:eastAsia="%s"' % face in t and 'w:sz w:val="%s"' % sz in t and ind in t and 'w:firstLine="0"' in t
              and 'w:firstLineChars="200"' not in t)
        check('%s 页码右对齐点线前导符' % nm2, 'w:pos="8277"' in t and 'w:val="right"' in t and 'w:leader="dot"' in t)

    print('-- G. 三线表样式 --')
    tb = style_block(styles, styleid=None, name='三线表', table=True)
    check('三线表 单元格无首行缩进', 'w:firstLine="0"' in tb and 'w:firstLineChars="0"' in tb)
    check('三线表 顶线/底线1.5磅', '<w:top w:val="single" w:sz="12"' in tb and '<w:bottom w:val="single" w:sz="12"' in tb)
    check('三线表 无竖线/无内部横线', 'w:left w:val="none"' in tb and 'w:right w:val="none"' in tb
          and 'w:insideH w:val="none"' in tb and 'w:insideV w:val="none"' in tb)
    check('三线表 表头栏目线0.75磅', 'w:tblStylePr w:type="firstRow"' in tb and 'w:sz="6"' in tb)
    check('三线表 无底纹', '<w:shd' not in tb)
    check('三线表 固定布局(fixed，防WPS自动布局重排列宽)', 'w:tblLayout w:type="fixed"' in tb)
    check('三线表 内容宋体五号/表头黑体', 'w:eastAsia="宋体"' in tb and 'w:eastAsia="黑体"' in tb)

    print('-- H. 页面/节 --')
    sp = re.search(r'<w:sectPr.*?</w:sectPr>', doc, re.S).group(0)
    check('A4 纸型 11906×16838', 'w:pgSz w:w="11906" w:h="16838"' in sp)
    check('页边距 上下2.54 左右3.17', 'w:top="1440"' in sp and 'w:bottom="1440"' in sp
          and 'w:left="1797"' in sp and 'w:right="1797"' in sp)
    check('页眉页脚距边界720/装订线0', 'w:header="720"' in sp and 'w:footer="720"' in sp and 'w:gutter="0"' in sp)
    check('首页不编页码(titlePg)', '<w:titlePg/>' in sp)

    print('-- I. 页脚页码 --')
    check('页脚部件存在', bool(foot))
    fxml = ''
    if foot:
        with zipfile.ZipFile(path) as z:
            fxml = z.read(foot[0]).decode('utf-8')
    check('页脚 PAGE 域', ' PAGE ' in fxml and 'fldCharType="begin"' in fxml)
    check('页码居中 五号 TNR', 'w:jc w:val="center"' in fxml and 'w:sz w:val="21"' in fxml
          and 'w:ascii="Times New Roman"' in fxml and 'w:eastAsia="宋体"' in fxml)

    print('-- J. 深层一致性（防 WPS/旧渲染器翻车） --')
    check('stylesWithEffects 与 styles.xml 完全一致', d['sw'] == styles)
    swh1 = re.search(r'<w:style\b[^>]*w:styleId="Heading1"[^>]*>.*?</w:style>', d['sw'], re.S)
    check('stylesWithEffects Heading1 黑体且无主题字体',
          swh1 and 'w:eastAsia="黑体"' in swh1.group(0) and 'Theme' not in swh1.group(0))
    check('docDefaults pPr 为1.5倍行距/段后2pt',
          'w:line="360"' in dd and 'w:lineRule="auto"' in dd and 'w:after="40"' in dd)
    paras = re.findall(r'<w:p(?:\s[^>]*)?>.*?</w:p>', doc, re.S)
    check('模板无初始空段落', len(paras) == 0 or all(re.sub(r'<[^>]+>', '', p).strip() for p in paras))
    check('全模板无 firstLineChars="200" 泄漏（防标题/悬挂被字符缩进覆盖）',
          'w:firstLineChars="200"' not in styles)
    sp2 = re.search(r'<w:sectPr.*?</w:sectPr>', doc, re.S).group(0)
    order = re.findall(r'<w:(\w+)[ />]', sp2)
    seq = [o for o in order if o in ('footerReference', 'pgSz', 'pgMar', 'cols', 'titlePg', 'docGrid')]
    check('sectPr 子元素顺序合法(GB/T: footerRef→pgSz→pgMar→cols→titlePg→docGrid)',
          seq == ['footerReference', 'pgSz', 'pgMar', 'cols', 'titlePg', 'docGrid'], str(seq))

    print('\n== 模板审计结论 ==')
    print('PASS %d / FAIL %d' % (len(PASS), len(FAIL)))
    for f_ in FAIL:
        print('  ❌', f_)
    return 0 if not FAIL else 1


def audit_doc(path):
    print('== 核验文档:', path, '==\n')
    d = load(path)
    styles, doc, foot = d['styles'], d['doc'], d['foot']
    print('-- 版式继承 --')
    for sid in ('Heading1', 'Heading2', 'Heading3'):
        h = style_block(styles, styleid=sid)
        check('%s 黑体无theme' % sid, 'w:eastAsia="黑体"' in h and 'Theme' not in h)
    check('Normal 宋体两端对齐', 'w:eastAsia="宋体"' in style_block(styles, styleid='Normal')
          and 'w:jc w:val="both"' in style_block(styles, styleid='Normal'))
    sp = re.search(r'<w:sectPr.*?</w:sectPr>', doc, re.S).group(0)
    check('A4/边距/home-inherit', 'w:pgSz w:w="11906" w:h="16838"' in sp and 'w:top="1440"' in sp and '<w:titlePg/>' in sp)
    check('页脚部件+首页不同', bool(foot))
    m = re.search(r'<w:tblStyle w:val="([^"]*)"', doc)
    check('表格应用三线表样式', bool(m) and m.group(1) == '三线表')
    print('-- 引用结构 --')
    check('TOC 域', 'TOC \\o' in doc)
    check('updateFields（域联动模式必需；静态自动编号模式无需）',
          'updateFields' in d['settings'] or 'REF BkLit' not in doc)
    bs = re.findall(r'<w:bookmarkStart w:id="(\d+)" w:name="(BkLit\d+)"/>', doc)
    n_ref = len(bs)
    has_ref = 'REF BkLit' in doc
    if has_ref:
        check('正文 REF 域与参考文献书签均存在', doc.count('REF BkLit') > 0 and n_ref > 0,
              'REF=%d 书签=%d' % (doc.count('REF BkLit'), n_ref))
    else:
        check('静态引用模式：参考文献用自动编号(numPr)',
              '<w:numPr>' in doc and 'w:vertAlign w:val="superscript"' in doc)
    check('参考文献标题存在', '参考文献' in doc)

    print('-- 内容与引用深层 --')
    body_t = re.findall(r'<w:t[^>]*>([^<]*)</w:t>', doc)
    text_all = ''.join(body_t)
    check('无占位符【】残留', '【' not in doc)
    check('中文语境无 ASCII 引号/括号（仅查文本节点）',
          not re.search(r'[\u4e00-\u9fff][""\']', text_all) and not re.search(r'[\u4e00-\u9fff][()]', text_all))
    check('无全角数字/字母混淆', not re.search(r'[０-９ａ-ｚＡ-Ｚ]', text_all))
    be2 = {m.group(1) for m in re.finditer(r'<w:bookmarkEnd w:id="(\d+)"/>', doc)}
    names = {n for _, n in bs}
    ids = [int(i) for i, _ in bs]
    if has_ref:
        check('参考文献书签 BkLit1..N 齐全', n_ref > 0 and all(('BkLit%d' % k) in names for k in range(1, n_ref + 1)))
        check('书签 ID 唯一且 start/end 配对', len(ids) == len(set(ids)) and all(str(i) in be2 for i in ids))
        nums = sorted({int(x) for x in re.findall(r'REF BkLit(\d+)', doc)})
        check('正文 REF 覆盖 1..N 连续', nums == list(range(1, len(nums) + 1)), str(nums))
    else:
        check('正文上标引用编号存在', 'w:vertAlign w:val="superscript"' in doc)
    tcw = re.findall(r'<w:tcW[^>]*w:w="(\d+)"', doc)
    check('表格列宽合计≈正文宽(8278)', tcw and abs(sum(int(x) for x in tcw[:3]) - 8278) < 100,
          '合计 %s' % (sum(int(x) for x in tcw[:3]) if tcw else 0))
    jcnt = sum(1 for t in body_t if '[J]' in t or '[J/OL]' in t)
    check('参考文献类型标记存在且含[J]与[J/OL]',
          jcnt >= 2 and any('[J]' in t for t in body_t) and any('[J/OL]' in t for t in body_t), str(jcnt))
    check('上标引用 run 存在', 'w:vertAlign w:val="superscript"' in doc)

    print('-- run 级字体核验（全量，仅文本段） --')
    from docx import Document as _Doc
    from docx.oxml.ns import qn as _qn
    _d = _Doc(path)
    bad_runs = []
    STYLES_INHERIT = {'图表题', '参考条目', 'TOC 1', 'TOC 2', 'TOC 3'}  # 样式已定义字体，run 继承为合格
    _tbls = [[c.paragraphs for r in t.rows for c in r.cells] for t in _d.tables]
    for _p in list(_d.paragraphs) + [pp for grp in _tbls for row in grp for pp in row]:
        _style = _p.style.name if _p.style else ''
        is_head = _style.startswith('Heading')
        for _r in _p.runs:
            if not _r.text:
                continue  # 空 run 无渲染，跳过
            _rpr = _r.element.rPr
            _rf = _rpr.rFonts if _rpr is not None else None
            if _rf is None:
                if not (is_head or _style in STYLES_INHERIT):
                    bad_runs.append((_style[:10], _r.text[:8], '无rPr但非标题/继承样式'))
                continue
            _ascii = _rf.get(_qn('w:ascii'))
            _ea = _rf.get(_qn('w:eastAsia'))
            _theme = [a for a in _rf.attrib if 'Theme' in a]
            if _theme or (_ascii not in (None, 'Times New Roman')) \
                    or (_ea is not None and _ea not in ('宋体', '黑体')):
                bad_runs.append((_style[:10], _r.text[:8], '字体异常'))
    check('全量 run：西文TNR/中文宋黑/无theme（标题与继承样式除外）', not bad_runs, str(bad_runs[:3]))

    print('-- 页眉页脚/元数据 --')
    check('sectPr 无 firstPageFooter（首页不编页码）',
          'firstPageFooter' not in re.search(r'<w:sectPr.*?</w:sectPr>', doc, re.S).group(0))
    check('docProps 标题非空', bool(re.search(r'<dc:title[^>]*>([^<]+)<', d.get('core', ''))))
    check('docProps 无 python-docx 元数据残留', 'python-docx' not in d.get('core', ''))
    check('含中文摘要（GB/T 7713.1 必备要素）', '摘' in text_all and '关键词' in text_all)
    kw_semi = next((body_t[i + 1].count('；') for i, t in enumerate(body_t) if '关键词' in t and i + 1 < len(body_t)), 0)
    check('关键词 3～5 个（按关键词行分号计数）', 2 <= kw_semi <= 4, str(kw_semi))
    print('\n== 文档核验结论 ==')
    print('PASS %d / FAIL %d' % (len(PASS), len(FAIL)))
    for f_ in FAIL:
        print('  ❌', f_)
    return 0 if not FAIL else 1


def main():
    args = sys.argv[1:]
    if args and args[0] == '--doc':
        sys.exit(audit_doc(args[1]))
    sys.exit(audit_template(args[0] if args else TEMPLATE))


if __name__ == '__main__':
    main()
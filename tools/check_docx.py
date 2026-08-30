# -*- coding: utf-8 -*-
"""终稿校验脚本（check_docx）。

用法：python check_docx.py <文件路径>
检查：引用编号递增 / 幽灵引用&凑数文献 / 字数 / AI腔禁用词 / 上标抽查。
任一 FAIL 必须修复后重新生成，未通过不交付。
"""
import re, sys
from docx import Document

path = sys.argv[1] if len(sys.argv) > 1 else r"C:/path/to/report.docx"
doc = Document(path)
paras = [p.text for p in doc.paragraphs]

# 定位正文区间（起于第一章标题，止于参考文献）
start = next((i for i, t in enumerate(paras) if t.strip().startswith(('一、', '1 ', '1.', '第一章'))), 0)
end = next((i for i, t in enumerate(paras) if t.strip() == '参考文献'), len(paras))
body = ''.join(paras[start:end])

# 1. 引用编号首次出现顺序（严格递增连续）
order = []
for m in re.finditer(r'\[(\d+(?:[-,]\d+)*)\]', body):
    for part in m.group(1).split(','):
        if '-' in part:
            a, b = part.split('-'); order += list(range(int(a), int(b) + 1))
        else:
            order.append(int(part))
first, seen = [], set()
for n in order:
    if n not in seen:
        seen.add(n); first.append(n)
ok1 = first == sorted(first) and first == list(range(1, len(first) + 1))
print('编号递增连续:', 'PASS' if ok1 else 'FAIL', first)

# 2. 幽灵引用 / 凑数文献（兼容两种模式：域联动 [n] 前缀文本 / WPS 自动编号 numPr）
from docx.oxml.ns import qn as _qn
refs = [re.match(r'^\[(\d+)\]', t).group(1) for t in paras if re.match(r'^\[\d+\]', t.strip())]
num_pr_count = sum(1 for _p in doc.paragraphs
                   if _p._p.pPr is not None and _p._p.pPr.find(_qn('w:numPr')) is not None)
n_list = len(refs) if refs else num_pr_count
ref_nums = set(range(1, n_list + 1))
used = set(order)
ok2 = ref_nums == used
print('引用-列表一一对应(无幽灵/无凑数):', 'PASS' if ok2 else 'FAIL', '列表', sorted(ref_nums), '正文用', sorted(used))

# 3. 字数
cjk = len(re.findall(r'[\u4e00-\u9fff]', body))
print('正文汉字数:', cjk)

# 4. AI腔禁用词
bad = ['随着', '综上所述', '赋能', '颠覆', '里程碑', '深刻', '众所周知', '总而言之', '值得一提的是']
hit = [w for w in bad if w in body]
print('AI腔禁用词:', hit if hit else '无')

# 5. 上标引用存在性抽查
sup = sum(1 for p in doc.paragraphs for r in p.runs if r.font.superscript)
print('上标引用 run 数:', sup)

all_ok = ok1 and ok2 and not hit
print('\n总体:', '全部 PASS，可交付' if all_ok else '存在 FAIL，需修复')

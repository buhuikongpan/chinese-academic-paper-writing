# -*- coding: utf-8 -*-
"""占位引用法 -> 顺序编号 自动分配器（ref_numberizer）。

用途：写作阶段用「占位符【第一作者+年份】」代替数字编号，全文写完本脚本
按占位符在正文中首次出现的顺序统一分配 [1][2][3]... 并生成参考文献列表，
替代手工维护编号映射表（避免乱序/跳号/一篇两号，见 citation-refs.md 反面教材 #2）。

用法：
    # 读 txt/docx，输出替换后的文本（打印到 stdout 或 -o 写 txt）
    python ref_numberizer.py <正文文件(txt/docx)> [文献池文件] [-o 输出文件]

    # 读 docx -> 写 docx（编号 [n] 直接做成上标，保留段落样式）：
    python ref_numberizer.py 正文.docx 文献池.txt -o 正文_编号后.docx

其中文献池文件每行：占位符|GB/T7714完整引文（可省略）。

输出：
    - 替换编号后的正文（文本或 docx）
    - 按首次出现顺序的编号分配表 + 参考文献列表
"""
import re, sys, os, argparse


def load_text(path):
    if not os.path.exists(path):
        return None
    if path.endswith('.docx'):
        from docx import Document
        d = Document(path)
        return '\n'.join(p.text for p in d.paragraphs)
    with open(path, encoding='utf-8') as f:
        return f.read()


def load_pool(path):
    """读取文献池：每行 占位符|引文。返回 {占位符: 引文}。"""
    pool = {}
    if not path:
        return pool
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if '|' in line:
                key, val = line.split('|', 1)
                pool[key.strip()] = val.strip()
    return pool


def numberize(text, pool):
    """扫描正文占位符【...】，按首次出现顺序编号，替换为 [n]。返回 (新正文, 编号顺序, 摘要表, idx)。"""
    ph = re.compile(r'【([^】]+)】')
    order = []          # 首次出现顺序的占位符列表
    idx = {}            # 占位符 -> 编号
    for m in ph.finditer(text):
        key = m.group(1).strip()
        if key not in idx:
            idx[key] = len(idx) + 1
            order.append(key)
    def repl(m):
        return f'[{idx[m.group(1).strip()]}]'
    new_text = ph.sub(repl, text)
    refs = [f'[{idx[k]}] {pool[k]}' if k in pool else f'[{idx[k]}] {k}（未在文献池匹配，待补引文）'
            for k in order]
    return new_text, order, refs, idx


def _add_para(new_doc, src_para):
    """按原段落样式（含标题级别）新建段落；样式不存在则回退默认。"""
    name = None
    try:
        name = src_para.style.name
    except Exception:
        name = None
    try:
        return new_doc.add_paragraph(style=name) if name else new_doc.add_paragraph()
    except Exception:
        return new_doc.add_paragraph()


def write_docx_out(src_docx, out_docx, idx):
    """读 docx -> 写 docx：占位符替换为编号 [n] 并设为上标，保留段落样式。"""
    from docx import Document
    src = Document(src_docx)
    new_doc = Document()
    ph = re.compile(r'【([^】]+)】')
    for para in src.paragraphs:
        p = _add_para(new_doc, para)
        # 按占位符切分：普通文本 / 占位符
        for seg in re.split(r'(【[^】]+】)', para.text):
            if not seg:
                continue
            m = re.fullmatch(r'【([^】]+)】', seg)
            if m:
                n = idx.get(m.group(1).strip())
                if n is not None:
                    r = p.add_run(f'[{n}]')
                    r.font.superscript = True
            else:
                p.add_run(seg)
    new_doc.save(out_docx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src', help='正文文件 txt/docx')
    ap.add_argument('pool', nargs='?', help='文献池文件（每行 占位符|引文）')
    ap.add_argument('-o', '--out', help='输出文件；缺省打印到 stdout')
    args = ap.parse_args()

    text = load_text(args.src)
    if text is None:
        print('正文文件不存在:', args.src)
        sys.exit(1)
    pool = load_pool(args.pool)
    new_text, order, refs, idx = numberize(text, pool)

    print('=== 编号分配（按首次出现顺序）===')
    for k in order:
        print(f'[{idx[k]}]  {k}')

    # docx -> docx 输出（编号上标，保留样式）
    if args.out and args.out.lower().endswith('.docx') and args.src.lower().endswith('.docx'):
        write_docx_out(args.src, args.out, idx)
        print(f'已写入 docx: {args.out}', file=sys.stderr)
    else:
        print('\n=== 替换后正文 ===')
        if args.out:
            with open(args.out, 'w', encoding='utf-8') as f:
                f.write(new_text)
            print(f'已写入 {args.out}', file=sys.stderr)
        else:
            print(new_text)

    print('\n=== 参考文献列表（按编号）===')
    for r in refs:
        print(r)


if __name__ == '__main__':
    main()

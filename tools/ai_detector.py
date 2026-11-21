# -*- coding: utf-8 -*-
"""AI 味量化评分脚本（ai_detector）。

用法：python ai_detector.py <docx或txt路径> [--mode thesis|course]
  mode 默认 thesis（本科论文宽松档，与 SKILL.md「检测分档」一致）：
    thesis：放宽连接词/段落方差/句首重复（本科规范文风误判最小化），
            仅保留 A 级禁用词=0、数字密度、无流水账 三项硬指标；
    course：课程设计/报告快速路径严格档（原默认阈值）。
五项指标全部达标才 PASS：空洞词密度 / 连接词密度 / 句首重复率 / 段落长度方差 / 数字密度。
规则与词表见 references/humanizer-academic.md §2.6、references/ai-detector.md。
"""
import re
import sys
import argparse

# Windows 控制台默认 GBK：emoji（✅❌⚠）会 UnicodeEncodeError → 降级为 '?'，不让评分脚本崩在打印上
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors='replace')
    except Exception:
        pass

# ---- 词表（与 humanizer-academic.md §2.6 同步） ----
A_BAD = ['赋能', '颠覆', '革命性', '里程碑', '深刻', '深远', '综上所述', '总而言之',
         '众所周知', '值得一提的是', '具有重要意义', '具有重要的理论意义']
B_BAD_CTX = ['闭环', '打通', '驱动', '引领', '抓手', '落地', '深化', '深入', '助推', '着力', '大力']
CONNECTORS = ['此外', '同时', '然而', '但是', '值得注意的是', '由此可见', '总体来看',
              '综上所述', '另外', '其次', '首先', '最后', '进一步', '整体来看']
UNITS = ['万', '亿', '年', '℃', 'mm', 'cm', 'kg', '%', '%以上', '级', '代', '版']

# ---- 两档阈值（course=严格 / thesis=本科宽松，见 SKILL.md 检测分档） ----
THRESHOLDS = {
    'course': dict(b_per_k=2, conn_per_k=8, start_dup=0.05, var=300, digit_per_k=6),
    'thesis': dict(b_per_k=4, conn_per_k=12, start_dup=0.08, var=200, digit_per_k=6),
}
MODE_LABEL = {
    'course': '课程/报告（严格档）',
    'thesis': '本科论文（宽松档，默认）',
}


def load_text(path):
    if path.endswith('.docx'):
        from docx import Document
        d = Document(path)
        return [p.text for p in d.paragraphs if p.text.strip()]
    with open(path, encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]


def main():
    ap = argparse.ArgumentParser(description='AI 味量化评分')
    ap.add_argument('path', help='docx 或 txt 路径')
    ap.add_argument('--mode', choices=['thesis', 'course'], default='thesis',
                    help='检测档位：thesis=本科宽松（默认）/ course=课程严格')
    args = ap.parse_args()
    th = THRESHOLDS[args.mode]

    paras = load_text(args.path)
    # 只统计正文（跳过封面/摘要/目录/参考文献，粗略按首章标题起止）
    start = next((i for i, t in enumerate(paras) if re.match(r'^(一、|1 |第一章)', t.strip())), 0)
    end = next((i for i, t in enumerate(paras) if t.strip() == '参考文献'), len(paras))
    body_paras = paras[start:end]
    body = ''.join(body_paras)
    chars = len(re.findall(r'[\u4e00-\u9fff]', body))
    kw = chars / 1000.0

    print('档位:', MODE_LABEL[args.mode])
    issues = []

    # 1 空洞词
    a_cnt = 0
    for w in A_BAD:
        n = body.count(w)
        if n:
            a_cnt += 1
            issues.append(f'A级禁用词「{w}」×{n}（必须0）')
    b_hits = [(w, body.count(w)) for w in B_BAD_CTX if body.count(w)]
    b_cnt = sum(n for _, n in b_hits)
    ok1 = a_cnt == 0 and b_cnt / max(kw, 0.001) <= th['b_per_k']
    print(f'[1] 空洞词: A级 {"命中" if a_cnt else "0"}，B级 {b_cnt}/{kw:.1f}千字'
          f'（阈值≤{th["b_per_k"]}/千字）' + (' ✅' if ok1 else ' ❌') +
          (f' 命中:{b_hits}' if b_hits else ''))

    # 2 连接词
    c_cnt = sum(body.count(w) for w in CONNECTORS)
    c_d = c_cnt / max(kw, 0.001)
    ok2 = c_d <= th['conn_per_k']
    print(f'[2] 连接词密度: {c_cnt}次 / {kw:.1f}千字 = {c_d:.1f}（阈值≤{th["conn_per_k"]}）' +
          (' ✅' if ok2 else ' ❌'))

    # 3 句首重复
    sents = re.split(r'[。；]', body)
    sents = [s.strip()[:4] for s in sents if len(s.strip()) >= 8]
    dup = sum(1 for i in range(1, len(sents)) if sents[i] == sents[i - 1])
    dup_r = dup / max(len(sents), 1)
    ok3 = dup_r <= th['start_dup']
    print(f'[3] 句首重复率: {dup}/{len(sents)} = {dup_r * 100:.1f}%'
          f'（阈值≤{th["start_dup"] * 100:.0f}%）' + (' ✅' if ok3 else ' ❌'))

    # 4 段落长度方差（反向阈值：太小=段落均匀=机器感；短文档自动下调）
    lens = [len(re.findall(r'[\u4e00-\u9fff]', t)) for t in body_paras
            if len(re.findall(r'[\u4e00-\u9fff]', t)) > 50]
    var_min = th['var'] if chars >= 2000 else max(100, th['var'] - 100)
    if len(lens) >= 3:
        avg = sum(lens) / len(lens)
        var = sum((x - avg) ** 2 for x in lens) / len(lens)
        ok4 = var >= var_min
        print(f'[4] 段落长度方差: {var:.0f}（阈值≥{var_min}，短文档自动下调）' +
              (' ✅' if ok4 else ' ❌ 建议长短段混搭'))
        if not ok4:
            for i in range(len(body_paras) - 1):
                li = len(re.findall(r'[\u4e00-\u9fff]', body_paras[i]))
                lj = len(re.findall(r'[\u4e00-\u9fff]', body_paras[i + 1]))
                if li > 50 and lj > 50 and abs(li - lj) < 30:
                    issues.append(f'第{start + i + 1}段与下一段长度接近（{li}字），建议拆开或合并')
                    break
    else:
        ok4 = True
        print('[4] 段落长度方差: 有效段落不足 3 段，跳过')

    # 5 数字密度（具体性）
    digit = len(re.findall(r'[0-9]', body)) + sum(body.count(u) for u in UNITS)
    d_d = digit / max(kw, 0.001)
    ok5 = d_d >= th['digit_per_k']
    print(f'[5] 具体性(数字+单位): {digit}处 / {kw:.1f}千字 = {d_d:.1f}'
          f'（阈值≥{th["digit_per_k"]}）' + (' ✅' if ok5 else ' ❌ 缺数据支撑，建议补具体数字'))

    print('\n问题清单:')
    for it in issues[:10]:
        print(' -', it)
    if not issues:
        print(' 无 A 级空洞词')

    passed = a_cnt == 0 and ok1 and ok2 and ok3 and ok4 and ok5
    print('\n结论:', ('PASS（五项指标达标，可交付）' if passed else
                   'FAIL（按 humanizer-academic.md §4.1 修复闭环改写后重跑）'))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
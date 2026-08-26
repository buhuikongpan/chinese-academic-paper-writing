# AI 味量化评分脚本（去 AI 味客观检测）

> 与 `humanizer-academic.md` 配合：该文件是"规则与改写方向"，本文件是"客观检测工具"。
> **每次生成论文/报告后必跑**，与终稿校验（cnki-workflow.md 附录2）并列，任一 FAIL 修复后重跑。
> 可执行脚本见 **`tools/ai_detector.py`**（本文件仅保留规则与示例，无需从 markdown 复制）。

---

## 1. 五项指标与阈值

| # | 指标 | 说明 | 阈值（全部达标才 PASS） |
|---|------|------|------------------------|
| 1 | 空洞词密度 | A级禁用词 + B级空洞语境词（见 humanizer §2.6） | A级 = 0；B级每千字 ≤ 2 |
| 2 | 连接词密度 | 此外/同时/然而/值得注意的是/综上所述/由此可见/总体来看 | 每千字 ≤ 8 |
| 3 | 句首重复率 | 相邻句（按句号/分号切分）开头 4 字重复 | ≤ 5% |
| 4 | 段落长度方差 | 相邻段落字数差异（AI 段落均匀 → 方差小） | 方差 ≥ 300（太均匀=机器感） |
| 5 | 具体性（数字密度） | 阿拉伯数字 + 专有名词 + 单位（万/年/℃/mm） | 每千字 ≥ 6 处 |

> ⚠️ 指标 4 是"反向阈值"：方差**太小**（段落都差不多长）才是 AI 特征。阈值 300 为经验值，短文档（<2000字）可放宽到 200。

---

## 2. 检测脚本

保存为 `ai_detector.py`：`python ai_detector.py <docx或txt路径>`

```python
# -*- coding: utf-8 -*-
import re, sys
from collections import Counter

# ---- 词表（与 humanizer-academic.md §2.6 同步） ----
A_BAD = ['赋能','颠覆','革命性','里程碑','深刻','深远','综上所述','总而言之',
         '众所周知','值得一提的是','具有重要意义','具有重要的理论意义']
B_BAD_CTX = ['闭环','打通','驱动','引领','抓手','落地','深化','深入','助推','着力','大力']
CONNECTORS = ['此外','同时','然而','但是','值得注意的是','由此可见','总体来看',
              '综上所述','另外','其次','首先','最后','进一步','整体来看']
UNITS = ['万','亿','年','℃','mm','cm','kg','%','%以上','级','代','版']

def load_text(path):
    if path.endswith('.docx'):
        from docx import Document
        d = Document(path)
        return [p.text for p in d.paragraphs if p.text.strip()]
    with open(path, encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]

def main():
    paras = load_text(sys.argv[1])
    # 只统计正文（跳过封面/摘要/目录/参考文献，粗略按首章标题起止）
    start = next((i for i,t in enumerate(paras) if re.match(r'^(一、|1 |第一章)', t.strip())), 0)
    end = next((i for i,t in enumerate(paras) if t.strip() == '参考文献'), len(paras))
    body_paras = paras[start:end]
    body = ''.join(body_paras)
    chars = len(re.findall(r'[\u4e00-\u9fff]', body))
    kw = chars / 1000.0

    issues = []
    # 1 空洞词
    for w in A_BAD:
        n = body.count(w)
        if n: issues.append(f'A级禁用词「{w}」×{n}（必须0）')
    b_hits = [(w, body.count(w)) for w in B_BAD_CTX if body.count(w)]
    b_cnt = sum(n for _, n in b_hits)
    print(f'[1] 空洞词: A级 {len(issues) and "命中" or "0"}，B级 {b_cnt}/{kw:.1f}千字' +
          (f' 命中:{b_hits}' if b_hits else ''))

    # 2 连接词
    c_cnt = sum(body.count(w) for w in CONNECTORS)
    c_d = c_cnt / kw
    print(f'[2] 连接词密度: {c_cnt}次 / {kw:.1f}千字 = {c_d:.1f}（阈值≤8）' + (' ✅' if c_d <= 8 else ' ❌'))

    # 3 句首重复
    sents = re.split(r'[。；]', body)
    sents = [s.strip()[:4] for s in sents if len(s.strip()) >= 8]
    dup = sum(1 for i in range(1, len(sents)) if sents[i] == sents[i-1])
    dup_r = dup / max(len(sents), 1)
    print(f'[3] 句首重复率: {dup}/{len(sents)} = {dup_r*100:.1f}%（阈值≤5%）' + (' ✅' if dup_r <= 0.05 else ' ❌'))

    # 4 段落长度方差
    lens = [len(re.findall(r'[\u4e00-\u9fff]', t)) for t in body_paras if len(re.findall(r'[\u4e00-\u9fff]', t)) > 50]
    if len(lens) >= 3:
        avg = sum(lens) / len(lens)
        var = sum((x - avg) ** 2 for x in lens) / len(lens)
        print(f'[4] 段落长度方差: {var:.0f}（阈值≥300，太小=段落均匀=机器感）' + (' ✅' if var >= 300 else ' ❌ 建议长短段混搭'))
        if var < 300:
            # 定位最像的连续段
            for i in range(len(body_paras) - 1):
                if abs(lens[i] - lens[i+1]) < 30:
                    issues.append(f'第{start+i+1}段与下一段长度接近（{lens[i]}字），建议拆开或合并')
    # 5 数字密度
    digit = len(re.findall(r'[0-9]', body)) + sum(body.count(u) for u in UNITS)
    d_d = digit / kw
    print(f'[5] 具体性(数字+单位): {digit}处 / {kw:.1f}千字 = {d_d:.1f}（阈值≥6）' + (' ✅' if d_d >= 6 else ' ❌ 缺数据支撑，建议补具体数字'))

    print('\n问题清单:')
    for it in issues[:10]: print(' -', it)
    if not issues:
        print(' 无（五项指标检查通过）')

if __name__ == '__main__':
    main()
```

---

## 3. 使用流程

1. 生成 docx 后：`python ai_detector.py 报告.docx`
2. 五项指标逐项看：FAIL 的按 humanizer-academic.md 对应章节改写
3. 问题清单定位到具体段落后，用改写方向（§2.1-2.5 模式表）替换
4. 全部 PASS 后交付

## 4. 与查重的协同

- 指标 2/4 FAIL（连接词密、段落均匀）= 模板句高发 = **查重标红高发区**，优先改写
- 指标 5 FAIL（缺数字）= 内容空洞 = 查重时易与他人综述重复，补充**具体数据、本单位/本人实测数据**是双重收益（降 AI 味 + 降查重 + 提升可信度）

# 模板库（templates）

> 用途：存放封面、声明页、致谢、摘要等 `.docx` 模板，生成文档时**复制模板骨架填充内容**，
> 替代从零拼 XML —— 提升格式一致性、减少与 WPS/Word 的兼容坑。

> ⚠️ **红线**：封面、原创性声明/版权授权声明、致谢等**各校格式差异极大**，部分内容（尤其是声明页）**必须使用校内标准模板、禁止 AI 自撰**。
> 因此本目录默认只放「说明」，**不预置臆造的通用格式**。

## 建议如何使用

1. 向用户索取**校内 .docx 模板**（封面/声明页/致谢/摘要）。
2. 放入本目录（如 `cover.docx`、`statement.docx`、`ack.docx`、`abstract.docx`）。
3. 生成时用 python-docx 打开模板、按字段填充，而非新建空文档拼格式（见 `../references/format-layout.md` §5.2 样式体系化）。

## 内置骨架（如需自动生成占位模板）

如用户没有校内模板，可先用如下脚本生成**占位骨架**（不写具体内容，仅供之后人工替换）：

```bash
# 在项目根目录用 python-docx 生成占位封面/声明/致谢
python - <<'PY'
from docx import Document
from docx.shared import Pt
def blank(path, lines):
    d = Document()
    for t in lines:
        p = d.add_paragraph(t); p.alignment = 1
    d.save(path)
blank("templates/cover.docx", ["（封面占位）", "论文题目：____", "作者：____ 导师：____", "日期：____"])
blank("templates/statement.docx", ["（请插入学校标准原创性/版权授权声明页）"])
blank("templates/ack.docx", ["致  谢", "（请按学校规范撰写致谢）"])
print("done")
PY
```

## 与「询问」环节的关系
- 三段式工作流 ①询问 中**必须向用户确认是否提供校内模板**；有则放入本目录复用，无则用 `format-layout.md` 的通行默认 + 交付提醒「以学校模板为准」。

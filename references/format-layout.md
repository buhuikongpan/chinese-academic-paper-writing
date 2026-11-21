# 版式（format-layout）

> **本文件不再规定版式。** 页面尺寸、页边距、字号层级、行距、缩进与居中、标题字体、目录、页码、表格边框、列宽等一律**按 Word 默认**或用户提供的校发模板执行；没有模板就用默认，不要自行编一套"通行值"再去套。
>
> （原因：版式通行值越加越多，各技能之间互相打架，模型反而更乱。真正的约束只有：学校给的模板 > 国标明文要求 > Word 默认。）

---

## 一、表格字体（唯一保留的硬要求）

| 位置 | 中文字体 | 西文字体 | 字号 |
|---|---|---|---|
| 表格表头 | 黑体 | Times New Roman | 五号 10.5pt |
| 表格内容 | 宋体 | Times New Roman | 五号 10.5pt |

- 表头是否再叠加加粗按模板；黑体本身即粗，通常不必再加 `bold`。
- 表格边框、是否三线表、列宽、行高：**用 Word 默认网格表**，不要手写边框 OOXML。
- 单元格首行缩进置 0（继承正文缩进会让内容看起来歪）。

```python
run.font.name = 'Times New Roman'
run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')   # 表头换 '黑体'
run.font.size = Pt(10.5)
```

---

## 二、图题与表题的位置（课设/国标明文要求，照做即可）

- 图题在图的**下方**居中；表题在表的**上方**居中。
- 编号统一"图 2-1""表 2-1"（章号-序号），正文按"如图 2-1 所示""列于表 2-1"引用。

---

## 三、目录与页码：靠域刷新，不手估

- 目录只能用 **TOC 域** + `<w:updateFields/>` 生成，页码由 Word/WPS 刷新真实页码；**绝不手写或手估页码**（坑见 `gotchas.md` #1）。
- Word 环境：`python tools/toc_refresher.py 论文.docx`——探测顺序 Word COM → WPS COM → LibreOffice headless，全不可用则提示用户手动「Ctrl+A → F9」。
- WPS 环境：无 COM 接口，用 `tools/wps_refresh_fields.js` 宏，或 Ctrl+A → F9。
- 封面节不编页码，正文节从 1 起（`md_to_docx.py` 已实现）。
- 目录空白 / 页码是旧值 / 引用编号没变 → 先怀疑「域没刷新」，不是内容错。

---

## 四、其余规范在哪

| 需要什么 | 去处 |
|---|---|
| 公式列式、式中逐行、公差标注、下标规则 | `engineering-formula-format.md` |
| 文献著录（GB/T 7714） | `citation-refs.md` |
| 办公软件环境与刷新路径 | `office-env.md` |
| 去 AI 味 | `humanizer-academic.md` |
| 查重自检 | `plagiarism-workflow.md` |

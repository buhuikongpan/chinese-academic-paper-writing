# ONNX 模型预处理注意事项（报告文档用）

在开发报告/技术文档中描述 ONNX 模型时，以下关键参数必须记录清楚。

## 输入像素范围

不同 ONNX 模型对输入像素值的期望范围不同。**这是最常见的技术文档遗漏。**

| 模型来源 | 输入尺寸 | 像素范围 | Softmax | 类别数 |
|---------|---------|---------|---------|-------|
| FER2013 (PyTorch→ONNX) | 48×48 | [0, 1]（需归一化） | 模型中内置 | 7 |
| FERPlus (CNTK→ONNX) | 64×64 | [0, 255]（原始值） | 需手动 Softmax | 8 |

**FERPlus 模型的 [0,255] 坑**：CNTK 训练的模型不内置归一化层，输入层直接收原始像素值。如果按惯例除以 255，模型接收的全是接近 0 的小数，输出会固化为"中性"类。

## FERPlus 标签顺序（8类）

```
EMOTIONS_8 = ['中性', '开心', '惊讶', '伤心', '生气', '厌恶', '恐惧', '轻蔑']
```

对应 FER2013 的映射：0=Angry, 1=Disgust, 2=Fear, 3=Happy, 4=Sad, 5=Surprise, 6=Neutral

FERPlus 输出索引：0=neutral, 1=happiness, 2=surprise, 3=sadness, 4=anger, 5=disgust, 6=fear, 7=contempt

## 报告中应写明的模型信息

建议表格维度：

| 字段 | 示例值 |
|------|--------|
| 模型名称 | Emotion FERPlus |
| 来源 | ONNX Model Zoo / onnxmodelzoo/emotion-ferplus-8 |
| 框架 | CNTK |
| 输入 | [1, 1, 64, 64] float32, 值域 [0, 255] |
| 输出 | [1, 8] float32（需 Softmax） |
| 大小 | 35MB |
| 精度 | 85%+（FERPlus 测试集） |

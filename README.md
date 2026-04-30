# CloudClear AI 后端服务

## 概述

这是 CloudClear AI 的深度学习后端服务，用于处理遥感图像去云任务。该服务集成了您的深度学习网络，提供了完整的 REST API 接口。

## 文件结构

```
├── app.py                 # Flask后端服务器
├── requirements.txt       # Python依赖包列表
├── best.pth              # 您的预训练模型（需要放置在此）
├── pre.png               # 示例处理前图像
├── post.png              # 示例处理后图像
├── uploads/              # 上传文件存储目录
├── results/              # 处理结果存储目录
└── README.md             # 本说明文档
```

## 安装和部署

### 1. 环境准备

确保您的系统已安装 Python 3.7+ 和 CUDA（如果需要GPU加速）。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置模型

将您的预训练模型文件 `best.pth` 放置在当前目录下。

### 4. 启动服务

```bash
python app.py
```

服务将在 `http://localhost:5000` 启动。

## API 接口

### 1. 上传文件

```http
POST /api/upload
Content-Type: multipart/form-data

文件字段名: file
```

**响应示例:**
```json
{
    "message": "文件上传成功",
    "filename": "20241121_143052_image.tif",
    "original_name": "image.tif",
    "size": 1048576
}
```

### 2. 处理图像

```http
POST /api/process
Content-Type: application/json

{
    "filename": "20241121_143052_image.tif"
}
```

**响应示例:**
```json
{
    "message": "图像处理成功",
    "result_filename": "processed_20241121_143052_image.tif",
    "psnr": 49.23,
    "ssim": 0.9943,
    "processing_time": 25.0,
    "processed_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA..."
}
```

### 3. 下载结果

```http
GET /api/download/processed_20241121_143052_image.tif
```

### 4. 模型状态

```http
GET /api/model/status
```

**响应示例:**
```json
{
    "loaded": true,
    "device": "cuda",
    "cuda_available": true
}
```

## 集成您的网络架构

### 步骤 1: 替换模型架构

在 `app.py` 中，将 `CloudRemovalModel` 类替换为您的实际网络架构：

```python
# 替换为您的网络架构
from MyNetwork import YourNetworkClass  # 导入您的网络

# 在 load_model() 函数中替换模型初始化
model = YourNetworkClass()  # 使用您的网络类
```

### 步骤 2: 调整预处理和后处理

根据您的网络要求，修改 `preprocess_image()` 和 `postprocess_image()` 函数：

```python
def preprocess_image(image_path):
    # 根据您的网络输入要求调整预处理
    image = Image.open(image_path).convert('RGB')
    # 添加您的预处理步骤
    return input_tensor, original_size

def postprocess_image(output_tensor, original_size):
    # 根据您的网络输出调整后处理
    # 添加您的后处理步骤
    return processed_image
```

## 前端集成

前端页面已更新为使用您的图像和参数：

- 示例图像: `pre.png` (处理前) 和 `post.png` (处理后)
- 质量指标: PSNR = 49.23 dB, SSIM = 0.9943

## 性能优化建议

### 1. GPU加速

确保安装了正确版本的 CUDA 和 PyTorch，以启用 GPU 加速：

```bash
# 检查CUDA可用性
python -c "import torch; print(torch.cuda.is_available())"
```

### 2. 批量处理

可以修改代码支持批量处理多个图像，提高处理效率。

### 3. 模型优化

考虑使用模型量化或剪枝技术减少模型大小和推理时间。

## 故障排除

### 1. 模型加载失败

- 检查 `best.pth` 文件是否存在
- 确认模型文件格式是否正确
- 检查模型架构是否与保存的权重匹配

### 2. 内存不足

- 减小批处理大小
- 使用更小的输入图像尺寸
- 启用梯度检查点（如果适用）

### 3. 处理速度慢

- 启用GPU加速
- 优化预处理和后处理流程
- 使用多线程处理

## 扩展功能

### 1. 批量处理
添加批量处理接口，支持同时处理多个图像。

### 2. 处理队列
使用 Redis 或 Celery 实现处理队列，支持异步处理。

### 3. 用户管理
添加用户认证和配额管理功能。

### 4. 处理历史
记录处理历史和结果，支持结果管理。

## 联系支持

如有问题，请提供以下信息：
- 错误日志
- 系统环境
- 模型文件信息
- 复现步骤

## 许可证

本项目采用 MIT 许可证。
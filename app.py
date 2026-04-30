#!/usr/bin/env python3
"""
CloudClear AI - 智能遥感图像去云服务
多时相深度学习去云处理后端
"""

import os
import io
import sys
import time
import base64
import logging
import traceback
from datetime import datetime

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename

# ── 日志 ──────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("CloudClear")

# ── Flask 配置 ────────────────────────────────────────
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB

UPLOAD_FOLDER = "uploads"
RESULT_FOLDER = "results"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "tif", "tiff", "bmp"}

# ── 设备检测 ──────────────────────────────────────────
device = torch.device("cpu")
gpu_available = False
gpu_name = "CPU"


def setup_device():
    global device, gpu_available, gpu_name
    try:
        if torch.cuda.is_available():
            device = torch.device("cuda")
            gpu_name = torch.cuda.get_device_name(0)
            torch.backends.cudnn.benchmark = True
            gpu_available = True
            logger.info("GPU 加速已启用: %s", gpu_name)
        else:
            logger.info("使用 CPU 模式运行")
    except Exception as e:
        logger.warning("设备检测失败: %s", e)


setup_device()

# ── 模型定义导入 ──────────────────────────────────────
model = None
model_loaded = False
MODEL_AVAILABLE = False

try:
    from BasicBlock import *
    from network import TMnet

    MODEL_AVAILABLE = True
    logger.info("模型定义导入成功")
except ImportError as e:
    logger.warning("模型定义导入失败 (%s)，将以演示模式运行", e)


def load_model():
    global model, model_loaded
    if not MODEL_AVAILABLE:
        return False
    try:
        model = TMnet()
        model_path = "best.pth"
        if os.path.exists(model_path):
            logger.info("加载预训练模型: %s", model_path)
            checkpoint = torch.load(model_path, map_location=device)
            if isinstance(checkpoint, dict):
                sd = checkpoint.get("model_state_dict") or checkpoint.get("state_dict") or checkpoint
                model.load_state_dict(sd, strict=False)
            else:
                model.load_state_dict(checkpoint, strict=False)
            logger.info("模型权重加载成功")
        else:
            logger.warning("未找到模型文件 best.pth，使用随机初始化")
        model.to(device)
        model.eval()
        model_loaded = True
        total_params = sum(p.numel() for p in model.parameters())
        logger.info("模型参数量: %d", total_params)
        return True
    except Exception as e:
        logger.error("模型加载失败: %s", e)
        traceback.print_exc()
        model_loaded = False
        return False


# ── 工具函数 ──────────────────────────────────────────
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def img_to_displayable(pil_image):
    """将任意 PIL 图像转换为可显示的 RGB 图像，并返回 base64 字符串"""
    img = pil_image.copy()
    mode = img.mode

    try:
        if mode == "F":  # 32位浮点
            arr = np.array(img, dtype=np.float32)
            arr = np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=0.0)
            vmin, vmax = arr.min(), arr.max()
            arr = (arr - vmin) / (vmax - vmin) * 255.0 if vmax > vmin else np.full_like(arr, 128.0)
            arr = np.clip(arr, 0, 255).astype(np.uint8)
            img = Image.fromarray(arr, mode="L")
        elif mode in ("I", "I;16", "I;16B", "I;32", "I;32B"):
            arr = np.array(img, dtype=np.float32)
            arr = np.clip(arr, 0, None)
            vmax = arr.max()
            arr = (arr / vmax * 255.0) if vmax > 0 else np.full_like(arr, 128.0)
            arr = np.clip(arr, 0, 255).astype(np.uint8)
            img = Image.fromarray(arr, mode="L")
        elif mode not in ("L", "RGB", "RGBA"):
            img = img.convert("L")

        if img.mode == "L":
            img = img.convert("RGB")
        elif img.mode == "RGBA":
            bg = Image.new("RGB", img.size, (30, 41, 59))
            bg.paste(img, mask=img.split()[3])
            img = bg

        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"
    except Exception as e:
        logger.error("图像转换失败: %s", e)
        return ""


def preprocess_image(image_path):
    """预处理图像为模型输入 tensor（单通道灰度，[0,1]，shape=(1,1,H,W)）"""
    image = Image.open(image_path)
    logger.info("加载图像: mode=%s size=%s format=%s", image.mode, image.size, image.format)

    # 统一转为 uint8 灰度
    if image.mode == "F":
        arr = np.array(image, dtype=np.float32)
        arr = np.nan_to_num(arr, nan=0.0)
        vmin, vmax = arr.min(), arr.max()
        arr = (arr - vmin) / (vmax - vmin) * 255.0 if vmax > vmin else np.full_like(arr, 128.0)
        arr = np.clip(arr, 0, 255).astype(np.uint8)
        image = Image.fromarray(arr, mode="L")
    elif image.mode in ("I", "I;16", "I;16B", "I;32"):
        arr = np.array(image, dtype=np.float32)
        vmax = arr.max()
        arr = (arr / max(vmax, 1) * 255.0).astype(np.uint8)
        image = Image.fromarray(arr, mode="L")
    else:
        image = image.convert("L")

    w, h = image.size
    arr = np.array(image, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(arr).unsqueeze(0).unsqueeze(0).to(device)
    logger.info("预处理: shape=%s range=[%.3f, %.3f]", tensor.shape, tensor.min(), tensor.max())
    return tensor, (w, h)


def tensor_to_base64(tensor, target_size=None):
    """将模型输出 tensor 转为 base64 PNG 字符串"""
    if tensor.is_cuda:
        tensor = tensor.cpu()
    arr = tensor.detach().squeeze().numpy()
    arr = np.clip(arr, 0, 1)
    arr = (arr * 255.0).astype(np.uint8)
    img = Image.fromarray(arr, mode="L").convert("RGB")
    if target_size and img.size != target_size:
        img = img.resize(target_size, Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"


def calc_metrics(orig_arr, proc_arr):
    """计算 PSNR 和 SSIM"""
    try:
        if orig_arr.shape != proc_arr.shape:
            proc_arr = cv2.resize(proc_arr, (orig_arr.shape[1], orig_arr.shape[0]),
                                  interpolation=cv2.INTER_LANCZOS4)
        o = orig_arr.astype(np.float64)
        p = proc_arr.astype(np.float64)
        mse = np.mean((o - p) ** 2)
        psnr = 50.0 if mse < 1e-10 else float(20 * np.log10(255.0 / np.sqrt(mse)))

        mu_o, mu_p = np.mean(o), np.mean(p)
        s_o, s_p = np.std(o), np.std(p)
        s_op = np.mean((o - mu_o) * (p - mu_p))
        c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        ssim = float(((2 * mu_o * mu_p + c1) * (2 * s_op + c2)) /
                     ((mu_o ** 2 + mu_p ** 2 + c1) * (s_o ** 2 + s_p ** 2 + c2)))
        return psnr, ssim
    except Exception:
        return 0.0, 0.0


def pil_to_gray_array(pil_img):
    """将 PIL 图像转为 uint8 灰度 numpy 数组"""
    img = pil_img.copy()
    if img.mode == "F":
        arr = np.array(img, dtype=np.float32)
        arr = np.nan_to_num(arr, nan=0.0)
        vmin, vmax = arr.min(), arr.max()
        arr = (arr - vmin) / (vmax - vmin) * 255.0 if vmax > vmin else np.full_like(arr, 128.0)
        return np.clip(arr, 0, 255).astype(np.uint8)
    if img.mode not in ("L",):
        img = img.convert("L")
    return np.array(img, dtype=np.uint8)


def demo_enhance(pil_img):
    """演示模式下的图像增强处理"""
    arr = pil_to_gray_array(pil_img)
    # 自适应直方图均衡化
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(arr)
    # 轻微去噪
    enhanced = cv2.bilateralFilter(enhanced, 5, 50, 50)
    return Image.fromarray(enhanced, mode="L")


# ── Flask 路由 ────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process.html")
def process():
    return render_template("process.html")


@app.route("/about.html")
def about():
    return render_template("about.html")


@app.route("/api/upload", methods=["POST"])
def upload_file():
    try:
        if "file" not in request.files:
            return jsonify({"error": "没有文件被上传"}), 400
        file = request.files["file"]
        if not file.filename:
            return jsonify({"error": "没有选择文件"}), 400
        if not allowed_file(file.filename):
            return jsonify({"error": "不支持的文件格式"}), 400

        filename = secure_filename(file.filename)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_name = f"{ts}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, unique_name)
        file.save(filepath)
        logger.info("文件已上传: %s", filepath)

        # 读取并返回预览
        preview = img_to_displayable(Image.open(filepath))

        return jsonify({
            "message": "上传成功",
            "filename": unique_name,
            "original_name": filename,
            "size": os.path.getsize(filepath),
            "preview": preview,
        })
    except Exception as e:
        logger.error("上传失败: %s", e)
        return jsonify({"error": str(e)}), 500


@app.route("/api/process", methods=["POST"])
def process_image():
    try:
        t0 = time.time()
        data = request.get_json()
        filenames = data.get("filenames", [])

        if not filenames:
            return jsonify({"error": "缺少文件名"}), 400

        # ── 加载所有时相 ──
        cloud_tensors = []
        original_images_pil = []
        original_sizes = []
        original_base64_list = []

        for fname in filenames:
            fpath = os.path.join(UPLOAD_FOLDER, fname)
            if not os.path.exists(fpath):
                return jsonify({"error": f"文件不存在: {fname}"}), 404

            pil_img = Image.open(fpath)
            original_images_pil.append(pil_img.copy())
            original_sizes.append(pil_img.size)
            original_base64_list.append(img_to_displayable(pil_img))

            tensor, _ = preprocess_image(fpath)
            cloud_tensors.append(tensor)

        original_count = len(cloud_tensors)

        # 自动补全至 3 个时相
        while len(cloud_tensors) < 3:
            cloud_tensors.append(cloud_tensors[-1].clone())
            original_images_pil.append(original_images_pil[-1].copy())
            original_sizes.append(original_sizes[-1])
            original_base64_list.append(original_base64_list[-1])

        # ── 模型推理 (或演示模式) ──
        processed_b64 = []
        psnr_vals = []
        ssim_vals = []
        result_filenames = []

        use_model = model_loaded

        if use_model:
            try:
                with torch.no_grad():
                    outputs = model(cloud_tensors)

                # outputs = [rest2, rest1, rest0, out1, out2, out3]
                # 取最后3个精炼输出: [out3(T1), out2(T2), out1(T3)]
                refined = [outputs[-1], outputs[-2], outputs[-3]]

                for idx, out in enumerate(refined):
                    b64 = tensor_to_base64(out, original_sizes[idx])
                    processed_b64.append(b64)

                    # 计算指标
                    orig_arr = pil_to_gray_array(original_images_pil[idx])
                    out_pil = Image.open(io.BytesIO(base64.b64decode(b64.split(",", 1)[1])))
                    proc_arr = pil_to_gray_array(out_pil)
                    psnr, ssim = calc_metrics(orig_arr, proc_arr)
                    psnr_vals.append(psnr)
                    ssim_vals.append(ssim)

                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    rf = f"processed_T{idx + 1}_{ts}.png"
                    out_pil.save(os.path.join(RESULT_FOLDER, rf), format="PNG")
                    result_filenames.append(rf)
            except Exception as e:
                logger.error("模型推理失败: %s", e)
                traceback.print_exc()
                use_model = False

        if not use_model:
            logger.info("使用演示模式处理")
            for idx in range(len(cloud_tensors)):
                enhanced = demo_enhance(original_images_pil[idx])
                b64 = img_to_displayable(enhanced)
                processed_b64.append(b64)

                orig_arr = pil_to_gray_array(original_images_pil[idx])
                proc_arr = pil_to_gray_array(enhanced)
                psnr, ssim = calc_metrics(orig_arr, proc_arr)
                psnr_vals.append(psnr)
                ssim_vals.append(ssim)

                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                rf = f"demo_T{idx + 1}_{ts}.png"
                enhanced.save(os.path.join(RESULT_FOLDER, rf), format="PNG")
                result_filenames.append(rf)

        elapsed = time.time() - t0

        # 最佳结果索引
        best_idx = int(np.argmax(ssim_vals)) if ssim_vals else 0
        avg_psnr = float(np.mean(psnr_vals)) if psnr_vals else 0.0
        avg_ssim = float(np.mean(ssim_vals)) if ssim_vals else 0.0

        mode_str = "GPU" if (gpu_available and use_model) else ("CPU" if use_model else "演示")

        logger.info("处理完成: %.1fs, 模式=%s, PSNR=%.2f, SSIM=%.4f",
                    elapsed, mode_str, avg_psnr, avg_ssim)

        return jsonify({
            "success": True,
            "original_images": original_base64_list[:original_count],
            "processed_images": processed_b64,
            "result_filenames": result_filenames,
            "psnr_values": psnr_vals,
            "ssim_values": ssim_vals,
            "processing_time": float(elapsed),
            "mode": mode_str,
            "original_count": original_count,
            "total_phases": len(processed_b64),
            "best_phase_index": int(best_idx),
            "avg_psnr": avg_psnr,
            "avg_ssim": avg_ssim,
        })

    except Exception as e:
        logger.error("处理失败: %s", e)
        logger.error(traceback.format_exc())
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/download/<filename>")
def download_file(filename):
    fpath = os.path.join(RESULT_FOLDER, filename)
    if not os.path.exists(fpath):
        return jsonify({"error": "文件不存在"}), 404
    return send_file(fpath, as_attachment=True)


@app.route("/api/model/status")
def model_status():
    return jsonify({
        "loaded": model_loaded,
        "gpu_available": gpu_available,
        "device": str(device),
        "pytorch_version": torch.__version__,
    })


# ── 启动 ──────────────────────────────────────────────
if __name__ == "__main__":
    logger.info("=" * 50)
    logger.info("CloudClear AI 服务器启动")
    logger.info("Python: %s  PyTorch: %s", sys.version.split()[0], torch.__version__)
    logger.info("设备: %s  GPU: %s", device, gpu_available)
    logger.info("=" * 50)

    load_model()
    logger.info("监听 http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)

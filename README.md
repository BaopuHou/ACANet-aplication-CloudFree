# CloudClear AI — Multi-Temporal Cloud Removal for Remote Sensing

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-1.9+-ee4c2c.svg)](https://pytorch.org/)
[![Flask](https://img.shields.io/badge/Flask-2.0+-lightgrey.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

CloudClear AI is a deep learning web application for removing cloud occlusions from multi-temporal remote sensing images. It uses TMnet — a transformer-based multi-temporal fusion network with dynamic prompt modulation (DPM) — to reconstruct cloud-free surface imagery with high fidelity.

<p align="center">
  <img src="static/resources/pre.png" width="45%" alt="Before">
  <img src="static/resources/post.png" width="45%" alt="After">
</p>

## Architecture Overview

TMnet follows a U-shaped encoder-decoder design with several custom components:

| Component | Description |
|---|---|
| **DO-Conv** | Depthwise Over-parameterized Convolution for richer feature extraction |
| **DPM** (Dynamic Prompt Module) | Adaptive attention that adjusts sparsity (`K`) based on cloud coverage ratio |
| **FFT Blocks** | Frequency-domain residual learning to separate cloud patterns from ground features |
| **SAM** (Supervised Attention Module) | Auxiliary supervision at each decoder level for progressive refinement |
| **Multi-Temporal Fusion** | Accepts 1–3 time-phase inputs; auto-pads to 3 phases when fewer are provided |

## Key Features

- **Multi-temporal input** — upload up to 3 images of the same scene from different dates for best results
- **GPU-accelerated inference** — CUDA support with automatic fallback to CPU demo mode
- **Web UI** — drag-and-drop upload, before/after side-by-side comparison
- **REST API** — programmatic access for integration with other tools
- **Quality metrics** — PSNR and SSIM computed on every result

## Quick Start

```bash
# Clone and install
git clone git@github.com:BaopuHou/ACANet-aplication-CloudFree.git
cd ACANet-aplication-CloudFree
pip install -r requirements.txt

# Run
python app.py
# Open http://localhost:5000
```

> Place the pre-trained weights as `best.pth` in the project root. If missing, the app falls back to a demo enhancement mode using CLAHE + bilateral filtering.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/upload` | Upload an image (multipart, field: `file`) |
| `POST` | `/api/process` | Process images `{"filenames": ["f1.tif", ...]}` |
| `GET` | `/api/download/<filename>` | Download a processed result |
| `GET` | `/api/model/status` | Check model load status and device |

## Deployment

Production-ready configuration files are included:

- `deploy.sh` / `deploy_windows.bat` — one-click deploy scripts
- `gunicorn_config.py` — WSGI server config
- `nginx.conf` — reverse proxy with caching
- `cloudclear.service` — systemd unit file for Linux servers

## Model

**TMnet** (Temporal Multi-temporal Network) — a transformer-enhanced U-Net that processes multi-temporal cloudy images through:

1. Shared shallow feature extraction per time phase
2. Dynamic cloud-ratio estimation → adaptive attention sparsity (`K ∈ {0.3, 0.5, 0.7, 0.9}`)
3. Encoder with FFT-augmented residual blocks
4. DPM decoder blocks with cross-temporal attention
5. SAM-guided progressive refinement for each time phase
6. FCN-based output refinement

## Project Structure

```
├── app.py                  # Flask server & API routes
├── network.py              # TMnet model definition
├── BasicBlock.py           # DO-Conv, attention layers, base blocks
├── best.pth                # Pre-trained weights
├── requirements.txt        # Python dependencies
├── templates/
│   ├── index.html          # Landing page
│   ├── process.html        # Image processing UI
│   └── about.html          # Technical documentation page
├── static/
│   ├── main.js             # Frontend logic (upload, preview, comparison)
│   └── resources/          # Static assets
└── deploy scripts          # deploy.sh, gunicorn_config.py, nginx.conf, etc.
```

## License

MIT License. See [LICENSE](LICENSE) for details.

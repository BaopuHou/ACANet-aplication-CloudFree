#!/bin/bash
# ============================================================
# CloudClear AI — 阿里云 ECS 一键部署脚本
# 在服务器上以 root 身份执行: bash deploy.sh
# ============================================================
set -e

APP_DIR="/opt/cloudclear"
DOMAIN="${1:-localhost}"   # 用法: bash deploy.sh your-domain.com

echo "============================================"
echo " CloudClear AI 部署脚本"
echo " 目标目录: $APP_DIR"
echo " 域名: $DOMAIN"
echo "============================================"

# ── 1. 系统依赖 ────────────────────────────────────
echo "[1/7] 安装系统依赖..."
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip nginx supervisor 2>/dev/null || \
apt-get install -y -qq python3 python3-venv python3-pip nginx

# ── 2. 创建目录结构 ────────────────────────────────
echo "[2/7] 创建目录结构..."
mkdir -p $APP_DIR $APP_DIR/uploads $APP_DIR/results /var/log/cloudclear

# ── 3. 上传代码 (此步骤需要你先手动完成) ──────────
echo "[3/7] 检查代码文件..."
if [ ! -f "$APP_DIR/app.py" ]; then
    echo ""
    echo " ⚠️  代码尚未上传到 $APP_DIR/"
    echo " 请先通过 scp/rsync 将项目文件上传到服务器:"
    echo ""
    echo "   rsync -avz --exclude='venv' --exclude='__pycache__' --exclude='uploads/*' --exclude='results/*' \\"
    echo "         ./ root@<服务器IP>:$APP_DIR/"
    echo ""
    echo " 然后重新运行此脚本。"
    echo ""
    exit 1
fi

# ── 4. Python 虚拟环境 ─────────────────────────────
echo "[4/7] 创建 Python 虚拟环境..."
python3 -m venv $APP_DIR/venv
source $APP_DIR/venv/bin/activate

echo "[4/7] 安装 Python 依赖..."
pip install --upgrade pip -q
pip install gunicorn -q
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu -q
pip install flask pillow opencv-python numpy werkzeug einops -q

# ── 5. 权限设置 ────────────────────────────────────
echo "[5/7] 设置权限..."
useradd -r -s /bin/false www-data 2>/dev/null || true
chown -R www-data:www-data $APP_DIR
chmod 755 $APP_DIR $APP_DIR/uploads $APP_DIR/results
chown -R www-data:www-data /var/log/cloudclear

# ── 6. systemd 服务 ────────────────────────────────
echo "[6/7] 配置 systemd 服务..."
cp $APP_DIR/cloudclear.service /etc/systemd/system/
sed -i "s|/opt/cloudclear|$APP_DIR|g" /etc/systemd/system/cloudclear.service
systemctl daemon-reload
systemctl enable cloudclear

# ── 7. Nginx 配置 ──────────────────────────────────
echo "[7/7] 配置 Nginx..."
cp $APP_DIR/nginx.conf /etc/nginx/sites-available/cloudclear
sed -i "s|your-domain.com|$DOMAIN|g" /etc/nginx/sites-available/cloudclear
sed -i "s|/opt/cloudclear|$APP_DIR|g" /etc/nginx/sites-available/cloudclear
ln -sf /etc/nginx/sites-available/cloudclear /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# 测试 Nginx 配置
nginx -t

# 启动服务
systemctl restart cloudclear
systemctl restart nginx

echo ""
echo "============================================"
echo " 部署完成！"
echo " 访问地址: http://$DOMAIN"
echo ""
echo " 常用命令:"
echo "   systemctl status cloudclear   # 查看服务状态"
echo "   systemctl restart cloudclear  # 重启服务"
echo "   journalctl -u cloudclear -f   # 查看日志"
echo "   tail -f /var/log/cloudclear/error.log"
echo "============================================"

#!/usr/bin/env python3
"""
CloudClear AI — Waitress 生产服务器
监听 0.0.0.0:80，适合 Windows Server 生产环境
需要以管理员身份运行
"""
import sys
import logging
from waitress import serve
from app import app, load_model

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("CloudClear-Server")

if __name__ == "__main__":
    logger.info("正在加载 AI 模型...")
    load_model()

    logger.info("=" * 50)
    logger.info("CloudClear AI 生产服务器启动")
    logger.info("监听: http://0.0.0.0:80")
    logger.info("=" * 50)

    serve(app, host="0.0.0.0", port=80, threads=4,
          connection_limit=100,
          channel_timeout=300,
          cleanup_interval=30)

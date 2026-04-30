# Gunicorn 生产配置 — CloudClear AI
import multiprocessing

# 绑定地址
bind = "127.0.0.1:8000"

# Worker 数量 (CPU 密集型任务不宜过多)
workers = multiprocessing.cpu_count()

# Worker 类型
worker_class = "sync"

# 每个 worker 的线程数
threads = 2

# 超时设置 (模型推理可能需要较长时间)
timeout = 300
graceful_timeout = 30

# 日志
accesslog = "/var/log/cloudclear/access.log"
errorlog = "/var/log/cloudclear/error.log"
loglevel = "info"

# 进程命名
proc_name = "cloudclear"

# 预加载应用 (共享模型，节省内存)
preload_app = True

# 最大请求数后重启 worker (防止内存泄漏)
max_requests = 100
max_requests_jitter = 20

# Daemon 模式
daemon = False
pidfile = "/var/run/cloudclear.pid"

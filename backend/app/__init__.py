"""
MiroFish Backend - Flask应用工厂
"""

import os
import warnings

# 抑制 multiprocessing resource_tracker 的警告（来自第三方库如 transformers）
# 需要在所有其他导入之前设置
warnings.filterwarnings("ignore", message=".*resource_tracker.*")

from flask import Flask, jsonify, request
from flask_cors import CORS

try:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    LIMITER_AVAILABLE = True
except ImportError:
    LIMITER_AVAILABLE = False

from .config import Config
from .utils.logger import setup_logger, get_logger


# Exported limiter (may be a no-op if flask-limiter is unavailable)
if LIMITER_AVAILABLE:
    limiter = Limiter(key_func=get_remote_address)
else:
    class _NoopLimiter:
        def limit(self, *_a, **_kw):
            def deco(f):
                return f
            return deco

        def init_app(self, app):
            pass
    limiter = _NoopLimiter()


def create_app(config_class=Config):
    """Flask应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # 设置JSON编码：确保中文直接显示（而不是 \uXXXX 格式）
    # Flask >= 2.3 使用 app.json.ensure_ascii，旧版本使用 JSON_AS_ASCII 配置
    if hasattr(app, 'json') and hasattr(app.json, 'ensure_ascii'):
        app.json.ensure_ascii = False
    
    # 设置日志
    logger = setup_logger('mirofish')
    
    # 只在 reloader 子进程中打印启动信息（避免 debug 模式下打印两次）
    is_reloader_process = os.environ.get('WERKZEUG_RUN_MAIN') == 'true'
    debug_mode = app.config.get('DEBUG', False)
    should_log_startup = not debug_mode or is_reloader_process
    
    if should_log_startup:
        logger.info("=" * 50)
        logger.info("MiroFish Backend 启动中...")
        logger.info("=" * 50)
    
    # 启用CORS — 限制来源（通过 CORS_ORIGINS 环境变量配置）
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config.get('CORS_ORIGINS', [])}},
        supports_credentials=True,
    )

    # Rate limiting
    if LIMITER_AVAILABLE:
        limiter.init_app(app)
        if should_log_startup:
            logger.info(f"Rate limiting enabled: {app.config.get('RATELIMIT_DEFAULT')}")
    
    # 注册模拟进程清理函数（确保服务器关闭时终止所有模拟进程）
    from .services.simulation_runner import SimulationRunner
    SimulationRunner.register_cleanup()
    if should_log_startup:
        logger.info("已注册模拟进程清理函数")
    
    # 请求日志中间件 — 不记录请求体以避免敏感数据泄露
    @app.before_request
    def log_request():
        get_logger('mirofish.request').debug(f"{request.method} {request.path}")

    @app.after_request
    def log_response(response):
        get_logger('mirofish.request').debug(f"→ {response.status_code}")
        return response

    # 统一错误处理 — 避免泄露 traceback 给客户端
    @app.errorhandler(404)
    def not_found(_e):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(429)
    def rate_limited(_e):
        return jsonify({'error': 'Rate limit exceeded'}), 429

    @app.errorhandler(500)
    def server_error(e):
        app.logger.exception("Internal server error")
        return jsonify({'error': 'Internal server error'}), 500
    
    # 注册蓝图
    from .api import graph_bp, simulation_bp, report_bp
    app.register_blueprint(graph_bp, url_prefix='/api/graph')
    app.register_blueprint(simulation_bp, url_prefix='/api/simulation')
    app.register_blueprint(report_bp, url_prefix='/api/report')
    
    # 健康检查
    @app.route('/health')
    def health():
        return {'status': 'ok', 'service': 'MiroFish Backend'}
    
    if should_log_startup:
        logger.info("MiroFish Backend 启动完成")
    
    return app


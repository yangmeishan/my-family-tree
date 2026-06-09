from flask import Flask, session, request, abort
import logging
import os

# 【可选安全依赖】尝试导入安全模块，如果不存在则跳过（开发环境）
try:
    from flask_talisman import Talisman
    TALISMAN_AVAILABLE = True
except ImportError:
    TALISMAN_AVAILABLE = False
    print("【警告】flask-talisman 未安装，跳过安全头部配置（生产环境建议安装）")

try:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    LIMITER_AVAILABLE = True
except ImportError:
    LIMITER_AVAILABLE = False
    print("【警告】flask-limiter 未安装，跳过敏感操作防护（生产环境建议安装）")

# 【关键】从 extensions 导入已创建的实例
from extensions import db, login_manager
from models import User  # 需要导入User模型用于user_loader
from views import main  # 导入蓝图

def create_app(config_name='production'):
    app = Flask(__name__)
    
    # 【安全】加载配置
    if config_name == 'development':
        from config import DevelopmentConfig
        app.config.from_object(DevelopmentConfig)
    else:
        from config import ProductionConfig
        app.config.from_object(ProductionConfig)
    
    # 【安全】配置日志
    logging.basicConfig(
        level=app.config['LOG_LEVEL'],
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('app.log'),
            logging.StreamHandler()
        ]
    )
    app.logger.info('应用启动 - 环境: %s', config_name)
    
    # 【安全】限制请求频率（防止暴力破解和DoS攻击）
    if LIMITER_AVAILABLE:
        limiter = Limiter(
            get_remote_address,
            app=app,
            default_limits=["100 per minute", "5 per second"],
            storage_uri="memory://",
        )
    
    # 【安全】安全HTTP头部（Talisman）
    if TALISMAN_AVAILABLE:
        Talisman(app, 
                 content_security_policy={
                     'default-src': "'self'",
                     'script-src': "'self' 'unsafe-inline'",
                     'style-src': "'self' 'unsafe-inline'",
                     'img-src': "'self' data:",
                 },
                 force_https=not app.debug)  # 生产环境强制HTTPS
    
    # 【安全】主机头验证（防止HTTP Host头攻击）
    @app.before_request
    def validate_host():
        if not app.debug:
            allowed_hosts = app.config['ALLOWED_HOSTS']
            host = request.host.split(':')[0]
            if host not in allowed_hosts:
                app.logger.warning('非法主机头: %s', request.host)
                abort(400)
    
    # 初始化扩展（使用 extensions.py 中已创建的实例）
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'
    login_manager.session_protection = 'strong'  # 强会话保护
    
    # 【关键】定义 user_loader 回调函数，Flask-Login 必需
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # 【安全】登录失败时记录日志
    @login_manager.unauthorized_handler
    def unauthorized():
        app.logger.warning('未授权访问尝试 - IP: %s, 路径: %s', 
                          request.remote_addr, request.path)
        return '未授权访问', 401
    
    # 【关键】添加全局上下文处理器，提供当前用户角色信息给模板
    @app.context_processor
    def inject_user_role():
        if 'user_id' in session:
            user = User.query.get(session['user_id'])
            if user:
                return {'current_user_role': user.role}
        return {'current_user_role': None}
    
    # 注册蓝图
    app.register_blueprint(main)
    
    # 【可选】在首次运行时创建表并初始化默认用户
    with app.app_context():
        db.create_all()
        from auth import init_default_user
        init_default_user()
    
    return app

if __name__ == '__main__':
    # 开发环境运行
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=5000)

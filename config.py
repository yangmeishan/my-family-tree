# config.py - 安全配置文件
import os
from datetime import timedelta

# 从环境变量读取配置，确保敏感信息不硬编码
class Config:
    # 【安全】强随机密钥 - 生产环境必须从环境变量获取
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or 'generate-a-very-long-random-secret-key-here-at-least-32-characters'
    
    # 【安全】数据库路径
    DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'family.db')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{DB_PATH}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 【安全】会话配置
    SESSION_COOKIE_SECURE = True  # 只在HTTPS下发送Cookie
    SESSION_COOKIE_HTTPONLY = True  # 禁止JavaScript访问Cookie
    SESSION_COOKIE_SAMESITE = 'Lax'  # 防止CSRF
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)  # 会话有效期2小时
    
    # 【安全】禁用JSON排序（性能和安全）
    JSON_SORT_KEYS = False
    
    # 【日志】配置日志级别
    LOG_LEVEL = os.environ.get('FLASK_LOG_LEVEL') or 'INFO'
    
    # 【安全】允许的主机（生产环境应限制）
    ALLOWED_HOSTS = os.environ.get('FLASK_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')

class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    SESSION_COOKIE_SECURE = False  # 开发环境允许HTTP

class ProductionConfig(Config):
    """生产环境配置 - 外网部署使用"""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True  # 强制HTTPS

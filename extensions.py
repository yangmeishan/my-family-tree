# extensions.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# 创建全局扩展实例
db = SQLAlchemy()
login_manager = LoginManager()

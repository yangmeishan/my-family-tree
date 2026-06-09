# auth.py - 完整代码，请直接覆盖
from functools import wraps
from flask import session, redirect, url_for, flash, g, request
from models import User
# 【关键】从 extensions 导入 db，避免循环导入
from extensions import db
from flask_login import current_user
from werkzeug.security import generate_password_hash
from datetime import datetime

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role_name):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('main.login'))
            
            user = User.query.get(session['user_id'])
            if not user:
                flash('会话失效，请重新登录。', 'error')
                return redirect(url_for('main.login'))
            
            # 定义角色权限层级（值越大权限越高）
            role_hierarchy = {
                'viewer': 1,
                'user': 1,
                'editor': 2,
                'admin': 3,
                'super_admin': 4
            }

            user_level = role_hierarchy.get(user.role, 0)
            required_level = role_hierarchy.get(role_name, 999)  # 未知角色默认拒绝

            if user_level < required_level:
                flash(f'您需要 "{role_name}" 权限才能访问此页面。', 'error')
                return redirect(url_for('main.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def init_default_user():
    db.create_all()
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(
            username='admin',
            password_hash=generate_password_hash('admin123', method='pbkdf2:sha256'),
            role='super_admin'
        )
        db.session.add(admin_user)
        db.session.commit()
        print("✅ 已创建 super_admin 用户: admin / admin123")
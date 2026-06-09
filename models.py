# models.py
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, datetime
from extensions import db
from enum import Enum

class UserRole(Enum):
    ADMIN = 'admin'
    EDITOR = 'editor'
    VIEWER = 'viewer'

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='viewer')  # 'admin', 'editor', 'viewer'
    last_login_at = db.Column(db.DateTime)
    last_login_ip = db.Column(db.String(50))
    login_count = db.Column(db.Integer, default=0)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class FamilyMember(db.Model):
    __tablename__ = 'family_member'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    style_name = db.Column(db.String(100))
    gender = db.Column(db.String(10), default='male')  # 'male' 或 'female'
    birth_date = db.Column(db.Date)
    death_date = db.Column(db.Date)
    father_id = db.Column(db.Integer, db.ForeignKey('family_member.id'))
    mother_id = db.Column(db.Integer, db.ForeignKey('family_member.id'))
    father_name = db.Column(db.String(100))  # 父亲姓名（直接存储，用于配偶非家族成员的情况）
    mother_name = db.Column(db.String(100))  # 母亲姓名（直接存储，用于配偶非家族成员的情况）
    avatar = db.Column(db.String(200))  # 头像文件路径

    @property
    def father(self):
        if self.father_id:
            from models import FamilyMember
            return FamilyMember.query.get(self.father_id)
        return None
    
    @property
    def mother(self):
        if self.mother_id:
            from models import FamilyMember
            return FamilyMember.query.get(self.mother_id)
        return None
    
    @property
    def children(self):
        from models import FamilyMember
        return FamilyMember.query.filter(
            (FamilyMember.father_id == self.id) | (FamilyMember.mother_id == self.id)
        ).all()
    
    spouses = db.relationship('SpouseInfo', back_populates='member')

    def __repr__(self):
        return f"<FamilyMember {self.id}: {self.name}>"


class SpouseInfo(db.Model):
    __tablename__ = 'spouse_info'
    
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('family_member.id'), nullable=False)
    spouse_name = db.Column(db.String(100), nullable=False)
    birth_date = db.Column(db.Date)
    marriage_date = db.Column(db.Date)
    death_date = db.Column(db.Date)
    native_place = db.Column(db.String(200))

    member = db.relationship('FamilyMember', back_populates='spouses')

    def __repr__(self):
        return f"<SpouseInfo {self.id}: {self.spouse_name} for Member {self.member_id}>"


class FamilyConfig(db.Model):
    """家族配置信息 - 存储可编辑的展示内容"""
    __tablename__ = 'family_config'
    
    id = db.Column(db.Integer, primary_key=True)
    config_key = db.Column(db.String(50), unique=True, nullable=False)  # 配置键
    config_value = db.Column(db.Text)  # 配置值
    description = db.Column(db.String(200))  # 配置描述
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<FamilyConfig {self.config_key}>"


class LoginLog(db.Model):
    """用户登录日志"""
    __tablename__ = 'login_log'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    username = db.Column(db.String(80), nullable=False)  # 冗余存储，便于查询
    login_time = db.Column(db.DateTime, default=datetime.now, nullable=False)
    login_ip = db.Column(db.String(50))
    login_location = db.Column(db.String(200))  # IP地理位置（可选）
    user_agent = db.Column(db.String(500))  # 浏览器信息
    login_result = db.Column(db.String(20), nullable=False)  # 'success' 或 'failed'
    failure_reason = db.Column(db.String(200))  # 失败原因

    user = db.relationship('User', backref=db.backref('login_logs', lazy=True))

    def __repr__(self):
        return f"<LoginLog {self.username} @ {self.login_time} ({self.login_result})>"


class OperationLog(db.Model):
    """管理员操作日志"""
    __tablename__ = 'operation_log'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    username = db.Column(db.String(80), nullable=False)  # 冗余存储
    operation_time = db.Column(db.DateTime, default=datetime.now, nullable=False)
    operation_type = db.Column(db.String(50), nullable=False)  # 操作类型：add_member, edit_member, delete_member 等
    operation_module = db.Column(db.String(50))  # 操作模块：member, user, system 等
    target_id = db.Column(db.Integer)  # 操作目标ID
    target_name = db.Column(db.String(200))  # 操作目标名称
    operation_detail = db.Column(db.Text)  # 操作详情
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(500))

    user = db.relationship('User', backref=db.backref('operation_logs', lazy=True))

    def __repr__(self):
        return f"<OperationLog {self.username} {self.operation_type} @ {self.operation_time}>"


class BackupRecord(db.Model):
    """数据库备份记录"""
    __tablename__ = 'backup_record'
    
    id = db.Column(db.Integer, primary_key=True)
    backup_time = db.Column(db.DateTime, default=datetime.now, nullable=False)
    backup_type = db.Column(db.String(20), nullable=False)  # 'auto' 或 'manual'
    backup_path = db.Column(db.String(500), nullable=False)
    backup_size = db.Column(db.BigInteger)  # 备份文件大小（字节）
    record_count = db.Column(db.Integer)  # 备份的记录数
    status = db.Column(db.String(20), nullable=False)  # 'success' 或 'failed'
    error_message = db.Column(db.Text)  # 失败时的错误信息

    def __repr__(self):
        return f"<BackupRecord {self.backup_time} ({self.status})>"

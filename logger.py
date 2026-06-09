# logger.py - 日志记录工具
from datetime import datetime
from models import LoginLog, OperationLog
from extensions import db
import json

def log_login(user_id, username, login_ip, user_agent, success=True, reason=None, location=None):
    """
    记录用户登录日志
    
    :param user_id: 用户ID
    :param username: 用户名
    :param login_ip: 登录IP
    :param user_agent: 浏览器信息
    :param success: 登录是否成功
    :param reason: 失败原因（可选）
    :param location: IP地理位置（可选）
    """
    login_log = LoginLog(
        user_id=user_id,
        username=username,
        login_time=datetime.now(),
        login_ip=login_ip,
        user_agent=user_agent[:500] if user_agent else None,
        login_result='success' if success else 'failed',
        failure_reason=reason,
        login_location=location
    )
    
    try:
        db.session.add(login_log)
        db.session.commit()
        print(f"【登录日志】{username} 登录 {'成功' if success else '失败'} - IP: {login_ip}")
    except Exception as e:
        db.session.rollback()
        print(f"【错误】记录登录日志失败: {e}")


def log_operation(user_id, username, operation_type, operation_module, 
                  target_id=None, target_name=None, operation_detail=None,
                  ip_address=None, user_agent=None):
    """
    记录管理员操作日志
    
    :param user_id: 用户ID
    :param username: 用户名
    :param operation_type: 操作类型（如 'add_member', 'edit_member', 'delete_member'）
    :param operation_module: 操作模块（如 'member', 'user', 'system'）
    :param target_id: 操作目标ID
    :param target_name: 操作目标名称
    :param operation_detail: 操作详情（JSON格式或文本）
    :param ip_address: IP地址
    :param user_agent: 浏览器信息
    """
    # 如果详情是字典，转换为JSON字符串
    if isinstance(operation_detail, dict):
        operation_detail = json.dumps(operation_detail, ensure_ascii=False)
    
    operation_log = OperationLog(
        user_id=user_id,
        username=username,
        operation_time=datetime.now(),
        operation_type=operation_type,
        operation_module=operation_module,
        target_id=target_id,
        target_name=target_name[:200] if target_name else None,
        operation_detail=operation_detail,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None
    )
    
    try:
        db.session.add(operation_log)
        db.session.commit()
        print(f"【操作日志】{username} {operation_type} - 模块: {operation_module}")
    except Exception as e:
        db.session.rollback()
        print(f"【错误】记录操作日志失败: {e}")


def get_login_logs(page=1, per_page=20, user_id=None):
    """
    获取登录日志列表
    
    :param page: 页码
    :param per_page: 每页数量
    :param user_id: 按用户ID筛选（可选）
    """
    query = LoginLog.query.order_by(LoginLog.login_time.desc())
    
    if user_id:
        query = query.filter_by(user_id=user_id)
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated


def get_operation_logs(page=1, per_page=20, user_id=None, module=None):
    """
    获取操作日志列表
    
    :param page: 页码
    :param per_page: 每页数量
    :param user_id: 按用户ID筛选（可选）
    :param module: 按模块筛选（可选）
    """
    query = OperationLog.query.order_by(OperationLog.operation_time.desc())
    
    if user_id:
        query = query.filter_by(user_id=user_id)
    if module:
        query = query.filter_by(operation_module=module)
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated

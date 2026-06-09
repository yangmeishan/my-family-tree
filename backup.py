# backup.py - 数据库备份工具
import os
import shutil
import time
from datetime import datetime
from models import BackupRecord
from extensions import db
import sqlite3

# 备份配置
BACKUP_DIR = 'backups'
MAX_BACKUPS = 30  # 保留最近30个备份
AUTO_BACKUP_HOUR = 2  # 自动备份时间（凌晨2点）

def init_backup_dir():
    """初始化备份目录"""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    print(f"【备份】备份目录: {os.path.abspath(BACKUP_DIR)}")

def get_backup_filename(backup_type='auto'):
    """
    生成备份文件名
    
    :param backup_type: 备份类型 'auto' 或 'manual'
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"family_backup_{backup_type}_{timestamp}.db"

def create_backup(backup_type='auto'):
    """
    创建数据库备份
    
    :param backup_type: 备份类型 'auto'（定时）或 'manual'（手动）
    :return: 备份文件路径
    """
    init_backup_dir()
    
    # 获取当前数据库路径
    from app import create_app
    app = create_app('development')  # 使用开发配置只是为了获取数据库路径
    
    with app.app_context():
        db_path = app.config.get('DB_PATH', 'instance/family.db')
    
    if not os.path.exists(db_path):
        print(f"【错误】数据库文件不存在: {db_path}")
        return None
    
    try:
        # 生成备份文件名和路径
        backup_filename = get_backup_filename(backup_type)
        backup_path = os.path.join(BACKUP_DIR, backup_filename)
        
        # 执行备份（复制数据库文件）
        shutil.copy2(db_path, backup_path)
        
        # 验证备份是否成功
        if os.path.exists(backup_path):
            backup_size = os.path.getsize(backup_path)
            
            # 获取数据库记录数
            record_count = 0
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM family_member")
                record_count = cursor.fetchone()[0]
                conn.close()
            except Exception as e:
                print(f"【警告】统计记录数失败: {e}")
            
            # 记录备份记录到数据库
            with app.app_context():
                backup_record = BackupRecord(
                    backup_time=datetime.now(),
                    backup_type=backup_type,
                    backup_path=backup_path,
                    backup_size=backup_size,
                    record_count=record_count,
                    status='success'
                )
                db.session.add(backup_record)
                db.session.commit()
            
            # 清理旧备份
            cleanup_old_backups()
            
            print(f"【备份成功】{backup_path} - 大小: {backup_size} bytes, 记录数: {record_count}")
            return backup_path
        else:
            print(f"【错误】备份文件创建失败")
            return None
            
    except Exception as e:
        # 记录失败
        with app.app_context():
            backup_record = BackupRecord(
                backup_time=datetime.now(),
                backup_type=backup_type,
                backup_path='',
                status='failed',
                error_message=str(e)
            )
            db.session.add(backup_record)
            db.session.commit()
        
        print(f"【备份失败】{e}")
        return None

def cleanup_old_backups():
    """清理旧备份，只保留最近的MAX_BACKUPS个"""
    init_backup_dir()
    
    # 获取所有备份文件
    backup_files = []
    for f in os.listdir(BACKUP_DIR):
        if f.startswith('family_backup_') and f.endswith('.db'):
            full_path = os.path.join(BACKUP_DIR, f)
            if os.path.isfile(full_path):
                backup_files.append((full_path, os.path.getmtime(full_path)))
    
    # 按修改时间排序（最新的在后面）
    backup_files.sort(key=lambda x: x[1])
    
    # 删除多余的备份
    files_to_delete = backup_files[:-MAX_BACKUPS]
    for file_path, _ in files_to_delete:
        try:
            os.remove(file_path)
            print(f"【清理】删除旧备份: {file_path}")
        except Exception as e:
            print(f"【错误】删除旧备份失败: {file_path} - {e}")

def get_backup_records(page=1, per_page=20):
    """
    获取备份记录列表
    
    :param page: 页码
    :param per_page: 每页数量
    """
    query = BackupRecord.query.order_by(BackupRecord.backup_time.desc())
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated

def restore_backup(backup_path):
    """
    从备份恢复数据库
    
    :param backup_path: 备份文件路径
    :return: 是否成功
    """
    if not os.path.exists(backup_path):
        print(f"【错误】备份文件不存在: {backup_path}")
        return False
    
    from app import create_app
    app = create_app('development')
    db_path = None
    
    with app.app_context():
        db_path = app.config.get('DB_PATH', 'instance/family.db')
    
    try:
        # 先备份当前数据库
        create_backup('manual')
        
        # 停止应用（如果运行中），然后复制备份文件
        shutil.copy2(backup_path, db_path)
        
        print(f"【恢复成功】从 {backup_path} 恢复到 {db_path}")
        return True
    except Exception as e:
        print(f"【恢复失败】{e}")
        return False

def schedule_auto_backup():
    """
    定时自动备份（应在后台线程运行）
    
    每小时检查一次，如果到达备份时间则执行备份
    """
    import threading
    
    def backup_loop():
        while True:
            now = datetime.now()
            # 检查是否到达备份时间（凌晨2点）
            if now.hour == AUTO_BACKUP_HOUR and now.minute < 5:
                # 确保每小时只执行一次
                if not any(f'family_backup_auto_{now.strftime("%Y%m%d")}' in f 
                          for f in os.listdir(BACKUP_DIR) if os.path.isfile(os.path.join(BACKUP_DIR, f))):
                    create_backup('auto')
            time.sleep(3600)  # 每小时检查一次
    
    # 在后台线程启动定时备份
    thread = threading.Thread(target=backup_loop, daemon=True)
    thread.start()
    print(f"【备份】定时备份服务已启动，每天 {AUTO_BACKUP_HOUR}:00 自动执行")

# 测试备份
if __name__ == '__main__':
    # 测试手动备份
    result = create_backup('manual')
    print(f"测试备份结果: {result}")

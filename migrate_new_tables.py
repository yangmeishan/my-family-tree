# migrate_new_tables.py - 创建新的日志和备份表
import sqlite3
import os

# 数据库路径
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'family.db')

print("数据库路径:", db_path)

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 创建 login_log 表
    print("正在创建 login_log 表...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS login_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            login_time TEXT NOT NULL,
            login_ip TEXT,
            login_location TEXT,
            user_agent TEXT,
            login_result TEXT NOT NULL,
            failure_reason TEXT,
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    ''')
    print("login_log 表创建成功!")
    
    # 创建 operation_log 表
    print("正在创建 operation_log 表...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS operation_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            operation_time TEXT NOT NULL,
            operation_type TEXT NOT NULL,
            operation_module TEXT,
            target_id INTEGER,
            target_name TEXT,
            operation_detail TEXT,
            ip_address TEXT,
            user_agent TEXT,
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    ''')
    print("operation_log 表创建成功!")
    
    # 创建 backup_record 表
    print("正在创建 backup_record 表...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS backup_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            backup_time TEXT NOT NULL,
            backup_type TEXT NOT NULL,
            backup_path TEXT NOT NULL,
            backup_size INTEGER,
            record_count INTEGER,
            status TEXT NOT NULL,
            error_message TEXT
        )
    ''')
    print("backup_record 表创建成功!")
    
    conn.commit()
    print("所有表创建完成!")
    
except sqlite3.Error as e:
    print("数据库错误:", e)
    conn.rollback()
except Exception as e:
    print("发生错误:", e)
    conn.rollback()
finally:
    conn.close()
    print("数据库连接已关闭")

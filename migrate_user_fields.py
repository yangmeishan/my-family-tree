# migrate_user_fields.py - 添加用户表新字段
import sqlite3
import os

# 数据库路径
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'family.db')

print("数据库路径:", db_path)

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 添加 last_login_at 字段
    print("正在添加 last_login_at 字段...")
    cursor.execute("ALTER TABLE user ADD COLUMN last_login_at TEXT")
    
    # 添加 last_login_ip 字段
    print("正在添加 last_login_ip 字段...")
    cursor.execute("ALTER TABLE user ADD COLUMN last_login_ip TEXT")
    
    # 添加 login_count 字段
    print("正在添加 login_count 字段...")
    cursor.execute("ALTER TABLE user ADD COLUMN login_count INTEGER DEFAULT 0")
    
    conn.commit()
    print("用户表字段添加成功!")
    
    # 初始化现有用户的 login_count 为 0
    print("正在初始化现有用户的 login_count...")
    cursor.execute("UPDATE user SET login_count = 0 WHERE login_count IS NULL")
    conn.commit()
    print("初始化完成!")
    
except sqlite3.OperationalError as e:
    if "duplicate column name" in str(e):
        print("提示: 字段可能已存在 -", e)
    else:
        print("错误:", e)
except Exception as e:
    print("发生错误:", e)
    conn.rollback()
finally:
    conn.close()
    print("数据库连接已关闭")

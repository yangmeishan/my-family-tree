# fix_datetime_format.py - 修复配置表中的日期时间格式
import sqlite3
import os
from datetime import datetime

# 数据库路径
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'family.db')

print("数据库路径:", db_path)

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 查询所有记录，找出需要修复的
    cursor.execute("SELECT id, created_at, updated_at FROM family_config")
    records = cursor.fetchall()
    
    print("发现", len(records), "条记录需要检查")
    
    # 获取当前时间的ISO格式
    now_iso = datetime.now().isoformat()
    
    # 修复每条记录
    for record in records:
        id, created_at, updated_at = record
        needs_update = False
        
        if created_at == 'now' or created_at is None or not created_at:
            created_at = now_iso
            needs_update = True
        
        if updated_at == 'now' or updated_at is None or not updated_at:
            updated_at = now_iso
            needs_update = True
        
        if needs_update:
            cursor.execute('''
                UPDATE family_config 
                SET created_at = ?, updated_at = ? 
                WHERE id = ?
            ''', (created_at, updated_at, id))
            print("  修复记录 ID:", id)
    
    conn.commit()
    print("所有记录修复完成!")
    
except sqlite3.Error as e:
    print("数据库错误:", e)
    conn.rollback()
except Exception as e:
    print("发生错误:", e)
    conn.rollback()
finally:
    conn.close()
    print("数据库连接已关闭")

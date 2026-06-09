import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'family.db')
print(f"数据库路径: {db_path}")
print(f"数据库文件存在: {os.path.exists(db_path)}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查 family_member 表结构
    cursor.execute("PRAGMA table_info(family_member);")
    columns = cursor.fetchall()
    print("\n表结构:")
    for col in columns:
        print(f"  {col[1]} ({col[2]})")
    
    # 检查数据
    cursor.execute("SELECT id, name, father_id, mother_id FROM family_member;")
    rows = cursor.fetchall()
    print("\n成员数据:")
    for row in rows:
        print(f"  ID:{row[0]}, 姓名:{row[1]}, 父亲ID:{row[2]}, 母亲ID:{row[3]}")
    
    conn.close()
except Exception as e:
    print(f"错误: {e}")

import sqlite3
import os

# 获取正确的数据库路径（与 app.py 一致）
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'family.db')

print("尝试连接数据库：%s" % db_path)

if not os.path.exists(db_path):
    # 检查其他可能的位置
    alt_paths = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'family.db'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'family_tree.db')
    ]
    for alt in alt_paths:
        if os.path.exists(alt):
            db_path = alt
            print("使用备选路径：%s" % db_path)
            break

if not os.path.exists(db_path):
    print("错误：未找到数据库文件！")
    exit(1)

# 连接到数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 添加新字段
try:
    cursor.execute('ALTER TABLE family_member ADD COLUMN father_name TEXT;')
    print("SUCCESS: 添加 father_name 字段成功")
except sqlite3.OperationalError as e:
    if "duplicate column name" in str(e):
        print("INFO: father_name 字段已存在")
    else:
        print("ERROR: %s" % e)
        # 列出表结构
        cursor.execute("PRAGMA table_info(family_member);")
        columns = cursor.fetchall()
        print("当前表结构：%s" % columns)
        raise e

# 提交并关闭连接
conn.commit()
conn.close()

print("数据库迁移完成！")
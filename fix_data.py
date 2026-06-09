import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'family.db')

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 查看当前数据
    cursor.execute("SELECT id, name, father_id, mother_id FROM family_member;")
    rows = cursor.fetchall()
    print("修复前的数据:")
    for row in rows:
        print(f"  ID:{row[0]}, 姓名:{row[1]}, 父亲ID:{row[2]}, 母亲ID:{row[3]}")
    
    # 修复数据：当母亲ID等于父亲ID时，将母亲ID设为None
    # 这样可以让配偶信息来显示母亲
    fix_count = 0
    for row in rows:
        member_id, name, father_id, mother_id = row
        if father_id is not None and mother_id == father_id:
            cursor.execute("UPDATE family_member SET mother_id = NULL WHERE id = ?", (member_id,))
            fix_count += 1
            print(f"  修复: {name} 的母亲ID从 {mother_id} 改为 NULL")
    
    conn.commit()
    print(f"\n修复完成，共修复 {fix_count} 条记录")
    
    # 查看修复后的数据
    cursor.execute("SELECT id, name, father_id, mother_id FROM family_member;")
    rows = cursor.fetchall()
    print("\n修复后的数据:")
    for row in rows:
        print(f"  ID:{row[0]}, 姓名:{row[1]}, 父亲ID:{row[2]}, 母亲ID:{row[3]}")
    
    conn.close()
except Exception as e:
    print(f"错误: {e}")

import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'family.db')

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 获取成员数据
cursor.execute("SELECT id, name, father_id, mother_id FROM family_member;")
members = cursor.fetchall()

# 获取配偶数据
cursor.execute("SELECT member_id, spouse_name FROM spouse_info;")
spouses = cursor.fetchall()

# 创建配偶字典
spouse_dict = {}
for member_id, spouse_name in spouses:
    if member_id not in spouse_dict:
        spouse_dict[member_id] = []
    spouse_dict[member_id].append(spouse_name)

# 创建成员字典
member_dict = {m[0]: m[1] for m in members}

print("成员及其父母信息:")
print("-" * 60)
for member_id, name, father_id, mother_id in members:
    father_name = member_dict.get(father_id, "无") if father_id else "无"
    mother_name = member_dict.get(mother_id, "无") if mother_id else "无"
    
    # 检查父母是否为同一人
    if father_id and father_id == mother_id:
        status = "❌ 父母相同"
        # 尝试从父亲配偶获取母亲姓名
        if father_id in spouse_dict:
            suggested_mother = spouse_dict[father_id][0]
            status += f" (建议母亲: {suggested_mother})"
    else:
        status = "✅ 正常"
    
    print(f"姓名: {name}")
    print(f"  ID: {member_id}")
    print(f"  父亲ID: {father_id} -> 父亲姓名: {father_name}")
    print(f"  母亲ID: {mother_id} -> 母亲姓名: {mother_name}")
    print(f"  状态: {status}")
    print()

conn.close()

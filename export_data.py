# export_data.py
import sqlite3
import json
import os

def export_family_tree_to_json(db_path='instance/family.db', output_path='static/data/family_data.json'):
    """
    从 SQLite 数据库导出族谱数据为 JSON 文件。
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # 检查数据库文件是否存在
    if not os.path.exists(db_path):
        print(f"错误：数据库文件不存在 - {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 使用正确的表名 'family_member'
    cursor.execute("SELECT id, name, style_name, gender, birth_date, death_date, father_id, mother_id, mother_name FROM family_member")
    members = cursor.fetchall()
    
    # 获取配偶信息
    cursor.execute("SELECT member_id, spouse_name FROM spouse_info")
    spouse_map = {}
    for row in cursor.fetchall():
        member_id = row[0]
        spouse_name = row[1]
        if member_id not in spouse_map:
            spouse_map[member_id] = []
        spouse_map[member_id].append(spouse_name)
    
    # 将元组列表转换为字典列表
    members_list = []
    for member in members:
        member_id = member[0]
        members_list.append({
            "id": member_id,
            "name": member[1],
            "style_name": member[2] or "",
            "gender": member[3] or "male",
            "birth_date": member[4] or "",
            "death_date": member[5] or "",
            "father_id": member[6],
            "mother_id": member[7],
            "mother_name": member[8] or "",
            "spouses": spouse_map.get(member_id, [])
        })
    
    # 写入 JSON 文件
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(members_list, f, ensure_ascii=False, indent=2)
    
    conn.close()
    print(f"数据已成功导出至 {output_path}")

if __name__ == '__main__':
    export_family_tree_to_json()
# migrate_add_gender.py
"""
数据库迁移脚本：为 family_member 表添加 gender 字段
运行方式: python migrate_add_gender.py
"""
import sqlite3
import sys
import os

# 获取项目根目录
project_root = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(project_root, 'instance', 'family.db')  # 修正为实际的数据库文件名

def add_gender_column():
    """为 family_member 表添加 gender 列"""
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        print("请先运行应用以创建数据库")
        return False
    
    try:
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查 gender 列是否已存在
        cursor.execute("PRAGMA table_info(family_member)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'gender' in columns:
            print("✅ gender 列已存在，无需迁移")
            conn.close()
            return True
        
        # 添加 gender 列，默认值为 'male'
        print("正在添加 gender 列...")
        cursor.execute("ALTER TABLE family_member ADD COLUMN gender VARCHAR(10) DEFAULT 'male'")
        conn.commit()
        
        # 验证列是否添加成功
        cursor.execute("PRAGMA table_info(family_member)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'gender' in columns:
            print("✅ gender 列添加成功！")
            print(f"   当前 family_member 表的列: {', '.join(columns)}")
            conn.close()
            return True
        else:
            print("❌ gender 列添加失败")
            conn.close()
            return False
            
    except sqlite3.Error as e:
        print(f"❌ 数据库错误: {e}")
        if conn:
            conn.rollback()
            conn.close()
        return False
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        if conn:
            conn.close()
        return False

if __name__ == '__main__':
    print("=" * 60)
    print("横山沛郡族谱 - 数据库迁移工具")
    print("功能: 为 family_member 表添加 gender 字段")
    print("=" * 60)
    print()
    
    success = add_gender_column()
    
    print()
    if success:
        print("✨ 迁移完成！现在可以重新启动应用了。")
        sys.exit(0)
    else:
        print("️  迁移失败，请检查错误信息。")
        sys.exit(1)

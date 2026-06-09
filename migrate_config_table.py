# migrate_config_table.py - 创建家族配置表
import sqlite3
import os

# 数据库路径
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'family.db')

print("数据库路径:", db_path)

# 连接数据库
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 创建 family_config 表
    print("正在创建 family_config 表...")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS family_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_key TEXT UNIQUE NOT NULL,
            config_value TEXT,
            description TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    ''')
    print("family_config 表创建成功!")
    
    # 初始化默认配置
    default_configs = [
        ('family_intro', 
         '本家族历史悠久，源远流长。自始祖以来，世代相传，繁衍至今。家族成员遍布各地，但无论身在何处，都始终保持着深厚的家族情感和传统美德。\n\n我们致力于通过现代化的技术手段，记录和保存家族的珍贵历史，让后代子孙能够了解祖先的故事，传承家族的文化和精神。',
         '家族简介'),
        ('hometown_residence',
         '家族的根在这里，承载着几代人的记忆和情感。这里的一草一木，都见证着家族的成长与变迁。',
         '祖居地介绍'),
        ('hometown_customs',
         '淳朴的民风，深厚的文化底蕴，形成了独特的地域特色。这些传统文化是我们宝贵的精神财富。',
         '风土人情介绍'),
        ('hometown_culture',
         '家训家规代代相传，教育子孙做人做事的道理。这种文化传承是家族凝聚力的重要源泉。',
         '家族文化介绍')
    ]
    
    print("正在初始化默认配置...")
    for key, value, desc in default_configs:
        # 先检查是否已存在
        cursor.execute("SELECT id FROM family_config WHERE config_key = ?", (key,))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO family_config (config_key, config_value, description, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (key, value, desc, 'now', 'now'))
            print("  添加配置:", key)
        else:
            print("  配置已存在:", key)
    
    conn.commit()
    print("所有配置初始化完成!")
    
except sqlite3.Error as e:
    print("数据库错误:", e)
    conn.rollback()
except Exception as e:
    print("发生错误:", e)
    conn.rollback()
finally:
    conn.close()
    print("数据库连接已关闭")

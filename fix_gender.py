import sqlite3
import os

project_root = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(project_root, 'instance', 'family.db')

def add_gender_column():
    if not os.path.exists(db_path):
        print("ERROR: Database file not found:", db_path)
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(family_member)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'gender' in columns:
            print("SUCCESS: gender column already exists")
            conn.close()
            return True
        
        print("Adding gender column...")
        cursor.execute("ALTER TABLE family_member ADD COLUMN gender VARCHAR(10) DEFAULT 'male'")
        conn.commit()
        
        cursor.execute("PRAGMA table_info(family_member)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'gender' in columns:
            print("SUCCESS: gender column added")
            print("Columns:", ', '.join(columns))
            conn.close()
            return True
        else:
            print("ERROR: gender column not added")
            conn.close()
            return False
            
    except sqlite3.Error as e:
        print("DATABASE ERROR:", e)
        if conn:
            conn.rollback()
            conn.close()
        return False
    except Exception as e:
        print("ERROR:", e)
        if conn:
            conn.close()
        return False

if __name__ == '__main__':
    print("=" * 60)
    print("Family Tree System - Database Migration")
    print("Adding gender column to family_member table")
    print("=" * 60)
    print()
    
    success = add_gender_column()
    
    print()
    if success:
        print("Migration completed! Restart the application.")
    else:
        print("Migration failed.")

import sqlite3
import os
from db_config import DB_PATH

def migrate_database():
    """迁移数据库，确保base_subject表包含所有必要字段"""
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # 1. 检查base_subject表是否存在subject_type列
        cursor.execute("PRAGMA table_info(base_subject)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'subject_type' not in columns:
            print("Adding subject_type column to base_subject table")
            cursor.execute("""
                ALTER TABLE base_subject 
                ADD COLUMN subject_type TEXT DEFAULT '资产'
            """)
            conn.commit()
            print("Database migration completed successfully")
        else:
            print("Database schema is already up to date")
            
    except sqlite3.Error as e:
        print(f"Database migration failed: {str(e)}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    migrate_database()

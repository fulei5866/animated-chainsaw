# ocr_config.py - SQLite版本
import sqlite3
from db_config import DB_PATH

def create_ocr_config_table():
    """创建ocr_config表（SQLite版本）"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ocr_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        config_key TEXT NOT NULL UNIQUE,
        config_value TEXT,
        update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()
    conn.close()
    print("✅ ocr_config表创建成功！")

def get_ocr_config():
    """获取OCR配置"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT config_key, config_value FROM ocr_config")
    rows = cursor.fetchall()
    conn.close()
    
    config = {}
    for row in rows:
        config[row[0]] = row[1]
    return config

def save_ocr_config(api_key, api_url):
    """保存OCR配置"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 保存API Key
    cursor.execute(
        "INSERT OR REPLACE INTO ocr_config (config_key, config_value) VALUES (?, ?)",
        ("api_key", api_key)
    )
    
    # 保存API URL
    cursor.execute(
        "INSERT OR REPLACE INTO ocr_config (config_key, config_value) VALUES (?, ?)",
        ("api_url", api_url)
    )
    
    conn.commit()
    conn.close()

# 测试调用
if __name__ == "__main__":
    create_ocr_config_table()
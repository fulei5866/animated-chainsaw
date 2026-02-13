import sqlite3
from datetime import datetime
from db_config import DB_PATH

def create_voucher_rule_table():
    """创建凭证编号规则表"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS voucher_number_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prefix TEXT NOT NULL DEFAULT '记-',
        date_format TEXT NOT NULL DEFAULT 'YYYYMM',
        serial_length INTEGER NOT NULL DEFAULT 3,
        is_active INTEGER DEFAULT 1,
        update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    # 初始化默认规则
    cursor.execute("SELECT COUNT(*) FROM voucher_number_rules")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO voucher_number_rules DEFAULT VALUES")
    conn.commit()
    conn.close()

def generate_voucher_number():
    """根据规则生成唯一凭证号"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT prefix, date_format, serial_length FROM voucher_number_rules WHERE is_active = 1 LIMIT 1")
    rule = cursor.fetchone()
    if not rule:
        return None
    prefix, date_format, serial_len = rule
    date_str = datetime.now().strftime(date_format.replace("YYYY", "%Y").replace("MM", "%m").replace("DD", "%d"))
    # 获取当前日期的最大流水号
    cursor.execute("""
    SELECT MAX(SUBSTR(凭证号, LENGTH(?)+LENGTH(?)+1)) 
    FROM vouchers 
    WHERE 凭证号 LIKE ? || ? || '%'
    """, (prefix, date_str, prefix, date_str))
    max_serial = cursor.fetchone()[0] or 0
    new_serial = str(int(max_serial) + 1).zfill(serial_len)
    conn.close()
    return f"{prefix}{date_str}{new_serial}"
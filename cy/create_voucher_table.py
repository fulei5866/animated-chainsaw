from config import DB_PATH, VOUCHER_TABLE
import sqlite3

def create_voucher_table():
    """创建凭证表（字段严格对应Excel模板）"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # SQLite建表语句（主键为自增id，凭证号为唯一索引）
    create_sql = f"""
    CREATE TABLE IF NOT EXISTS {VOUCHER_TABLE} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        凭证日期 TEXT NOT NULL,
        凭证号 TEXT NOT NULL,
        附件数 INTEGER NOT NULL DEFAULT 0,
        摘要 TEXT NOT NULL,
        会计科目 TEXT NOT NULL,
        借方金额 REAL NOT NULL DEFAULT 0.00,
        贷方金额 REAL NOT NULL DEFAULT 0.00,
        制单人 TEXT NOT NULL,
        审核人 TEXT NOT NULL,
        导入时间 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    # ------------------------ MySQL版建表语句（可选）------------------------
    # create_sql = f"""
    # CREATE TABLE IF NOT EXISTS {VOUCHER_TABLE} (
    #     id INT AUTO_INCREMENT PRIMARY KEY,
    #     凭证日期 VARCHAR(20) NOT NULL,
    #     凭证号 VARCHAR(50) NOT NULL,
    #     附件数 INT NOT NULL DEFAULT 0,
    #     摘要 VARCHAR(255) NOT NULL,
    #     会计科目 VARCHAR(100) NOT NULL,
    #     借方金额 DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    #     贷方金额 DECIMAL(18,2) NOT NULL DEFAULT 0.00,
    #     制单人 VARCHAR(50) NOT NULL,
    #     审核人 TEXT NOT NULL,
    #     导入时间 DATETIME DEFAULT CURRENT_TIMESTAMP
    # ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    # """
    try:
        cursor.execute(create_sql)
        conn.commit()
        print(f"✅ 凭证表{VOUCHER_TABLE}创建/检查成功！")
    except Exception as e:
        print(f"❌ 凭证表创建失败：{str(e)}")
    finally:
        conn.close()

if __name__ == "__main__":
    create_voucher_table()
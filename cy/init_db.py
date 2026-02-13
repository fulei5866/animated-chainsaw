# init_db.py
import sqlite3
import os
# 导入数据库路径配置（确保db_config.py中有DB_PATH定义）
from db_config import DB_PATH

def init_database():
    """
    初始化SQLite数据库
    1. 创建必要的表（invoice、ocr_config）
    2. 检查并自动添加invoice表缺失的字段
    3. 兼容已存在的表结构，避免重复创建/报错
    """
    conn = None
    try:
        # 1. 连接SQLite数据库（修正MySQL连接提示）
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        print("✅ SQLite数据库连接成功！")

        # 2. 创建/检查invoice表（完整字段结构）
        # 先创建基础表（包含所有必要字段）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoice (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_code TEXT,                    -- 发票代码
                invoice_number TEXT NOT NULL UNIQUE,  -- 发票号码
                invoice_type TEXT,                    -- 发票类型
                invoice_date TEXT,                    -- 开票日期
                seller_name TEXT,                     -- 销售方名称
                buyer_name TEXT,                      -- 购买方名称
                amount REAL,                          -- 金额（不含税）
                total_amount REAL,                    -- 总金额
                tax_amount REAL,                      -- 税额
                total_with_tax REAL,                  -- 价税合计
                is_used INTEGER DEFAULT 0,            -- 是否已使用（0未使用，1已使用）
                voucher_no INTEGER,                   -- 关联凭证号
                create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- 创建时间
            )
        """)
        
        # 检查并添加可能缺失的字段（向后兼容）
        cursor.execute("PRAGMA table_info(invoice)")
        invoice_fields = [row[1] for row in cursor.fetchall()]
        
        # 定义所有必要字段及其类型
        required_fields = {
            'invoice_code': 'TEXT',
            'invoice_number': 'TEXT NOT NULL UNIQUE',
            'invoice_type': 'TEXT',
            'invoice_date': 'TEXT',
            'seller_name': 'TEXT',
            'buyer_name': 'TEXT',
            'amount': 'REAL',
            'total_amount': 'REAL',
            'tax_amount': 'REAL',
            'total_with_tax': 'REAL',
            'is_used': 'INTEGER DEFAULT 0',
            'voucher_no': 'INTEGER',
            'create_time': 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP'
        }
        
        for field, field_type in required_fields.items():
            if field not in invoice_fields:
                try:
                    cursor.execute(f"ALTER TABLE invoice ADD COLUMN {field} {field_type}")
                    print(f"✅ 成功给invoice表添加{field}字段！")
                except sqlite3.Error as e:
                    print(f"⚠️ 添加{field}字段失败（可能已存在）: {e}")
        
        print("✅ invoice表结构检查/更新完成！")

        # 3. 创建/检查ocr_config表（删除COMMENT，避免语法错误）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ocr_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_key VARCHAR(50) NOT NULL UNIQUE,  -- 配置键
                config_value TEXT,  -- 配置值
                update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- 更新时间
            )
        """)
        print("✅ ocr_config表创建/检查成功！")

        # 提交所有修改
        conn.commit()
        print("✅ 数据库初始化全部完成！")

    except sqlite3.Error as e:
        print(f"❌ 数据库初始化失败：{e}")
        if conn:
            conn.rollback()  # 出错时回滚
    finally:
        # 确保数据库连接关闭
        if conn:
            conn.close()

# 测试入口（单独运行该文件时执行初始化）
if __name__ == "__main__":
    init_database()
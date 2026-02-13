#!/usr/bin/env python3
# test_database.py - 测试数据库连接和表结构

import pymysql
import sys

def test_database():
    """测试数据库连接和表结构"""
    MYSQL_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "123456",
        "db": "finance_db",
        "charset": "utf8mb4",
        "autocommit": True,
        "cursorclass": pymysql.cursors.DictCursor
    }
    
    conn = None
    try:
        # 1. 测试数据库连接
        print("🔍 测试MySQL数据库连接...")
        conn = pymysql.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()
        print("✅ MySQL连接成功！")
        
        # 2. 检查数据库
        cursor.execute("SELECT DATABASE() as db")
        db_info = cursor.fetchone()
        print(f"📊 当前数据库: {db_info['db']}")
        
        # 3. 检查所有表
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print(f"📋 数据库中的表 ({len(tables)}个):")
        for table in tables:
            table_name = list(table.values())[0]
            print(f"  - {table_name}")
        
        # 4. 检查invoice表结构
        print("\n🔍 检查invoice表结构...")
        try:
            cursor.execute("DESCRIBE invoice")
            invoice_fields = cursor.fetchall()
            print(f"📋 invoice表字段 ({len(invoice_fields)}个):")
            for field in invoice_fields:
                print(f"  - {field['Field']}: {field['Type']} {'NULL' if field['Null'] == 'YES' else 'NOT NULL'} {field['Key'] or ''}")
            
            # 检查数据
            cursor.execute("SELECT COUNT(*) as count FROM invoice")
            invoice_count = cursor.fetchone()['count']
            print(f"📊 invoice表记录数: {invoice_count}")
            
            if invoice_count > 0:
                cursor.execute("SELECT * FROM invoice LIMIT 1")
                sample = cursor.fetchone()
                print(f"📝 示例记录: {sample}")
        except Exception as e:
            print(f"⚠️ 检查invoice表失败: {e}")
        
        # 5. 检查voucher_main表结构
        print("\n🔍 检查voucher_main表结构...")
        try:
            cursor.execute("DESCRIBE voucher_main")
            voucher_fields = cursor.fetchall()
            print(f"📋 voucher_main表字段 ({len(voucher_fields)}个):")
            for field in voucher_fields:
                print(f"  - {field['Field']}: {field['Type']} {'NULL' if field['Null'] == 'YES' else 'NOT NULL'} {field['Key'] or ''}")
            
            # 检查数据
            cursor.execute("SELECT COUNT(*) as count FROM voucher_main")
            voucher_count = cursor.fetchone()['count']
            print(f"📊 voucher_main表记录数: {voucher_count}")
            
            if voucher_count > 0:
                cursor.execute("SELECT * FROM voucher_main LIMIT 1")
                sample = cursor.fetchone()
                print(f"📝 示例记录: {sample}")
        except Exception as e:
            print(f"⚠️ 检查voucher_main表失败: {e}")
        
        # 6. 检查ocr_config表
        print("\n🔍 检查ocr_config表结构...")
        try:
            cursor.execute("DESCRIBE ocr_config")
            ocr_fields = cursor.fetchall()
            print(f"📋 ocr_config表字段 ({len(ocr_fields)}个):")
            for field in ocr_fields:
                print(f"  - {field['Field']}: {field['Type']} {'NULL' if field['Null'] == 'YES' else 'NOT NULL'} {field['Key'] or ''}")
            
            # 检查数据
            cursor.execute("SELECT COUNT(*) as count FROM ocr_config")
            ocr_count = cursor.fetchone()['count']
            print(f"📊 ocr_config表记录数: {ocr_count}")
        except Exception as e:
            print(f"⚠️ 检查ocr_config表失败: {e}")
        
        print("\n✅ 数据库测试完成！")
        
    except pymysql.OperationalError as e:
        print(f"❌ MySQL连接失败: {e}")
        print("请检查:")
        print("1. MySQL服务是否运行 (net start mysql)")
        print("2. 数据库配置是否正确 (host, port, user, password, db)")
        print("3. 数据库是否存在 (CREATE DATABASE finance_db;)")
        return False
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        return False
    finally:
        if conn:
            conn.close()
    
    return True

def create_test_invoice():
    """创建测试发票"""
    MYSQL_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "123456",
        "db": "finance_db",
        "charset": "utf8mb4",
        "autocommit": True,
        "cursorclass": pymysql.cursors.DictCursor
    }
    
    conn = None
    try:
        conn = pymysql.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()
        
        # 创建invoice表（如果不存在）
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS invoice (
            id INT AUTO_INCREMENT PRIMARY KEY,
            invoice_code VARCHAR(50),
            invoice_number VARCHAR(50) NOT NULL UNIQUE,
            invoice_type VARCHAR(50),
            invoice_date DATE,
            seller_name VARCHAR(100),
            buyer_name VARCHAR(100),
            amount DECIMAL(10,2),
            total_amount DECIMAL(10,2),
            tax_amount DECIMAL(10,2),
            total_with_tax DECIMAL(10,2),
            is_used INT DEFAULT 0,
            voucher_no INT,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        cursor.execute(create_table_sql)
        
        # 插入测试发票
        import datetime
        now = datetime.datetime.now()
        invoice_number = f"TEST{now.strftime('%Y%m%d%H%M%S')}"
        
        insert_sql = """
        INSERT INTO invoice (
            invoice_code, invoice_number, invoice_type, invoice_date,
            seller_name, buyer_name, total_amount, tax_amount, total_with_tax
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            invoice_type=%s, invoice_date=%s, seller_name=%s, buyer_name=%s,
            total_amount=%s, tax_amount=%s, total_with_tax=%s
        """
        params = (
            "1100112233", invoice_number, "增值税专用发票",
            now.strftime("%Y-%m-%d"), "测试销售方", "测试购买方",
            1000.00, 130.00, 1130.00,
            "增值税专用发票", now.strftime("%Y-%m-%d"), "测试销售方", "测试购买方",
            1000.00, 130.00, 1130.00
        )
        
        cursor.execute(insert_sql, params)
        conn.commit()
        
        print(f"✅ 测试发票创建成功！发票号: {invoice_number}")
        return True
        
    except Exception as e:
        print(f"❌ 创建测试发票失败: {e}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("数据库测试工具")
    print("=" * 60)
    
    # 测试数据库连接
    if test_database():
        print("\n" + "=" * 60)
        print("是否创建测试发票？ (y/n): ", end="")
        choice = input().strip().lower()
        
        if choice == 'y':
            if create_test_invoice():
                print("✅ 测试发票创建完成！")
                print("现在可以运行 main.py 测试凭证生成功能。")
            else:
                print("❌ 测试发票创建失败")
        else:
            print("跳过创建测试发票")
    else:
        print("❌ 数据库测试失败，请先解决数据库连接问题")
    
    print("\n测试完成！")

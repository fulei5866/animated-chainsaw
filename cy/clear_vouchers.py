#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清除系统中所有凭证数据的脚本
用于测试前清理环境
"""

import sqlite3
import pymysql
import os
from datetime import datetime

def clear_sqlite_vouchers():
    """清除SQLite数据库中的凭证数据"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ SQLite数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 获取清除前的记录数
        cursor.execute("SELECT COUNT(*) FROM voucher_main")
        main_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM voucher_detail")
        detail_count = cursor.fetchone()[0]
        
        print(f"📊 清除前数据统计:")
        print(f"  voucher_main表: {main_count} 条记录")
        print(f"  voucher_detail表: {detail_count} 条记录")
        
        if main_count == 0 and detail_count == 0:
            print("✅ 数据库中已无凭证数据，无需清除")
            conn.close()
            return True
        
        # 开始清除
        print("🧹 开始清除凭证数据...")
        
        # 先清除voucher_detail表（外键约束）
        cursor.execute("DELETE FROM voucher_detail")
        detail_deleted = cursor.rowcount
        
        # 再清除voucher_main表
        cursor.execute("DELETE FROM voucher_main")
        main_deleted = cursor.rowcount
        
        # 提交事务
        conn.commit()
        
        print(f"✅ 清除完成:")
        print(f"  已删除 voucher_main表: {main_deleted} 条记录")
        print(f"  已删除 voucher_detail表: {detail_deleted} 条记录")
        
        # 重置自增ID（可选）
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('voucher_main', 'voucher_detail')")
        conn.commit()
        print("✅ 已重置自增ID")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"❌ SQLite数据库操作失败: {e}")
        return False

def clear_mysql_invoice_vouchers():
    """清除MySQL数据库中发票的凭证关联"""
    try:
        # MySQL配置（与ocr_invoice.py保持一致）
        mysql_config = {
            "host": "localhost",
            "port": 3306,
            "user": "root",
            "password": "123456",
            "db": "finance_db",
            "charset": "utf8mb4",
            "autocommit": True,
            "cursorclass": pymysql.cursors.DictCursor
        }
        
        conn = pymysql.connect(**mysql_config)
        cursor = conn.cursor()
        
        # 获取清除前的数据
        cursor.execute("SELECT COUNT(*) as count FROM invoice WHERE is_used = 1 OR voucher_no IS NOT NULL")
        result = cursor.fetchone()
        used_count = result['count'] if result else 0
        
        print(f"📊 MySQL发票数据统计:")
        print(f"  已使用的发票: {used_count} 条记录")
        
        if used_count == 0:
            print("✅ MySQL中已无关联凭证的发票，无需清除")
            conn.close()
            return True
        
        # 清除发票的凭证关联
        print("🧹 开始清除发票凭证关联...")
        
        # 重置is_used和voucher_no字段
        cursor.execute("UPDATE invoice SET is_used = 0, voucher_no = NULL WHERE is_used = 1 OR voucher_no IS NOT NULL")
        updated_count = cursor.rowcount
        
        conn.commit()
        
        print(f"✅ 清除完成:")
        print(f"  已重置 {updated_count} 张发票的状态")
        
        conn.close()
        return True
        
    except pymysql.Error as e:
        print(f"❌ MySQL数据库操作失败: {e}")
        return False
    except Exception as e:
        print(f"❌ MySQL连接失败: {e}")
        print("⚠️  请确保MySQL服务正在运行，且配置正确")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("          凭证数据清除工具")
    print("=" * 60)
    print(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 确认操作
    confirm = input("⚠️  警告：此操作将清除所有凭证数据，且不可恢复！\n是否继续？(y/N): ")
    if confirm.lower() != 'y':
        print("❌ 操作已取消")
        return
    
    print()
    
    # 清除SQLite凭证数据
    print("1. 清除SQLite凭证数据...")
    if clear_sqlite_vouchers():
        print("✅ SQLite凭证数据清除成功")
    else:
        print("❌ SQLite凭证数据清除失败")
    
    print()
    
    # 清除MySQL发票凭证关联
    print("2. 清除MySQL发票凭证关联...")
    if clear_mysql_invoice_vouchers():
        print("✅ MySQL发票凭证关联清除成功")
    else:
        print("⚠️  MySQL发票凭证关联清除失败或跳过")
    
    print()
    print("=" * 60)
    print("✅ 凭证数据清除完成！")
    print("=" * 60)
    print()
    print("使用说明:")
    print("1. 现在可以重新导入凭证进行测试")
    print("2. OCR系统生成凭证时，会进行借贷平衡检查")
    print("3. 凭证查询功能现在可以显示完整的凭证明细")

if __name__ == "__main__":
    main()

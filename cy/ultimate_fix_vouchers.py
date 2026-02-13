#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终极修复脚本：清除所有凭证数据并重新创建表结构
"""

import sqlite3
import os
import sys

def ultimate_fix_vouchers():
    """终极修复：清除所有凭证数据并重新创建表结构"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    print("⚠️  警告：此操作将清除所有凭证数据，且不可恢复！")
    print("是否继续？(输入 'YES' 确认): ")
    confirm = input()
    
    if confirm != "YES":
        print("❌ 操作已取消")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("开始终极修复...")
    print("=" * 60)
    
    try:
        # 1. 备份当前数据（可选）
        print("1. 备份当前数据统计:")
        cursor.execute("SELECT COUNT(*) FROM voucher_main")
        main_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM voucher_detail")
        detail_count = cursor.fetchone()[0]
        print(f"  凭证主表: {main_count} 条记录")
        print(f"  凭证明细: {detail_count} 条记录")
        
        # 2. 删除所有凭证数据
        print("2. 删除所有凭证数据...")
        cursor.execute("DELETE FROM voucher_detail")
        detail_deleted = cursor.rowcount
        cursor.execute("DELETE FROM voucher_main")
        main_deleted = cursor.rowcount
        print(f"  已删除凭证明细: {detail_deleted} 条")
        print(f"  已删除凭证主表: {main_deleted} 条")
        
        # 3. 重置自增序列
        print("3. 重置自增序列...")
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('voucher_main', 'voucher_detail')")
        print("  自增序列已重置")
        
        # 4. 重新创建表结构（确保正确）
        print("4. 重新创建表结构...")
        
        # 删除旧表（如果存在）
        cursor.execute("DROP TABLE IF EXISTS voucher_detail")
        cursor.execute("DROP TABLE IF EXISTS voucher_main")
        
        # 重新创建表（使用正确的结构）
        # voucher_main表
        cursor.execute("""
            CREATE TABLE voucher_main (
                voucher_no INTEGER PRIMARY KEY,
                voucher_date TEXT NOT NULL,
                maker TEXT NOT NULL,
                status INTEGER DEFAULT 1,
                attachment_count INTEGER DEFAULT 0,
                audit_status INTEGER DEFAULT 0,
                auditor TEXT,
                audit_time TEXT,
                audit_comment TEXT,
                is_canceled INTEGER DEFAULT 0,
                cancel_operator TEXT,
                cancel_time TEXT,
                summary TEXT
            )
        """)
        
        # voucher_detail表（确保id是主键且自增）
        cursor.execute("""
            CREATE TABLE voucher_detail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                voucher_no INTEGER NOT NULL,
                subject_code VARCHAR(10) NOT NULL,
                summary TEXT,
                debit REAL DEFAULT 0.0,
                credit REAL DEFAULT 0.0,
                FOREIGN KEY (voucher_no) REFERENCES voucher_main(voucher_no) ON DELETE CASCADE
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX idx_voucher_detail_voucher_no ON voucher_detail(voucher_no)")
        cursor.execute("CREATE INDEX idx_voucher_detail_subject_code ON voucher_detail(subject_code)")
        
        print("  表结构已重新创建")
        
        # 5. 验证表结构
        print("5. 验证表结构...")
        
        # 检查voucher_detail表的主键
        cursor.execute("PRAGMA table_info(voucher_detail)")
        columns = cursor.fetchall()
        
        id_is_primary = False
        for col in columns:
            col_id, col_name, col_type, not_null, default_val, pk = col
            if col_name == 'id' and pk == 1:
                id_is_primary = True
                print(f"  ✅ id字段是主键: {col_name} ({col_type}) PRIMARY KEY")
        
        if not id_is_primary:
            print("  ❌ id字段不是主键，表结构创建失败")
            conn.rollback()
            return False
        
        # 6. 插入测试数据（可选）
        print("6. 插入测试数据...")
        
        # 插入一个测试凭证
        test_voucher_no = 999
        cursor.execute("""
            INSERT INTO voucher_main (voucher_no, voucher_date, maker, summary)
            VALUES (?, ?, ?, ?)
        """, (test_voucher_no, "2024-01-01", "系统测试", "测试凭证"))
        
        # 插入测试分录（确保id自增工作）
        test_details = [
            (test_voucher_no, "1001", "测试借方", 1000.00, 0.00),
            (test_voucher_no, "2001", "测试贷方", 0.00, 1000.00)
        ]
        
        for voucher_no, subject_code, summary, debit, credit in test_details:
            cursor.execute("""
                INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit)
                VALUES (?, ?, ?, ?, ?)
            """, (voucher_no, subject_code, summary, debit, credit))
        
        # 验证测试数据
        cursor.execute("SELECT COUNT(*) FROM voucher_detail WHERE voucher_no = ?", (test_voucher_no,))
        test_detail_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT id FROM voucher_detail WHERE voucher_no = ? ORDER BY id", (test_voucher_no,))
        test_ids = [row[0] for row in cursor.fetchall()]
        
        if len(set(test_ids)) == len(test_ids):
            print(f"  ✅ 测试数据插入成功: {test_detail_count}条分录, ID唯一")
        else:
            print(f"  ❌ 测试数据ID不唯一")
            conn.rollback()
            return False
        
        # 7. 提交事务
        conn.commit()
        print("✅ 终极修复完成")
        
        # 8. 清理测试数据
        print("7. 清理测试数据...")
        cursor.execute("DELETE FROM voucher_detail WHERE voucher_no = ?", (test_voucher_no,))
        cursor.execute("DELETE FROM voucher_main WHERE voucher_no = ?", (test_voucher_no,))
        conn.commit()
        print("  测试数据已清理")
        
        print()
        print("=" * 60)
        print("修复总结:")
        print("1. 所有凭证数据已清除")
        print("2. 表结构已重新创建（确保id是主键且自增）")
        print("3. 自增序列已重置")
        print("4. 测试验证通过")
        print()
        print("下一步:")
        print("1. 重启财务系统")
        print("2. 重新导入正确的凭证数据")
        print("3. 测试查看凭证详情功能")
        print("=" * 60)
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 修复过程中发生错误: {e}")
        conn.rollback()
        conn.close()
        return False

if __name__ == "__main__":
    print("终极修复脚本：清除所有凭证数据并重新创建表结构")
    print("=" * 60)
    result = ultimate_fix_vouchers()
    if result:
        print("修复成功")
    else:
        print("修复失败")
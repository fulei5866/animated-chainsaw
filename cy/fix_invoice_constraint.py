#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复invoice表中invoice_number字段的NOT NULL约束
"""

import sqlite3
import os
import sys

def fix_invoice_number_constraint():
    """修复invoice_number字段的NOT NULL约束"""
    db_path = 'cy_finance.db'
    
    # 检查数据库文件是否存在
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件 {db_path} 不存在")
        return False
    
    conn = None
    try:
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. 检查invoice表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoice'")
        if not cursor.fetchone():
            print("❌ invoice表不存在")
            return False
        
        print("✅ invoice表存在")
        
        # 2. 检查当前表结构
        cursor.execute('PRAGMA table_info(invoice)')
        columns = cursor.fetchall()
        
        print("\n📋 当前invoice表结构:")
        print("-" * 60)
        print(f"{'字段名':<20} {'类型':<15} {'非空':<8} {'主键':<8}")
        print("-" * 60)
        
        invoice_number_info = None
        for col in columns:
            col_id, name, type_, notnull, default_value, pk = col
            notnull_str = "是" if notnull else "否"
            pk_str = "是" if pk else "否"
            print(f"{name:<20} {type_:<15} {notnull_str:<8} {pk_str:<8}")
            
            if name == 'invoice_number':
                invoice_number_info = {
                    'type': type_,
                    'notnull': bool(notnull),
                    'default': default_value,
                    'pk': bool(pk)
                }
        
        print("-" * 60)
        
        # 3. 检查invoice_number字段是否有NULL值
        cursor.execute("SELECT COUNT(*) FROM invoice WHERE invoice_number IS NULL")
        null_count = cursor.fetchone()[0]
        
        if null_count > 0:
            print(f"\n⚠️ 发现 {null_count} 条记录的invoice_number为NULL")
            print("  需要先处理NULL值才能添加NOT NULL约束")
            
            # 查看一些NULL记录
            cursor.execute("SELECT id, invoice_date, seller_name FROM invoice WHERE invoice_number IS NULL LIMIT 5")
            null_records = cursor.fetchall()
            
            if null_records:
                print("  前5条NULL记录:")
                for record in null_records:
                    print(f"    ID: {record[0]}, 日期: {record[1]}, 销售方: {record[2]}")
            
            # 询问用户如何处理
            print("\n请选择处理NULL值的方式:")
            print("  1. 将NULL值设置为空字符串 ''")
            print("  2. 根据规则生成发票号码（例如: AUTO_ + ID）")
            print("  3. 删除包含NULL值的记录")
            print("  4. 取消操作")
            
            # 这里简化处理：设置为空字符串
            choice = 1  # 默认选择1
            
            if choice == 1:
                print("  将NULL值设置为空字符串...")
                cursor.execute("UPDATE invoice SET invoice_number = '' WHERE invoice_number IS NULL")
                print(f"  已更新 {cursor.rowcount} 条记录")
            elif choice == 2:
                print("  根据规则生成发票号码...")
                cursor.execute("UPDATE invoice SET invoice_number = 'AUTO_' || id WHERE invoice_number IS NULL")
                print(f"  已更新 {cursor.rowcount} 条记录")
            elif choice == 3:
                print("  删除包含NULL值的记录...")
                cursor.execute("DELETE FROM invoice WHERE invoice_number IS NULL")
                print(f"  已删除 {cursor.rowcount} 条记录")
            else:
                print("  操作取消")
                return False
        
        # 4. 检查当前约束
        if invoice_number_info and invoice_number_info['notnull']:
            print("\n✅ invoice_number字段已经具有NOT NULL约束")
            return True
        
        print("\n🔧 开始修复invoice_number字段的NOT NULL约束...")
        
        # 5. 获取表的完整定义（包括索引、触发器等）
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='invoice'")
        table_sql = cursor.fetchone()[0]
        print(f"  原始表定义:\n  {table_sql}")
        
        # 6. 创建新表（修复约束）
        # 修改表定义，确保invoice_number有NOT NULL UNIQUE约束
        new_table_sql = table_sql.replace(
            '"invoice_number" TEXT',
            '"invoice_number" TEXT NOT NULL UNIQUE'
        )
        
        # 如果替换失败，尝试其他方式
        if new_table_sql == table_sql:
            # 尝试其他可能的格式
            new_table_sql = table_sql.replace(
                'invoice_number TEXT',
                'invoice_number TEXT NOT NULL UNIQUE'
            )
        
        print(f"  新表定义:\n  {new_table_sql}")
        
        # 7. 创建临时表并复制数据
        print("  创建临时表...")
        cursor.execute("CREATE TABLE invoice_temp AS SELECT * FROM invoice")
        
        # 8. 删除原表
        print("  删除原表...")
        cursor.execute("DROP TABLE invoice")
        
        # 9. 创建新表（使用修复后的定义）
        print("  创建新表（带NOT NULL约束）...")
        cursor.execute(new_table_sql)
        
        # 10. 复制数据回新表
        print("  复制数据到新表...")
        
        # 获取所有字段名
        cursor.execute('PRAGMA table_info(invoice_temp)')
        temp_columns = cursor.fetchall()
        field_names = [col[1] for col in temp_columns]
        
        if field_names:
            fields_str = ', '.join(field_names)
            placeholders = ', '.join(['?' for _ in field_names])
            
            # 复制数据
            cursor.execute(f"SELECT {fields_str} FROM invoice_temp")
            rows = cursor.fetchall()
            
            for row in rows:
                cursor.execute(f"INSERT INTO invoice ({fields_str}) VALUES ({placeholders})", row)
            
            print(f"  已复制 {len(rows)} 条记录")
        
        # 11. 删除临时表
        print("  删除临时表...")
        cursor.execute("DROP TABLE invoice_temp")
        
        # 12. 重新创建索引（如果有）
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='index' AND tbl_name='invoice' AND sql IS NOT NULL")
        indexes = cursor.fetchall()
        
        for index_sql in indexes:
            try:
                cursor.execute(index_sql[0])
                print(f"  重新创建索引: {index_sql[0][:50]}...")
            except Exception as e:
                print(f"  创建索引失败: {e}")
        
        # 13. 验证修复结果
        cursor.execute('PRAGMA table_info(invoice)')
        columns_after = cursor.fetchall()
        
        for col in columns_after:
            if col[1] == 'invoice_number':
                notnull_after = bool(col[3])
                if notnull_after:
                    print("\n✅ 成功为invoice_number字段添加NOT NULL约束！")
                else:
                    print("\n❌ 添加NOT NULL约束失败")
                    return False
        
        # 提交更改
        conn.commit()
        print("✅ 所有更改已提交")
        
        return True
        
    except Exception as e:
        print(f"❌ 修复失败: {e}")
        import traceback
        traceback.print_exc()
        
        if conn:
            conn.rollback()
            print("⚠️ 已回滚所有更改")
        
        return False
    
    finally:
        if conn:
            conn.close()

def simple_fix():
    """简单修复：使用ALTER TABLE尝试添加约束（可能不适用于SQLite）"""
    db_path = 'cy_finance.db'
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件 {db_path} 不存在")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 首先处理NULL值
        cursor.execute("UPDATE invoice SET invoice_number = '' WHERE invoice_number IS NULL")
        null_updated = cursor.rowcount
        if null_updated > 0:
            print(f"  已处理 {null_updated} 条NULL记录")
        
        # 尝试直接修改约束（SQLite可能不支持）
        try:
            # SQLite不支持直接修改列约束，但可以尝试
            print("  尝试修改约束...")
            
            # 方法：创建新表并复制数据
            cursor.execute("CREATE TABLE invoice_new (id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_code TEXT, invoice_number TEXT NOT NULL UNIQUE, invoice_type TEXT, invoice_date TEXT, seller_name TEXT, buyer_name TEXT, amount REAL, total_amount REAL, tax_amount REAL, total_with_tax REAL, is_used INTEGER DEFAULT 0, voucher_no INTEGER, create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            
            # 复制数据
            cursor.execute("INSERT INTO invoice_new SELECT * FROM invoice")
            
            # 删除旧表，重命名新表
            cursor.execute("DROP TABLE invoice")
            cursor.execute("ALTER TABLE invoice_new RENAME TO invoice")
            
            conn.commit()
            print("✅ 简单修复成功！")
            return True
            
        except Exception as e:
            print(f"  简单修复失败: {e}")
            conn.rollback()
            return False
            
    except Exception as e:
        print(f"❌ 简单修复失败: {e}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("开始修复invoice_number字段的NOT NULL约束...")
    print("=" * 60)
    
    # 使用简单修复方法
    print("\n使用简单修复方法...")
    if simple_fix():
        print("\n✅ 修复完成！")
        sys.exit(0)
    else:
        print("\n❌ 简单修复失败，尝试完整修复...")
        if fix_invoice_number_constraint():
            print("\n✅ 修复完成！")
            sys.exit(0)
        else:
            print("\n❌ 所有修复方法都失败")
            sys.exit(1)
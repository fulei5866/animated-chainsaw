#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为多个数据库创建invoice表
"""

import sqlite3
import os
import sys

def create_invoice_table(db_path, db_name="数据库"):
    """在指定数据库中创建invoice表"""
    
    if not os.path.exists(db_path):
        print(f"⚠️ 数据库文件 {db_path} 不存在，正在创建...")
        # 创建空数据库文件
        open(db_path, 'a').close()
    
    conn = None
    try:
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print(f"\n📁 处理数据库: {db_name} ({db_path})")
        print("-" * 50)
        
        # 检查invoice表是否已存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoice'")
        if cursor.fetchone():
            print("✅ invoice表已存在，检查表结构...")
            
            # 检查表结构
            cursor.execute('PRAGMA table_info(invoice)')
            columns = cursor.fetchall()
            field_names = [col[1] for col in columns]
            
            # 检查是否包含invoice_number字段
            if 'invoice_number' in field_names:
                # 检查约束
                for col in columns:
                    if col[1] == 'invoice_number':
                        notnull = bool(col[3])
                        if notnull:
                            print("✅ invoice_number字段已具有NOT NULL约束")
                        else:
                            print("⚠️ invoice_number字段缺少NOT NULL约束，需要修复...")
                            # 这里可以调用修复函数
                            return False, "需要修复约束"
                        break
            else:
                print("❌ invoice表缺少invoice_number字段，需要修复...")
                return False, "缺少invoice_number字段"
                
            return True, "表已存在"
        
        # 创建invoice表
        print("🆕 创建invoice表...")
        cursor.execute("""
            CREATE TABLE invoice (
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
        
        # 创建索引（如果需要）
        try:
            cursor.execute("CREATE INDEX idx_invoice_number ON invoice (invoice_number)")
            print("✅ 创建invoice_number索引")
        except:
            print("⚠️ 创建索引失败（可能已存在）")
        
        # 提交更改
        conn.commit()
        print(f"✅ 在 {db_name} 中成功创建invoice表")
        
        # 验证表结构
        cursor.execute('PRAGMA table_info(invoice)')
        columns = cursor.fetchall()
        
        print("\n📋 新建表结构:")
        print(f"{'字段名':<20} {'类型':<15} {'非空':<8} {'主键':<8}")
        print("-" * 60)
        
        for col in columns:
            col_id, name, type_, notnull, default_value, pk = col
            notnull_str = "是" if notnull else "否"
            pk_str = "是" if pk else "否"
            print(f"{name:<20} {type_:<15} {notnull_str:<8} {pk_str:<8}")
        
        return True, "表创建成功"
        
    except sqlite3.Error as e:
        print(f"❌ 创建表失败: {e}")
        if conn:
            conn.rollback()
        return False, str(e)
    
    finally:
        if conn:
            conn.close()

def create_tables_for_all_databases():
    """为所有目标数据库创建invoice表"""
    databases = [
        ('invoice_management.db', '发票管理数据库'),
        ('ocr_management.db', 'OCR管理数据库'),
        # 也可以包含其他数据库
        # ('finance.db', '财务数据库'),
    ]
    
    results = []
    output_lines = []
    
    output_lines.append("为多个数据库创建invoice表")
    output_lines.append("=" * 60)
    
    for db_file, db_desc in databases:
        output_lines.append(f"\n处理: {db_desc} ({db_file})")
        
        success, message = create_invoice_table(db_file, db_desc)
        
        if success:
            output_lines.append(f"✅ 成功: {message}")
            results.append((db_file, db_desc, True, message))
        else:
            output_lines.append(f"❌ 失败: {message}")
            results.append((db_file, db_desc, False, message))
    
    output_lines.append("\n" + "=" * 60)
    
    # 总结
    success_count = sum(1 for r in results if r[2])
    total_count = len(results)
    
    output_lines.append(f"\n📊 执行结果: {success_count}/{total_count} 个数据库成功")
    
    if success_count == total_count:
        output_lines.append("✅ 所有数据库的invoice表创建/检查完成！")
    else:
        output_lines.append("⚠️ 部分数据库处理失败")
        for db_file, db_desc, success, message in results:
            if not success:
                output_lines.append(f"  - {db_desc}: {message}")
    
    # 将结果写入文件
    with open('create_tables_result.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    # 打印结果
    for line in output_lines:
        print(line)
    
    return results

def check_all_databases():
    """检查所有数据库的invoice表状态"""
    databases = [
        ('cy_finance.db', '主财务数据库'),
        ('invoice_management.db', '发票管理数据库'),
        ('ocr_management.db', 'OCR管理数据库'),
        ('finance.db', '财务数据库'),
    ]
    
    output_lines = []
    output_lines.append("数据库invoice表状态检查")
    output_lines.append("=" * 60)
    
    for db_file, db_desc in databases:
        if os.path.exists(db_file):
            try:
                conn = sqlite3.connect(db_file)
                cursor = conn.cursor()
                
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoice'")
                table_exists = cursor.fetchone()
                
                if table_exists:
                    cursor.execute('PRAGMA table_info(invoice)')
                    columns = cursor.fetchall()
                    field_names = [col[1] for col in columns]
                    
                    has_invoice_number = 'invoice_number' in field_names
                    invoice_number_notnull = False
                    
                    for col in columns:
                        if col[1] == 'invoice_number':
                            invoice_number_notnull = bool(col[3])
                            break
                    
                    status = "✅ 表存在"
                    if has_invoice_number:
                        if invoice_number_notnull:
                            status += ", ✅ 有invoice_number(NOT NULL)"
                        else:
                            status += ", ⚠️ 有invoice_number(无NOT NULL)"
                    else:
                        status += ", ❌ 无invoice_number"
                    
                    output_lines.append(f"{db_desc}: {status}")
                else:
                    output_lines.append(f"{db_desc}: ❌ 表不存在")
                
                conn.close()
            except Exception as e:
                output_lines.append(f"{db_desc}: ❌ 检查失败: {e}")
        else:
            output_lines.append(f"{db_desc}: ❌ 文件不存在")
    
    output_lines.append("=" * 60)
    
    with open('database_status_check.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    for line in output_lines:
        print(line)

if __name__ == "__main__":
    print("开始为多个数据库创建invoice表...")
    
    # 创建表
    results = create_tables_for_all_databases()
    
    print("\n" + "=" * 60)
    print("检查所有数据库状态...")
    print("=" * 60)
    
    # 检查状态
    check_all_databases()
    
    print("\n" + "=" * 60)
    
    # 判断是否成功
    success_count = sum(1 for r in results if r[2])
    if success_count == len(results):
        print("✅ 任务完成！")
        sys.exit(0)
    else:
        print("⚠️ 任务部分完成，请查看详细报告")
        sys.exit(1)
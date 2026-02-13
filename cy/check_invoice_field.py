#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查invoice表是否缺少invoice_number字段
支持检查多个数据库文件
"""

import sqlite3
import os
import sys

def check_database(db_path, db_name="数据库"):
    """检查指定数据库中的invoice表"""
    results = {
        'db_name': db_name,
        'db_path': db_path,
        'table_exists': False,
        'has_invoice_number': False,
        'field_details': None,
        'all_fields': [],
        'error': None
    }
    
    # 检查数据库文件是否存在
    if not os.path.exists(db_path):
        results['error'] = f"数据库文件 {db_path} 不存在"
        return results
    
    try:
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查invoice表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoice'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            results['error'] = "invoice表不存在"
            conn.close()
            return results
        
        results['table_exists'] = True
        
        # 获取表结构
        cursor.execute('PRAGMA table_info(invoice)')
        columns = cursor.fetchall()
        
        # 提取字段信息
        field_names = []
        for col in columns:
            col_id, name, type_, notnull, default_value, pk = col
            field_names.append(name)
            if name == 'invoice_number':
                results['has_invoice_number'] = True
                results['field_details'] = {
                    'name': name,
                    'type': type_,
                    'notnull': bool(notnull),
                    'default': default_value,
                    'pk': bool(pk)
                }
        
        results['all_fields'] = field_names
        conn.close()
        
    except Exception as e:
        results['error'] = f"检查失败: {e}"
    
    return results

def check_all_databases():
    """检查所有可能的数据库文件"""
    databases = [
        ('cy_finance.db', '主财务数据库'),
        ('finance.db', '财务数据库'),
        ('invoice_management.db', '发票管理数据库'),
        ('ocr_management.db', 'OCR管理数据库')
    ]
    
    all_results = []
    output_lines = []
    
    output_lines.append("发票表(invoice)字段检查报告")
    output_lines.append("=" * 80)
    output_lines.append(f"{'数据库':<25} {'表存在':<10} {'有invoice_number':<15} {'字段详情':<30}")
    output_lines.append("-" * 80)
    
    for db_file, db_desc in databases:
        if os.path.exists(db_file):
            results = check_database(db_file, db_desc)
            all_results.append(results)
            
            # 准备显示信息
            table_exists = "✅" if results['table_exists'] else "❌"
            has_field = "✅" if results['has_invoice_number'] else "❌"
            
            if results['error']:
                field_info = f"错误: {results['error'][:30]}..."
            elif results['has_invoice_number']:
                details = results['field_details']
                notnull_str = "NOT NULL" if details['notnull'] else "NULL"
                pk_str = "PK" if details['pk'] else ""
                field_info = f"{details['type']} {notnull_str} {pk_str}".strip()
            else:
                field_info = "字段缺失"
            
            db_display = f"{db_desc}({db_file})"
            output_lines.append(f"{db_display:<25} {table_exists:<10} {has_field:<15} {field_info:<30}")
            
            # 详细字段列表
            if results['table_exists'] and not results['error']:
                output_lines.append(f"  字段列表: {', '.join(results['all_fields'])}")
        else:
            db_display = f"{db_desc}({db_file})"
            output_lines.append(f"{db_display:<25} {'❌':<10} {'-':<15} {'文件不存在':<30}")
    
    output_lines.append("-" * 80)
    
    # 总结
    missing_invoice_number = []
    missing_table = []
    
    for result in all_results:
        if result.get('table_exists') and not result.get('has_invoice_number') and not result.get('error'):
            missing_invoice_number.append(f"{result['db_name']}({result['db_path']})")
        elif result.get('error') == "invoice表不存在":
            missing_table.append(f"{result['db_name']}({result['db_path']})")
    
    if missing_invoice_number:
        output_lines.append("\n❌ 以下数据库的invoice表缺少invoice_number字段:")
        for db in missing_invoice_number:
            output_lines.append(f"  - {db}")
        output_lines.append("\n建议解决方案:")
        output_lines.append("  1. 运行 init_db.py 自动添加缺失字段")
        output_lines.append("  2. 手动执行SQL: ALTER TABLE invoice ADD COLUMN invoice_number TEXT NOT NULL UNIQUE")
    elif missing_table:
        output_lines.append(f"\n⚠️ 以下数据库缺少invoice表:")
        for db in missing_table:
            output_lines.append(f"  - {db}")
    else:
        output_lines.append("\n✅ 所有数据库的invoice表都包含invoice_number字段")
    
    # 将结果写入文件
    with open('invoice_check_result.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    # 打印到控制台
    for line in output_lines:
        print(line)
    
    return all_results

if __name__ == "__main__":
    print("开始检查所有数据库的invoice表是否缺少invoice_number字段...")
    print("=" * 80)
    
    results = check_all_databases()
    
    print("=" * 80)
    print("检查完成！详细结果已保存到 invoice_check_result.txt")
    
    # 检查是否有缺失字段
    has_missing = any(
        r.get('table_exists') and not r.get('has_invoice_number') and not r.get('error') 
        for r in results if isinstance(r, dict)
    )
    
    if has_missing:
        print("❌ 发现invoice表缺少invoice_number字段")
        sys.exit(1)
    else:
        print("✅ 所有invoice表结构正常")
        sys.exit(0)
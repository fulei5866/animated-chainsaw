#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单检查voucher_detail表结构和ID重复问题
"""

import sqlite3
import os

def check_voucher_detail():
    """检查voucher_detail表"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("检查voucher_detail表结构:")
    
    # 获取表结构
    cursor.execute("PRAGMA table_info(voucher_detail)")
    columns = cursor.fetchall()
    
    print("列结构:")
    for col in columns:
        col_id, col_name, col_type, not_null, default_val, pk = col
        pk_str = "PRIMARY KEY" if pk else ""
        print(f"  {col_name:15s} {col_type:15s} {pk_str}")
    
    print()
    
    # 检查ID重复
    print("检查ID重复:")
    cursor.execute("""
        SELECT id, COUNT(*) as count 
        FROM voucher_detail 
        GROUP BY id 
        HAVING COUNT(*) > 1
        ORDER BY count DESC
    """)
    
    duplicate_ids = cursor.fetchall()
    
    if duplicate_ids:
        print(f"发现 {len(duplicate_ids)} 个重复的ID:")
        for dup_id, count in duplicate_ids:
            print(f"  ID {dup_id}: 重复 {count} 次")
    else:
        print("✅ 没有重复的ID")
    
    print()
    
    # 检查凭证11的详细情况
    print("凭证11的详细检查:")
    cursor.execute("SELECT id, subject_code, summary, debit, credit FROM voucher_detail WHERE voucher_no = 11 ORDER BY id")
    records = cursor.fetchall()
    
    print(f"凭证11有 {len(records)} 条记录:")
    
    # 按ID分组
    id_groups = {}
    for id_val, subject_code, summary, debit, credit in records:
        if id_val not in id_groups:
            id_groups[id_val] = []
        id_groups[id_val].append((subject_code, summary, debit, credit))
    
    for id_val, items in id_groups.items():
        print(f"  ID {id_val}: {len(items)} 条记录")
        for i, (subject_code, summary, debit, credit) in enumerate(items, 1):
            print(f"    记录{i}: 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
    
    print()
    
    # 检查所有凭证的ID问题
    print("所有凭证的ID问题统计:")
    cursor.execute("""
        SELECT voucher_no, COUNT(DISTINCT id) as distinct_ids, COUNT(*) as total_records
        FROM voucher_detail 
        GROUP BY voucher_no
        HAVING COUNT(DISTINCT id) != COUNT(*)
        ORDER BY voucher_no
    """)
    
    problem_vouchers = cursor.fetchall()
    
    if problem_vouchers:
        print(f"发现 {len(problem_vouchers)} 张凭证有ID重复问题:")
        for voucher_no, distinct_ids, total_records in problem_vouchers:
            duplicate_count = total_records - distinct_ids
            print(f"  凭证 {voucher_no}: 唯一ID数={distinct_ids}, 总记录数={total_records}, 重复记录数={duplicate_count}")
    else:
        print("✅ 所有凭证的ID都是唯一的")
    
    conn.close()

if __name__ == "__main__":
    check_voucher_detail()
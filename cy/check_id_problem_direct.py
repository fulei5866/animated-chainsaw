#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接检查数据库中的ID问题
"""

import sqlite3
import os

def check_id_problem():
    """检查数据库中的ID问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("直接检查数据库中的ID问题")
    print("=" * 60)
    
    # 1. 检查voucher_detail表结构
    print("1. voucher_detail表结构:")
    cursor.execute("PRAGMA table_info(voucher_detail)")
    columns = cursor.fetchall()
    
    for col in columns:
        col_id, col_name, col_type, not_null, default_val, pk = col
        if pk:
            print(f"  主键: {col_name} ({col_type})")
    
    print()
    
    # 2. 检查自增序列
    print("2. 自增序列状态:")
    cursor.execute("SELECT * FROM sqlite_sequence WHERE name='voucher_detail'")
    seq_row = cursor.fetchone()
    
    if seq_row:
        print(f"  voucher_detail序列: seq={seq_row[1]}")
    else:
        print("  voucher_detail序列: 不存在（可能是空的）")
    
    print()
    
    # 3. 直接查询凭证11的所有数据
    print("3. 凭证11的所有数据（原始查询）:")
    cursor.execute("SELECT id, voucher_no, subject_code, summary, debit, credit FROM voucher_detail WHERE voucher_no = 11 ORDER BY id")
    rows = cursor.fetchall()
    
    print(f"  共 {len(rows)} 行:")
    for i, row in enumerate(rows, 1):
        id_val, voucher_no, subject_code, summary, debit, credit = row
        print(f"  行{i}: id={id_val}, 凭证号={voucher_no}, 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
    
    print()
    
    # 4. 检查ID的最大值
    print("4. ID统计:")
    cursor.execute("SELECT MIN(id), MAX(id), COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
    min_id, max_id, distinct_ids, total_rows = cursor.fetchone()
    
    print(f"  最小ID: {min_id}")
    print(f"  最大ID: {max_id}")
    print(f"  唯一ID数: {distinct_ids}")
    print(f"  总行数: {total_rows}")
    print(f"  重复ID数: {total_rows - distinct_ids}")
    
    print()
    
    # 5. 检查所有重复的ID
    print("5. 所有重复的ID:")
    cursor.execute("""
        SELECT id, COUNT(*) as count 
        FROM voucher_detail 
        GROUP BY id 
        HAVING COUNT(*) > 1
        ORDER BY id
    """)
    
    duplicate_ids = cursor.fetchall()
    
    if duplicate_ids:
        print(f"  发现 {len(duplicate_ids)} 个重复的ID:")
        for dup_id, count in duplicate_ids:
            print(f"    ID {dup_id}: 重复 {count} 次")
            
            # 显示这个ID的所有记录
            cursor.execute("SELECT voucher_no, subject_code, summary, debit, credit FROM voucher_detail WHERE id = ?", (dup_id,))
            records = cursor.fetchall()
            
            for i, record in enumerate(records, 1):
                voucher_no, subject_code, summary, debit, credit = record
                print(f"      记录{i}: 凭证号={voucher_no}, 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
    else:
        print("  没有重复的ID")
    
    print()
    
    # 6. 尝试修复：删除重复记录，只保留每个ID的第一条
    print("6. 尝试修复方案:")
    print("   删除重复记录，为每个ID只保留第一条（按rowid）")
    
    # 先备份当前状态
    cursor.execute("SELECT COUNT(*) FROM voucher_detail")
    before_count = cursor.fetchone()[0]
    
    # 找出需要删除的重复记录
    cursor.execute("""
        SELECT id, MIN(rowid) as keep_rowid
        FROM voucher_detail 
        WHERE id IN (
            SELECT id 
            FROM voucher_detail 
            GROUP BY id 
            HAVING COUNT(*) > 1
        )
        GROUP BY id
    """)
    
    keep_records = cursor.fetchall()
    
    if keep_records:
        print(f"  发现 {len(keep_records)} 个ID需要修复")
        
        # 构建删除语句
        delete_sql = """
            DELETE FROM voucher_detail 
            WHERE id IN (
                SELECT id 
                FROM voucher_detail 
                GROUP BY id 
                HAVING COUNT(*) > 1
            )
            AND rowid NOT IN (
                SELECT MIN(rowid)
                FROM voucher_detail 
                GROUP BY id 
                HAVING COUNT(*) > 1
            )
        """
        
        cursor.execute(delete_sql)
        deleted_count = cursor.rowcount
        
        conn.commit()
        
        cursor.execute("SELECT COUNT(*) FROM voucher_detail")
        after_count = cursor.fetchone()[0]
        
        print(f"  删除 {deleted_count} 条重复记录")
        print(f"  修复前: {before_count} 条记录")
        print(f"  修复后: {after_count} 条记录")
        
        # 验证修复
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        new_distinct_ids, new_total_rows = cursor.fetchone()
        
        if new_distinct_ids == new_total_rows:
            print("  ✅ 修复成功：所有ID现在都是唯一的")
        else:
            print(f"  ❌ 修复失败：仍有 {new_total_rows - new_distinct_ids} 个重复ID")
    else:
        print("  没有需要修复的重复记录")
    
    conn.close()
    
    print()
    print("=" * 60)
    print("建议:")
    print("1. 如果修复成功，重新启动财务系统查看凭证详情")
    print("2. 如果问题仍然存在，可能需要清除所有数据并重新导入")
    print("3. 检查导入逻辑，确保不会插入重复的ID")

if __name__ == "__main__":
    check_id_problem()
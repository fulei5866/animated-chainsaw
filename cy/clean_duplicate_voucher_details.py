#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清理重复的凭证分录数据
基于凭证号、科目编码、摘要、借方、贷方去除重复分录
"""

import sqlite3
import os

def clean_duplicate_voucher_details():
    """清理重复的凭证分录数据"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("开始清理重复凭证分录数据...")
    
    try:
        # 1. 检查当前状态
        cursor.execute("SELECT COUNT(*) FROM voucher_detail")
        total_rows = cursor.fetchone()[0]
        print(f"清理前: {total_rows} 条记录")
        
        # 2. 创建临时表来存储需要保留的记录
        print("创建临时表...")
        cursor.execute("""
            CREATE TEMP TABLE keep_records AS
            SELECT MIN(id) as keep_id, voucher_no, subject_code, summary, debit, credit
            FROM voucher_detail 
            GROUP BY voucher_no, subject_code, summary, debit, credit
        """)
        
        # 3. 删除重复记录（保留每个组合的第一条）
        print("删除重复记录...")
        cursor.execute("""
            DELETE FROM voucher_detail 
            WHERE id NOT IN (SELECT keep_id FROM keep_records)
        """)
        
        deleted_count = cursor.rowcount
        
        # 4. 验证清理
        cursor.execute("SELECT COUNT(*) FROM voucher_detail")
        new_total_rows = cursor.fetchone()[0]
        
        # 5. 清理临时表
        cursor.execute("DROP TABLE keep_records")
        
        # 6. 提交事务
        conn.commit()
        
        print(f"删除 {deleted_count} 条重复记录")
        print(f"清理后: {new_total_rows} 条记录")
        
        # 7. 检查凭证11的清理结果
        print("\n检查凭证11的清理结果:")
        cursor.execute("""
            SELECT d.id, d.subject_code, s.subject_name, d.summary, d.debit, d.credit
            FROM voucher_detail d
            LEFT JOIN base_subject s ON d.subject_code = s.subject_code
            WHERE d.voucher_no = 11
            ORDER BY d.id
        """)
        
        rows = cursor.fetchall()
        print(f"凭证11现有 {len(rows)} 行分录:")
        for i, (id_val, subject_code, subject_name, summary, debit, credit) in enumerate(rows, 1):
            subject_name = subject_name if subject_name else "未知"
            print(f"  行{i}: id={id_val}, 科目={subject_code}({subject_name}), 摘要={summary}, 借={debit}, 贷={credit}")
        
        # 检查借贷平衡
        cursor.execute("SELECT SUM(debit), SUM(credit) FROM voucher_detail WHERE voucher_no = 11")
        sum_row = cursor.fetchone()
        if sum_row:
            debit_total = float(sum_row[0]) if sum_row[0] else 0.0
            credit_total = float(sum_row[1]) if sum_row[1] else 0.0
            print(f"  借方合计: {debit_total:.2f}, 贷方合计: {credit_total:.2f}")
            if abs(debit_total - credit_total) < 0.01:
                print("  ✅ 借贷平衡")
            else:
                print(f"  ⚠️  借贷不平衡，差额: {abs(debit_total - credit_total):.2f}")
        
        conn.close()
        
        if deleted_count > 0:
            print(f"\n✅ 成功清理 {deleted_count} 条重复分录")
            # 运行auto_fix_id_duplicates.py修复ID序列
            print("建议运行 auto_fix_id_duplicates.py 修复ID序列")
            return True
        else:
            print("\n✅ 没有发现重复分录")
            return True
            
    except Exception as e:
        print(f"❌ 清理过程中发生错误: {e}")
        conn.rollback()
        conn.close()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("清理重复凭证分录数据")
    print("=" * 60)
    
    result = clean_duplicate_voucher_details()
    
    if result:
        print("\n" + "=" * 60)
        print("清理完成！")
        print("=" * 60)
    else:
        print("\n清理失败")
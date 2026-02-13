#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合修复脚本：修复数据库中的ID重复问题
结合clean_duplicate_voucher_details.py和auto_fix_id_duplicates.py的功能
"""

import sqlite3
import os

def repair_id_duplicates():
    """修复数据库中的ID重复问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("开始修复数据库中的ID重复问题...")
    print("=" * 60)
    
    try:
        # 1. 检查当前状态
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        distinct_ids, total_rows = cursor.fetchone()
        
        print(f"修复前状态:")
        print(f"  唯一ID数: {distinct_ids}")
        print(f"  总记录数: {total_rows}")
        print(f"  重复ID数: {total_rows - distinct_ids}")
        
        if distinct_ids == total_rows:
            print("✅ 没有ID重复问题，无需修复")
            conn.close()
            return True
        
        # 2. 第一步：清理基于内容的重复（凭证号、科目、摘要、借方、贷方）
        print("\n第一步：清理基于内容的重复记录...")
        
        # 创建临时表来存储需要保留的记录
        cursor.execute("""
            CREATE TEMP TABLE keep_content_records AS
            SELECT MIN(id) as keep_id, voucher_no, subject_code, summary, debit, credit
            FROM voucher_detail 
            GROUP BY voucher_no, subject_code, summary, debit, credit
        """)
        
        # 删除内容重复的记录
        cursor.execute("""
            DELETE FROM voucher_detail 
            WHERE id NOT IN (SELECT keep_id FROM keep_content_records)
        """)
        
        content_deleted = cursor.rowcount
        cursor.execute("DROP TABLE keep_content_records")
        
        print(f"  删除 {content_deleted} 条内容重复的记录")
        
        # 3. 第二步：修复ID重复（相同的ID值）
        print("\n第二步：修复ID重复记录...")
        
        # 创建临时表来存储需要保留的记录（每个ID保留第一条）
        cursor.execute("""
            CREATE TEMP TABLE keep_id_records AS
            SELECT MIN(rowid) as keep_rowid, id
            FROM voucher_detail 
            GROUP BY id
        """)
        
        # 删除ID重复的记录
        cursor.execute("""
            DELETE FROM voucher_detail 
            WHERE rowid NOT IN (SELECT keep_rowid FROM keep_id_records)
        """)
        
        id_deleted = cursor.rowcount
        cursor.execute("DROP TABLE keep_id_records")
        
        print(f"  删除 {id_deleted} 条ID重复的记录")
        
        # 4. 提交事务
        conn.commit()
        
        # 5. 检查修复后状态
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        new_distinct_ids, new_total_rows = cursor.fetchone()
        
        print(f"\n修复后状态:")
        print(f"  唯一ID数: {new_distinct_ids}")
        print(f"  总记录数: {new_total_rows}")
        
        # 6. 重置自增序列
        cursor.execute("SELECT MAX(id) FROM voucher_detail")
        max_id = cursor.fetchone()[0]
        
        if max_id:
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='voucher_detail'")
            cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('voucher_detail', ?)", (max_id,))
            conn.commit()
            print(f"  自增序列重置为: {max_id}")
        
        # 7. 验证修复结果
        print("\n验证修复结果:")
        
        if new_distinct_ids == new_total_rows:
            print("  ✅ ID重复问题修复成功")
            
            # 检查凭证11作为示例
            print("\n检查凭证11作为示例:")
            cursor.execute("""
                SELECT d.id, d.subject_code, s.subject_name, d.summary, d.debit, d.credit
                FROM voucher_detail d
                LEFT JOIN base_subject s ON d.subject_code = s.subject_code
                WHERE d.voucher_no = 11
                ORDER BY d.id
            """)
            
            rows = cursor.fetchall()
            print(f"  凭证11现有 {len(rows)} 行分录:")
            
            total_debit = 0.0
            total_credit = 0.0
            
            for i, (id_val, subject_code, subject_name, summary, debit, credit) in enumerate(rows, 1):
                debit_val = float(debit) if debit else 0.0
                credit_val = float(credit) if credit else 0.0
                total_debit += debit_val
                total_credit += credit_val
                
                subject_display = f"{subject_code} - {subject_name}" if subject_name else subject_code
                print(f"    行{i}: id={id_val}, 科目={subject_display}, 摘要={summary}, 借={debit_val:.2f}, 贷={credit_val:.2f}")
            
            print(f"  借方合计: {total_debit:.2f}, 贷方合计: {total_credit:.2f}")
            
            if abs(total_debit - total_credit) < 0.01:
                print("  ✅ 借贷平衡")
            else:
                print(f"  ⚠️  借贷不平衡，差额: {abs(total_debit - total_credit):.2f}")
            
            success = True
        else:
            print(f"  ❌ 修复失败：仍有 {new_total_rows - new_distinct_ids} 个重复ID")
            success = False
        
        conn.close()
        
        print("\n" + "=" * 60)
        if success:
            print("✅ 修复完成！")
            print("建议重启财务系统以使更改生效。")
        else:
            print("❌ 修复失败")
            print("建议运行 ultimate_fix_vouchers.py 或清除所有数据后重新导入。")
        
        print("=" * 60)
        
        return success
        
    except Exception as e:
        print(f"❌ 修复过程中发生错误: {e}")
        conn.rollback()
        conn.close()
        return False

if __name__ == "__main__":
    repair_id_duplicates()
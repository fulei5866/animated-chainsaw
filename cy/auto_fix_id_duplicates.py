#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动修复ID重复问题 - 无需用户交互
"""

import sqlite3
import os

def auto_fix_id_duplicates():
    """自动修复ID重复问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("开始自动修复ID重复问题...")
    
    try:
        # 1. 检查当前状态
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        distinct_ids, total_rows = cursor.fetchone()
        
        print(f"修复前: {distinct_ids}个唯一ID, {total_rows}条记录")
        
        if distinct_ids == total_rows:
            print("✅ 没有ID重复问题，无需修复")
            conn.close()
            return True
        
        duplicate_count = total_rows - distinct_ids
        print(f"发现 {duplicate_count} 个重复ID需要修复")
        
        # 2. 创建临时表来存储需要保留的记录
        print("创建临时表...")
        cursor.execute("""
            CREATE TEMP TABLE keep_records AS
            SELECT MIN(rowid) as keep_rowid, id
            FROM voucher_detail 
            GROUP BY id
        """)
        
        # 3. 删除重复记录（保留每个ID的第一条）
        print("删除重复记录...")
        cursor.execute("""
            DELETE FROM voucher_detail 
            WHERE rowid NOT IN (SELECT keep_rowid FROM keep_records)
        """)
        
        deleted_count = cursor.rowcount
        
        # 4. 验证修复
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        new_distinct_ids, new_total_rows = cursor.fetchone()
        
        # 5. 清理临时表
        cursor.execute("DROP TABLE keep_records")
        
        # 6. 提交事务
        conn.commit()
        
        print(f"删除 {deleted_count} 条重复记录")
        print(f"修复后: {new_distinct_ids}个唯一ID, {new_total_rows}条记录")
        
        if new_distinct_ids == new_total_rows:
            print("✅ ID重复问题修复成功")
            
            # 7. 重置自增序列（如果需要）
            print("重置自增序列...")
            cursor.execute("SELECT MAX(id) FROM voucher_detail")
            max_id = cursor.fetchone()[0]
            
            if max_id:
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='voucher_detail'")
                cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('voucher_detail', ?)", (max_id,))
                conn.commit()
                print(f"自增序列重置为: {max_id}")
            
            # 8. 检查凭证11的修复结果
            print("\n检查凭证11的修复结果:")
            cursor.execute("SELECT id, subject_code, summary, debit, credit FROM voucher_detail WHERE voucher_no = 11 ORDER BY id")
            rows = cursor.fetchall()
            
            print(f"凭证11现有 {len(rows)} 行分录:")
            for i, (id_val, subject_code, summary, debit, credit) in enumerate(rows, 1):
                print(f"  行{i}: id={id_val}, 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
            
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
            return True
        else:
            print(f"❌ 修复失败：仍有 {new_total_rows - new_distinct_ids} 个重复ID")
            conn.rollback()
            conn.close()
            return False
            
    except Exception as e:
        print(f"❌ 修复过程中发生错误: {e}")
        conn.rollback()
        conn.close()
        return False

def check_display_issue():
    """检查可能的显示问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n检查可能的显示问题:")
    
    # 模拟get_voucher_detail查询
    voucher_no = 11
    cursor.execute("""
        SELECT d.id, d.subject_code, s.subject_name, d.summary, d.debit, d.credit
        FROM voucher_detail d
        LEFT JOIN base_subject s ON d.subject_code = s.subject_code
        WHERE d.voucher_no = ?
        ORDER BY d.id
    """, (voucher_no,))
    
    rows = cursor.fetchall()
    
    print(f"凭证{voucher_no}的get_voucher_detail查询返回 {len(rows)} 行")
    
    # 检查是否有内容重复（忽略ID）
    content_dict = {}
    duplicate_content = []
    
    for id_val, subject_code, subject_name, summary, debit, credit in rows:
        content_key = (subject_code, summary, debit, credit)
        if content_key in content_dict:
            duplicate_content.append((id_val, content_key))
        else:
            content_dict[content_key] = id_val
    
    if duplicate_content:
        print(f"⚠️  发现 {len(duplicate_content)} 处内容重复（忽略ID）:")
        for id_val, (subject_code, summary, debit, credit) in duplicate_content:
            print(f"  ID {id_val}: 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
    else:
        print("✅ 没有内容重复")
    
    conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("自动修复ID重复问题")
    print("=" * 60)
    
    # 自动修复
    result = auto_fix_id_duplicates()
    
    if result:
        # 检查显示问题
        check_display_issue()
        
        print("\n" + "=" * 60)
        print("修复完成！")
        print("请执行以下操作:")
        print("1. 重启财务系统")
        print("2. 重新测试查看凭证详情功能")
        print("3. 如果问题仍然存在，请检查:")
        print("   - 程序是否有缓存")
        print("   - 是否重启了计算机")
        print("   - 是否有其他程序在访问数据库")
        print("=" * 60)
    else:
        print("\n修复失败，建议:")
        print("1. 备份数据库")
        print("2. 运行 clear_vouchers.py 清除所有数据")
        print("3. 重新导入正确的数据")
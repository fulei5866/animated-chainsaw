#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整的修复和检查脚本
修复数据库ID重复问题，并验证修复结果
"""

import sqlite3
import os
import sys

def repair_and_check():
    """修复数据库ID重复问题并验证结果"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    # 重定向输出到文件和控制台
    original_stdout = sys.stdout
    output_file = open('repair_check_output.txt', 'w', encoding='utf-8')
    
    class DualOutput:
        def __init__(self, *files):
            self.files = files
        
        def write(self, obj):
            for f in self.files:
                f.write(obj)
        
        def flush(self):
            for f in self.files:
                f.flush()
    
    sys.stdout = DualOutput(original_stdout, output_file)
    
    try:
        print("=" * 80)
        print("开始修复数据库ID重复问题并验证结果")
        print("=" * 80)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. 检查修复前状态
        print("\n1. 修复前状态检查:")
        print("-" * 40)
        
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        distinct_ids, total_rows = cursor.fetchone()
        
        print(f"  唯一ID数: {distinct_ids}")
        print(f"  总记录数: {total_rows}")
        print(f"  重复ID数: {total_rows - distinct_ids}")
        
        if distinct_ids == total_rows:
            print("  ✅ 没有ID重复问题，无需修复")
        else:
            print(f"  ❌ 发现 {total_rows - distinct_ids} 个重复ID需要修复")
        
        # 2. 修复ID重复问题
        print("\n2. 修复ID重复问题:")
        print("-" * 40)
        
        if distinct_ids == total_rows:
            print("  跳过修复（无重复ID）")
            repair_success = True
        else:
            # 修复逻辑
            print("  开始修复...")
            
            # 2.1 清理基于内容的重复
            cursor.execute("""
                CREATE TEMP TABLE keep_content_records AS
                SELECT MIN(id) as keep_id, voucher_no, subject_code, summary, debit, credit
                FROM voucher_detail 
                GROUP BY voucher_no, subject_code, summary, debit, credit
            """)
            
            cursor.execute("""
                DELETE FROM voucher_detail 
                WHERE id NOT IN (SELECT keep_id FROM keep_content_records)
            """)
            
            content_deleted = cursor.rowcount
            cursor.execute("DROP TABLE keep_content_records")
            print(f"  删除 {content_deleted} 条内容重复的记录")
            
            # 2.2 修复ID重复
            cursor.execute("""
                CREATE TEMP TABLE keep_id_records AS
                SELECT MIN(rowid) as keep_rowid, id
                FROM voucher_detail 
                GROUP BY id
            """)
            
            cursor.execute("""
                DELETE FROM voucher_detail 
                WHERE rowid NOT IN (SELECT keep_rowid FROM keep_id_records)
            """)
            
            id_deleted = cursor.rowcount
            cursor.execute("DROP TABLE keep_id_records")
            print(f"  删除 {id_deleted} 条ID重复的记录")
            
            # 提交事务
            conn.commit()
            
            # 2.3 重置自增序列
            cursor.execute("SELECT MAX(id) FROM voucher_detail")
            max_id = cursor.fetchone()[0]
            
            if max_id:
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='voucher_detail'")
                cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('voucher_detail', ?)", (max_id,))
                conn.commit()
                print(f"  自增序列重置为: {max_id}")
            
            # 2.4 检查修复结果
            cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
            new_distinct_ids, new_total_rows = cursor.fetchone()
            
            if new_distinct_ids == new_total_rows:
                print(f"  ✅ 修复成功！")
                print(f"    修复后: {new_distinct_ids}个唯一ID, {new_total_rows}条记录")
                repair_success = True
            else:
                print(f"  ❌ 修复失败")
                print(f"    仍有 {new_total_rows - new_distinct_ids} 个重复ID")
                repair_success = False
        
        # 3. 验证修复结果
        print("\n3. 验证修复结果:")
        print("-" * 40)
        
        # 3.1 检查ID唯一性
        cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
        final_distinct_ids, final_total_rows = cursor.fetchone()
        
        if final_distinct_ids == final_total_rows:
            print(f"  ✅ ID唯一性验证通过: {final_distinct_ids}个唯一ID, {final_total_rows}条记录")
            id_check = True
        else:
            print(f"  ❌ ID唯一性验证失败: {final_distinct_ids}个唯一ID, {final_total_rows}条记录")
            print(f"     仍有 {final_total_rows - final_distinct_ids} 个重复ID")
            id_check = False
        
        # 3.2 检查凭证11作为示例
        print("\n  检查凭证11作为示例:")
        cursor.execute("""
            SELECT d.id, d.subject_code, s.subject_name, d.summary, d.debit, d.credit
            FROM voucher_detail d
            LEFT JOIN base_subject s ON d.subject_code = s.subject_code
            WHERE d.voucher_no = 11
            ORDER BY d.id
        """)
        
        rows = cursor.fetchall()
        print(f"    凭证11现有 {len(rows)} 行分录:")
        
        total_debit = 0.0
        total_credit = 0.0
        
        for i, (id_val, subject_code, subject_name, summary, debit, credit) in enumerate(rows, 1):
            debit_val = float(debit) if debit else 0.0
            credit_val = float(credit) if credit else 0.0
            total_debit += debit_val
            total_credit += credit_val
            
            subject_display = f"{subject_code} - {subject_name}" if subject_name else subject_code
            print(f"    行{i}: id={id_val}, 科目={subject_display}, 摘要={summary}, 借={debit_val:.2f}, 贷={credit_val:.2f}")
        
        print(f"    借方合计: {total_debit:.2f}, 贷方合计: {total_credit:.2f}")
        
        if abs(total_debit - total_credit) < 0.01:
            print("    ✅ 借贷平衡")
            balance_check = True
        else:
            print(f"    ⚠️  借贷不平衡，差额: {abs(total_debit - total_credit):.2f}")
            balance_check = False
        
        # 3.3 抽查其他凭证
        print("\n  抽查其他凭证:")
        cursor.execute("SELECT voucher_no FROM voucher_main WHERE voucher_no != 11 ORDER BY voucher_no LIMIT 3")
        sample_vouchers = cursor.fetchall()
        
        for (voucher_no,) in sample_vouchers:
            cursor.execute("SELECT COUNT(*) FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
            detail_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT id) FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
            distinct_id_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT SUM(debit), SUM(credit) FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
            sum_row = cursor.fetchone()
            debit_total = float(sum_row[0]) if sum_row[0] else 0.0
            credit_total = float(sum_row[1]) if sum_row[1] else 0.0
            
            id_status = "✅" if detail_count == distinct_id_count else "❌"
            balance_status = "✅" if abs(debit_total - credit_total) < 0.01 else "❌"
            
            print(f"    凭证 {voucher_no:2d}: {detail_count:2d}行分录, {distinct_id_count:2d}个唯一ID {id_status} 借={debit_total:10.2f} 贷={credit_total:10.2f} {balance_status}")
        
        conn.close()
        
        # 4. 总结报告
        print("\n4. 总结报告:")
        print("-" * 40)
        
        overall_success = repair_success and id_check and balance_check
        
        if overall_success:
            print("  ✅ 所有检查通过！数据库ID重复问题已修复。")
            print("\n  建议:")
            print("  1. 重启财务系统以使更改生效")
            print("  2. 测试凭证查询和详情查看功能")
            print("  3. 如果问题仍然存在，请检查程序缓存")
        else:
            print("  ⚠️  部分检查未通过")
            print("\n  问题:")
            if not repair_success:
                print("  - ID重复问题修复失败")
            if not id_check:
                print("  - ID唯一性验证失败")
            if not balance_check:
                print("  - 借贷平衡检查失败")
            
            print("\n  建议:")
            print("  1. 运行 ultimate_fix_vouchers.py 进行终极修复")
            print("  2. 或运行 clear_vouchers.py 清除所有数据后重新导入")
            print("  3. 检查导入逻辑，确保不会产生重复ID")
        
        print("\n" + "=" * 80)
        print("修复和检查完成！")
        print("详细输出已保存到 repair_check_output.txt 文件")
        print("=" * 80)
        
        return overall_success
        
    except Exception as e:
        print(f"❌ 修复和检查过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # 恢复标准输出
        sys.stdout = original_stdout
        output_file.close()

if __name__ == "__main__":
    success = repair_and_check()
    if success:
        sys.exit(0)
    else:
        sys.exit(1)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复所有凭证的重复数据问题
"""

import sqlite3
import os
import sys

def fix_all_vouchers():
    """修复所有凭证的重复数据问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    output_file = "fix_all_result.txt"
    
    # 重定向输出到文件
    original_stdout = sys.stdout
    
    with open(output_file, 'w', encoding='utf-8') as f:
        sys.stdout = f
        
        try:
            if not os.path.exists(db_path):
                print(f"❌ 数据库文件不存在: {db_path}")
                return False
            
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            print("=" * 80)
            print(f"          修复所有凭证重复数据")
            print("=" * 80)
            
            # 获取所有凭证号
            cursor.execute("SELECT voucher_no FROM voucher_main ORDER BY voucher_no")
            vouchers = cursor.fetchall()
            
            print(f"总凭证数: {len(vouchers)}")
            print()
            
            fixed_vouchers = []
            skipped_vouchers = []
            failed_vouchers = []
            
            for voucher_row in vouchers:
                voucher_no = voucher_row['voucher_no']
                
                print(f"处理凭证 {voucher_no}:")
                
                # 检查该凭证是否有重复数据
                cursor.execute("""
                    SELECT subject_code, summary, debit, credit, COUNT(*) as count, 
                           GROUP_CONCAT(id) as ids
                    FROM voucher_detail 
                    WHERE voucher_no = ? 
                    GROUP BY subject_code, summary, debit, credit 
                    HAVING COUNT(*) > 1
                """, (voucher_no,))
                
                duplicates = cursor.fetchall()
                
                if not duplicates:
                    print(f"  ✅ 没有重复数据，跳过")
                    skipped_vouchers.append(voucher_no)
                    continue
                
                print(f"  发现 {len(duplicates)} 组重复数据")
                
                try:
                    # 处理每组重复数据
                    total_deleted = 0
                    
                    for dup in duplicates:
                        dup_dict = dict(dup)
                        ids_str = dup_dict['ids']
                        ids = [int(id_str) for id_str in ids_str.split(',')]
                        
                        # 保留第一个ID，删除其他
                        keep_id = ids[0]
                        delete_ids = ids[1:]
                        
                        # 删除重复记录
                        if delete_ids:
                            placeholders = ','.join(['?'] * len(delete_ids))
                            cursor.execute(f"DELETE FROM voucher_detail WHERE id IN ({placeholders})", delete_ids)
                            deleted_count = cursor.rowcount
                            total_deleted += deleted_count
                            
                            cursor.execute("SELECT subject_name FROM base_subject WHERE subject_code = ?", (dup_dict['subject_code'],))
                            name_row = cursor.fetchone()
                            subject_name = name_row['subject_name'] if name_row else dup_dict['subject_code']
                            
                            print(f"    科目 {subject_name}: 保留ID={keep_id}, 删除IDs={delete_ids}, 删除{deleted_count}条")
                    
                    # 重新计算借贷平衡
                    cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
                    sum_row = cursor.fetchone()
                    
                    if sum_row:
                        debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
                        credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
                        difference = abs(debit_total - credit_total)
                        
                        if difference > 0.01:
                            print(f"  ❌ 修复后借贷不平衡: 借={debit_total:.2f}, 贷={credit_total:.2f}, 差额={difference:.2f}")
                            conn.rollback()
                            failed_vouchers.append(voucher_no)
                            print(f"  ❌ 修复失败，已回滚")
                            continue
                    
                    # 提交事务
                    conn.commit()
                    print(f"  ✅ 修复成功，删除 {total_deleted} 条重复记录")
                    fixed_vouchers.append(voucher_no)
                    
                except Exception as e:
                    conn.rollback()
                    print(f"  ❌ 修复失败: {e}")
                    failed_vouchers.append(voucher_no)
            
            # 总结
            print()
            print("=" * 80)
            print("修复总结:")
            print(f"总凭证数: {len(vouchers)}")
            print(f"修复成功的凭证: {len(fixed_vouchers)}")
            print(f"跳过的凭证（无重复）: {len(skipped_vouchers)}")
            print(f"修复失败的凭证: {len(failed_vouchers)}")
            print()
            
            if fixed_vouchers:
                print("修复成功的凭证号:")
                print(f"  {', '.join(map(str, fixed_vouchers))}")
                print()
            
            if failed_vouchers:
                print("修复失败的凭证号:")
                print(f"  {', '.join(map(str, failed_vouchers))}")
                print()
            
            # 验证修复结果
            print("验证修复结果:")
            print()
            
            # 检查是否还有重复数据
            cursor.execute("""
                SELECT COUNT(DISTINCT voucher_no) as problem_count
                FROM (
                    SELECT voucher_no
                    FROM voucher_detail 
                    GROUP BY voucher_no, subject_code, summary, debit, credit 
                    HAVING COUNT(*) > 1
                )
            """)
            
            result = cursor.fetchone()
            remaining_problems = result['problem_count'] if result else 0
            
            if remaining_problems == 0:
                print("✅ 所有凭证的重复数据已修复")
            else:
                print(f"⚠️  仍有 {remaining_problems} 张凭证存在重复数据")
            
            # 检查ID连续性
            print()
            print("检查ID连续性:")
            
            cursor.execute("SELECT voucher_no FROM voucher_main ORDER BY voucher_no LIMIT 5")
            sample_vouchers = cursor.fetchall()
            
            for voucher_row in sample_vouchers:
                voucher_no = voucher_row['voucher_no']
                
                cursor.execute("SELECT id FROM voucher_detail WHERE voucher_no = ? ORDER BY id", (voucher_no,))
                ids = [row['id'] for row in cursor.fetchall()]
                
                if ids:
                    min_id = min(ids)
                    max_id = max(ids)
                    expected_count = max_id - min_id + 1
                    
                    if len(ids) == expected_count:
                        print(f"  凭证 {voucher_no}: ID连续 ✅")
                    else:
                        print(f"  凭证 {voucher_no}: ID不连续 ❌ (实际{len(ids)}个ID, 期望{expected_count}个)")
            
            conn.close()
            
            print()
            print("=" * 80)
            print("建议:")
            if remaining_problems > 0 or len(failed_vouchers) > 0:
                print("1. 部分凭证修复失败，建议使用 clear_vouchers.py 清除所有数据")
                print("2. 然后重新导入正确的数据")
            else:
                print("✅ 所有凭证数据已修复")
                print("   现在可以正常查看凭证详情了")
            print("=" * 80)
            
            return len(failed_vouchers) == 0
            
        except Exception as e:
            print(f"❌ 修复过程中发生错误: {e}")
            return False
        finally:
            sys.stdout = original_stdout
    
    print(f"修复结果已保存到: {output_file}")
    return True

if __name__ == "__main__":
    print("开始修复所有凭证的重复数据...")
    result = fix_all_vouchers()
    if result:
        print("修复完成，结果已保存到 fix_all_result.txt")
    else:
        print("修复失败")
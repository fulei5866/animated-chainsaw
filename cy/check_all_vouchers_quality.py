#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查所有凭证的数据质量问题
"""

import sqlite3
import os
import sys

def check_all_vouchers_quality():
    """检查所有凭证的数据质量问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    output_file = "vouchers_quality_check.txt"
    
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
            print(f"          所有凭证数据质量检查")
            print("=" * 80)
            
            # 获取所有凭证号
            cursor.execute("SELECT voucher_no FROM voucher_main ORDER BY voucher_no")
            vouchers = cursor.fetchall()
            
            print(f"总凭证数: {len(vouchers)}")
            print()
            
            problem_vouchers = []
            
            for voucher_row in vouchers:
                voucher_no = voucher_row['voucher_no']
                
                # 获取该凭证的明细
                cursor.execute("""
                    SELECT d.*, s.subject_name 
                    FROM voucher_detail d 
                    LEFT JOIN base_subject s ON d.subject_code = s.subject_code 
                    WHERE d.voucher_no = ? 
                    ORDER BY d.id
                """, (voucher_no,))
                
                detail_rows = cursor.fetchall()
                
                if not detail_rows:
                    continue
                
                # 检查1: 借贷平衡
                cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
                sum_row = cursor.fetchone()
                
                debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
                credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
                difference = abs(debit_total - credit_total)
                
                # 检查2: 重复数据
                cursor.execute("""
                    SELECT subject_code, summary, debit, credit, COUNT(*) as count 
                    FROM voucher_detail 
                    WHERE voucher_no = ? 
                    GROUP BY subject_code, summary, debit, credit 
                    HAVING COUNT(*) > 1
                """, (voucher_no,))
                
                duplicates = cursor.fetchall()
                
                # 检查3: 异常数据（如ID不连续或重复）
                ids = [row['id'] for row in detail_rows]
                unique_ids = set(ids)
                has_duplicate_ids = len(ids) != len(unique_ids)
                
                # 检查4: 分录数量异常（通常2-10行，超过20行可能有问题）
                detail_count = len(detail_rows)
                
                # 如果有任何问题，记录
                if difference > 0.01 or len(duplicates) > 0 or has_duplicate_ids or detail_count > 20:
                    problem_info = {
                        'voucher_no': voucher_no,
                        'detail_count': detail_count,
                        'debit_total': debit_total,
                        'credit_total': credit_total,
                        'difference': difference,
                        'duplicate_count': len(duplicates),
                        'has_duplicate_ids': has_duplicate_ids,
                        'duplicates': duplicates
                    }
                    problem_vouchers.append(problem_info)
            
            # 显示有问题的凭证
            if problem_vouchers:
                print(f"发现 {len(problem_vouchers)} 张有问题的凭证:")
                print()
                
                for i, problem in enumerate(problem_vouchers, 1):
                    print(f"{i}. 凭证 {problem['voucher_no']}:")
                    print(f"   分录数: {problem['detail_count']}")
                    print(f"   借方合计: {problem['debit_total']:.2f}")
                    print(f"   贷方合计: {problem['credit_total']:.2f}")
                    print(f"   差额: {problem['difference']:.2f}")
                    print(f"   重复分录组数: {problem['duplicate_count']}")
                    print(f"   有重复ID: {'是' if problem['has_duplicate_ids'] else '否'}")
                    
                    if problem['duplicate_count'] > 0:
                        print(f"   重复数据详情:")
                        for dup in problem['duplicates']:
                            dup_dict = dict(dup)
                            cursor.execute("SELECT subject_name FROM base_subject WHERE subject_code = ?", (dup_dict['subject_code'],))
                            name_row = cursor.fetchone()
                            subject_name = name_row['subject_name'] if name_row else "未知"
                            print(f"     科目: {subject_name}, 摘要: '{dup_dict['summary']}', "
                                  f"借方: {dup_dict['debit']}, 贷方: {dup_dict['credit']}, 重复 {dup_dict['count']} 次")
                    print()
            else:
                print("✅ 未发现数据质量问题")
                print()
            
            # 详细检查前5个凭证
            print("=" * 80)
            print("前5个凭证的详细检查:")
            print("=" * 80)
            
            cursor.execute("SELECT voucher_no FROM voucher_main ORDER BY voucher_no LIMIT 5")
            top_vouchers = cursor.fetchall()
            
            for voucher_row in top_vouchers:
                voucher_no = voucher_row['voucher_no']
                print(f"\n凭证 {voucher_no}:")
                
                # 获取主表信息
                cursor.execute("SELECT voucher_date, maker, summary FROM voucher_main WHERE voucher_no = ?", (voucher_no,))
                main_info = cursor.fetchone()
                if main_info:
                    print(f"  日期: {main_info['voucher_date']}, 制单人: {main_info['maker']}, 摘要: {main_info['summary']}")
                
                # 获取明细
                cursor.execute("""
                    SELECT d.id, d.subject_code, s.subject_name, d.summary, d.debit, d.credit 
                    FROM voucher_detail d 
                    LEFT JOIN base_subject s ON d.subject_code = s.subject_code 
                    WHERE d.voucher_no = ? 
                    ORDER BY d.id
                """, (voucher_no,))
                
                details = cursor.fetchall()
                print(f"  共 {len(details)} 行分录:")
                
                for i, detail in enumerate(details, 1):
                    detail_dict = dict(detail)
                    subject_name = detail_dict.get('subject_name', f"未知({detail_dict.get('subject_code', '')})")
                    print(f"    行{i}: ID={detail_dict.get('id', '')}, 科目={subject_name}, "
                          f"摘要={detail_dict.get('summary', '')}, 借={detail_dict.get('debit', 0):.2f}, 贷={detail_dict.get('credit', 0):.2f}")
                
                # 检查ID是否连续
                ids = [d['id'] for d in details]
                if ids:
                    min_id = min(ids)
                    max_id = max(ids)
                    expected_count = max_id - min_id + 1 if ids else 0
                    if len(ids) != expected_count:
                        print(f"  ⚠️  ID不连续: 实际{len(ids)}个ID, 期望{expected_count}个 (min={min_id}, max={max_id})")
            
            conn.close()
            
            print()
            print("=" * 80)
            print("总结:")
            print(f"总凭证数: {len(vouchers)}")
            print(f"有问题的凭证: {len(problem_vouchers)}")
            if problem_vouchers:
                print("\n建议:")
                print("1. 清理重复数据")
                print("2. 修复借贷不平衡的凭证")
                print("3. 重新导入正确的数据")
                print("\n可以使用 clear_vouchers.py 清除所有凭证数据，然后重新导入正确的数据。")
            print("=" * 80)
            
            return True
            
        except Exception as e:
            print(f"❌ 检查过程中发生错误: {e}")
            return False
        finally:
            sys.stdout = original_stdout
    
    print(f"检查结果已保存到: {output_file}")
    return True

if __name__ == "__main__":
    print("开始检查所有凭证的数据质量...")
    result = check_all_vouchers_quality()
    if result:
        print("检查完成，结果已保存到 vouchers_quality_check.txt")
    else:
        print("检查失败")
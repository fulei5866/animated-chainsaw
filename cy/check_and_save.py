#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库凭证并将结果保存到文件
"""

import sqlite3
import os
from datetime import datetime

def check_and_save():
    """检查数据库并保存结果到文件"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    output_file = "check_result.txt"
    
    # 重定向输出到文件
    import sys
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
            print(f"          数据库凭证检查结果")
            print("=" * 80)
            print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"数据库: {db_path}")
            print()
            
            # 1. 基本统计
            print("1. 基本统计:")
            cursor.execute("SELECT COUNT(*) as count FROM voucher_main")
            total_vouchers = cursor.fetchone()['count']
            print(f"   总凭证数: {total_vouchers}")
            
            cursor.execute("SELECT COUNT(*) as count FROM voucher_detail")
            total_details = cursor.fetchone()['count']
            print(f"   总分录数: {total_details}")
            
            cursor.execute("SELECT MIN(voucher_no) as min_no, MAX(voucher_no) as max_no FROM voucher_main")
            range_row = cursor.fetchone()
            min_no = range_row['min_no'] if range_row['min_no'] else 0
            max_no = range_row['max_no'] if range_row['max_no'] else 0
            print(f"   凭证号范围: {min_no} - {max_no}")
            print()
            
            # 2. 借贷平衡检查
            print("2. 借贷平衡检查:")
            unbalanced_vouchers = []
            
            cursor.execute("SELECT voucher_no, voucher_date, maker FROM voucher_main ORDER BY voucher_no")
            vouchers = cursor.fetchall()
            
            for voucher in vouchers:
                voucher_no = voucher['voucher_no']
                voucher_date = voucher['voucher_date']
                maker = voucher['maker']
                
                cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no=?", (voucher_no,))
                sum_row = cursor.fetchone()
                
                if sum_row:
                    debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
                    credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
                    difference = abs(debit_total - credit_total)
                    
                    if difference > 0.01:  # 允许微小误差
                        unbalanced_vouchers.append({
                            'voucher_no': voucher_no,
                            'voucher_date': voucher_date,
                            'maker': maker,
                            'debit_total': debit_total,
                            'credit_total': credit_total,
                            'difference': difference
                        })
            
            print(f"   发现 {len(unbalanced_vouchers)} 张借贷不平衡的凭证")
            if unbalanced_vouchers:
                print("   前5个不平衡凭证:")
                for i, v in enumerate(unbalanced_vouchers[:5], 1):
                    print(f"     {i}. 凭证 {v['voucher_no']} ({v['voucher_date']}): 借={v['debit_total']:.2f}, 贷={v['credit_total']:.2f}, 差额={v['difference']:.2f}")
            print()
            
            # 3. 科目映射检查
            print("3. 科目映射检查:")
            cursor.execute("""
                SELECT DISTINCT d.subject_code
                FROM voucher_detail d
                LEFT JOIN base_subject s ON d.subject_code = s.subject_code
                WHERE s.subject_name IS NULL
            """)
            unmapped_subjects = cursor.fetchall()
            
            print(f"   发现 {len(unmapped_subjects)} 个未映射的科目代码")
            if unmapped_subjects:
                print("   前10个未映射科目:")
                for i, row in enumerate(unmapped_subjects[:10], 1):
                    print(f"     {i}. 科目代码: {row['subject_code']}")
            print()
            
            # 4. 数据完整性检查
            print("4. 数据完整性检查:")
            
            # 检查凭证主表中有但明细表中没有的凭证
            cursor.execute("""
                SELECT m.voucher_no, m.voucher_date, m.maker 
                FROM voucher_main m 
                LEFT JOIN voucher_detail d ON m.voucher_no = d.voucher_no 
                WHERE d.voucher_no IS NULL
            """)
            missing_details = cursor.fetchall()
            print(f"   缺少明细的凭证: {len(missing_details)} 张")
            
            # 检查明细表中有但主表中没有的凭证
            cursor.execute("""
                SELECT DISTINCT d.voucher_no 
                FROM voucher_detail d 
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no 
                WHERE m.voucher_no IS NULL
            """)
            orphan_details = cursor.fetchall()
            print(f"   孤儿明细的凭证号: {len(orphan_details)} 个")
            print()
            
            # 5. 前3个凭证的样例
            print("5. 前3个凭证样例:")
            cursor.execute("SELECT * FROM voucher_main ORDER BY voucher_no LIMIT 3")
            sample_vouchers = cursor.fetchall()
            
            for i, voucher in enumerate(sample_vouchers, 1):
                voucher_no = voucher['voucher_no']
                print(f"   凭证 {i}: 记-{voucher_no:04d}, 日期: {voucher['voucher_date']}, 制单人: {voucher['maker']}")
                
                cursor.execute("""
                    SELECT d.*, s.subject_name 
                    FROM voucher_detail d 
                    LEFT JOIN base_subject s ON d.subject_code = s.subject_code 
                    WHERE d.voucher_no = ? 
                    ORDER BY d.id
                """, (voucher_no,))
                
                details = cursor.fetchall()
                print(f"      共 {len(details)} 行分录:")
                for j, detail in enumerate(details, 1):
                    debit = float(detail['debit']) if detail['debit'] else 0.0
                    credit = float(detail['credit']) if detail['credit'] else 0.0
                    subject_name = detail['subject_name'] if detail['subject_name'] else f"未知({detail['subject_code']})"
                    print(f"        {j:2d}. {subject_name:15s} | 摘要: {detail['summary']:10s} | 借: {debit:8.2f} | 贷: {credit:8.2f}")
                print()
            
            conn.close()
            
            # 总结
            print("=" * 80)
            print("检查总结:")
            print(f"总凭证数: {total_vouchers}")
            print(f"借贷不平衡凭证: {len(unbalanced_vouchers)}")
            print(f"未映射科目: {len(unmapped_subjects)}")
            print(f"数据完整性问题: {len(missing_details) + len(orphan_details)}")
            
            if len(unbalanced_vouchers) > 0 or len(unmapped_subjects) > 0 or len(missing_details) > 0 or len(orphan_details) > 0:
                print("\n❌ 数据库中存在数据问题!")
            else:
                print("\n✅ 数据库数据完整且正确")
            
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
    print("开始检查数据库凭证...")
    result = check_and_save()
    if result:
        print("检查完成，结果已保存到 check_result.txt")
    else:
        print("检查失败")
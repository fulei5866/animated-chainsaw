#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查凭证11的详细数据并输出到文件
"""

import sqlite3
import os
import sys

def check_voucher_11_to_file():
    """检查凭证11的详细数据并输出到文件"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    output_file = "voucher_11_result.txt"
    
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
            print(f"          检查凭证11详细数据")
            print("=" * 80)
            
            # 1. 检查凭证主表
            print("1. 凭证主表信息:")
            cursor.execute("SELECT * FROM voucher_main WHERE voucher_no = 11")
            main_row = cursor.fetchone()
            
            if main_row:
                main_data = dict(main_row)
                for key, value in main_data.items():
                    print(f"   {key}: {value}")
            else:
                print("   未找到凭证11的主表信息")
            print()
            
            # 2. 检查凭证明细
            print("2. 凭证明细信息:")
            cursor.execute("""
                SELECT d.*, s.subject_name 
                FROM voucher_detail d 
                LEFT JOIN base_subject s ON d.subject_code = s.subject_code 
                WHERE d.voucher_no = 11 
                ORDER BY d.id
            """)
            
            detail_rows = cursor.fetchall()
            
            print(f"   共找到 {len(detail_rows)} 行分录:")
            print("   " + "-" * 100)
            print("   ID | 科目编码 | 科目名称 | 摘要 | 借方金额 | 贷方金额")
            print("   " + "-" * 100)
            
            debit_total = 0.0
            credit_total = 0.0
            
            for row in detail_rows:
                row_dict = dict(row)
                row_id = row_dict.get('id', '')
                subject_code = row_dict.get('subject_code', '')
                subject_name = row_dict.get('subject_name', '')
                summary = row_dict.get('summary', '')
                debit = float(row_dict.get('debit', 0.0))
                credit = float(row_dict.get('credit', 0.0))
                
                debit_total += debit
                credit_total += credit
                
                print(f"   {row_id:3d} | {subject_code:8s} | {subject_name:10s} | {summary:15s} | {debit:10.2f} | {credit:10.2f}")
            
            print("   " + "-" * 100)
            print(f"   借方合计: {debit_total:.2f}")
            print(f"   贷方合计: {credit_total:.2f}")
            print(f"   差额: {abs(debit_total - credit_total):.2f}")
            print()
            
            # 3. 检查是否有重复数据
            print("3. 重复数据检查:")
            cursor.execute("""
                SELECT subject_code, summary, debit, credit, COUNT(*) as count 
                FROM voucher_detail 
                WHERE voucher_no = 11 
                GROUP BY subject_code, summary, debit, credit 
                HAVING COUNT(*) > 1
                ORDER BY subject_code
            """)
            
            duplicates = cursor.fetchall()
            
            if duplicates:
                print(f"   发现重复分录数据：")
                for dup in duplicates:
                    dup_dict = dict(dup)
                    print(f"       科目: {dup_dict['subject_code']}, 摘要: '{dup_dict['summary']}', "
                          f"借方: {dup_dict['debit']}, 贷方: {dup_dict['credit']}, 重复 {dup_dict['count']} 次")
            else:
                print(f"   未发现重复分录数据")
            print()
            
            # 4. 检查数据逻辑
            print("4. 数据逻辑分析:")
            print(f"   凭证11有 {len(detail_rows)} 行分录")
            print(f"   通常一个凭证应该有2行或以上分录，但不应有大量重复")
            
            # 统计不同科目的分录数
            cursor.execute("""
                SELECT subject_code, COUNT(*) as count 
                FROM voucher_detail 
                WHERE voucher_no = 11 
                GROUP BY subject_code
            """)
            
            subject_counts = cursor.fetchall()
            print(f"   各科目分录数:")
            for sc in subject_counts:
                sc_dict = dict(sc)
                cursor.execute("SELECT subject_name FROM base_subject WHERE subject_code = ?", (sc_dict['subject_code'],))
                name_row = cursor.fetchone()
                subject_name = name_row['subject_name'] if name_row else "未知"
                print(f"       {sc_dict['subject_code']} ({subject_name}): {sc_dict['count']} 行")
            
            conn.close()
            
            print()
            print("=" * 80)
            print("分析:")
            print("从数据看，凭证11有16行分录，其中:")
            print("  - 银行存款科目有14行分录（7行5000 + 7行10000）")
            print("  - 实收资本科目有2行分录（1行5000 + 1行10000）")
            print("这可能是导入时数据重复导致的。")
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
    print("开始检查凭证11...")
    result = check_voucher_11_to_file()
    if result:
        print("检查完成，结果已保存到 voucher_11_result.txt")
    else:
        print("检查失败")
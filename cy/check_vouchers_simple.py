#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单检查数据库中所有凭证的脚本
用于快速诊断"导入的凭证全是错的"问题
"""

import sqlite3
import os
from datetime import datetime

def check_all_vouchers_simple():
    """简单检查数据库中所有凭证"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        print("=" * 80)
        print(f"          数据库凭证快速检查工具")
        print("=" * 80)
        print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"数据库: {db_path}")
        print()
        
        # 1. 检查表结构
        print("1. 数据库表检查:")
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        print(f"   所有表: {[t['name'] for t in tables]}")
        
        # 检查关键表是否存在
        required_tables = ['voucher_main', 'voucher_detail', 'base_subject']
        for table in required_tables:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
            exists = cursor.fetchone() is not None
            print(f"   {table}: {'✅ 存在' if exists else '❌ 不存在'}")
        print()
        
        # 2. 凭证统计
        print("2. 凭证统计:")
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
        
        # 3. 检查借贷平衡
        print("3. 借贷平衡检查:")
        unbalanced_count = 0
        
        cursor.execute("SELECT voucher_no, voucher_date, maker FROM voucher_main ORDER BY voucher_no")
        vouchers = cursor.fetchall()
        
        for voucher in vouchers:
            voucher_no = voucher['voucher_no']
            voucher_date = voucher['voucher_date']
            maker = voucher['maker']
            
            # 计算该凭证的借贷合计
            cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no=?", (voucher_no,))
            sum_row = cursor.fetchone()
            
            if sum_row:
                debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
                credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
                difference = abs(debit_total - credit_total)
                
                if difference > 0.01:  # 允许微小误差
                    unbalanced_count += 1
                    if unbalanced_count <= 5:  # 只显示前5个不平衡凭证
                        print(f"   ❌ 凭证 {voucher_no} ({voucher_date}): 不平衡! 借={debit_total:.2f}, 贷={credit_total:.2f}, 差额={difference:.2f}")
        
        if unbalanced_count == 0:
            print(f"   ✅ 所有凭证借贷平衡")
        else:
            print(f"   ⚠️  发现 {unbalanced_count} 张借贷不平衡的凭证")
        print()
        
        # 4. 检查科目映射
        print("4. 科目映射检查:")
        cursor.execute("""
            SELECT DISTINCT d.subject_code, s.subject_name
            FROM voucher_detail d
            LEFT JOIN base_subject s ON d.subject_code = s.subject_code
            WHERE s.subject_name IS NULL
        """)
        unmapped_subjects = cursor.fetchall()
        
        if unmapped_subjects:
            print(f"   ⚠️  发现 {len(unmapped_subjects)} 个未映射的科目代码:")
            for row in unmapped_subjects[:10]:  # 只显示前10个
                print(f"      科目代码: {row['subject_code']} (在base_subject表中不存在)")
        else:
            print(f"   ✅ 所有科目代码都有对应的科目名称")
        print()
        
        # 5. 检查数据完整性
        print("5. 数据完整性检查:")
        
        # 检查凭证主表中有但明细表中没有的凭证
        cursor.execute("""
            SELECT m.voucher_no, m.voucher_date, m.maker 
            FROM voucher_main m 
            LEFT JOIN voucher_detail d ON m.voucher_no = d.voucher_no 
            WHERE d.voucher_no IS NULL
        """)
        missing_details = cursor.fetchall()
        if missing_details:
            print(f"   ⚠️  发现 {len(missing_details)} 张凭证缺少明细:")
            for row in missing_details[:5]:
                print(f"      凭证号 {row['voucher_no']} ({row['voucher_date']}, 制单人: {row['maker']})")
        else:
            print(f"   ✅ 所有凭证都有明细")
        
        # 检查明细表中有但主表中没有的凭证
        cursor.execute("""
            SELECT DISTINCT d.voucher_no 
            FROM voucher_detail d 
            LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no 
            WHERE m.voucher_no IS NULL
        """)
        orphan_details = cursor.fetchall()
        if orphan_details:
            print(f"   ⚠️  发现 {len(orphan_details)} 个凭证号在明细表中但不在主表中:")
            for row in orphan_details[:5]:
                print(f"      凭证号 {row['voucher_no']}")
        else:
            print(f"   ✅ 所有明细都有对应的主表记录")
        print()
        
        # 6. 显示前几个凭证的详细信息
        print("6. 前5个凭证的详细信息:")
        cursor.execute("SELECT * FROM voucher_main ORDER BY voucher_no LIMIT 5")
        sample_vouchers = cursor.fetchall()
        
        for i, voucher in enumerate(sample_vouchers, 1):
            voucher_no = voucher['voucher_no']
            print(f"   凭证 {i}: 记-{voucher_no:04d}, 日期: {voucher['voucher_date']}, 制单人: {voucher['maker']}, 状态: {voucher['status']}")
            
            # 显示该凭证的明细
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
                subject_name = detail['subject_name'] if detail['subject_name'] else f"未知科目({detail['subject_code']})"
                print(f"        {j:2d}. {subject_name:20s} | 摘要: {detail['summary']:15s} | 借: {debit:8.2f} | 贷: {credit:8.2f}")
            print()
        
        conn.close()
        
        # 总结
        print("=" * 80)
        print("检查总结:")
        print(f"1. 总凭证数: {total_vouchers}")
        print(f"2. 借贷不平衡凭证: {unbalanced_count}")
        print(f"3. 未映射科目: {len(unmapped_subjects)}")
        print(f"4. 数据完整性问题: {len(missing_details) + len(orphan_details)}")
        print()
        
        if unbalanced_count > 0 or len(unmapped_subjects) > 0 or len(missing_details) > 0 or len(orphan_details) > 0:
            print("❌ 数据库中存在数据问题!")
            print("   建议:")
            if unbalanced_count > 0:
                print(f"   - 修复 {unbalanced_count} 张借贷不平衡的凭证")
            if len(unmapped_subjects) > 0:
                print(f"   - 补充 {len(unmapped_subjects)} 个缺失的科目定义")
            if len(missing_details) > 0:
                print(f"   - 补充 {len(missing_details)} 张凭证的明细")
            if len(orphan_details) > 0:
                print(f"   - 清理 {len(orphan_details)} 个孤儿明细")
        else:
            print("✅ 数据库数据完整且正确")
        
        print("=" * 80)
        
        return True
        
    except sqlite3.Error as e:
        print(f"❌ 数据库操作失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        return False

if __name__ == "__main__":
    print("开始检查数据库中的所有凭证...")
    print()
    check_all_vouchers_simple()
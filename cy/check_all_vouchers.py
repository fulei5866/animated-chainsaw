#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查所有凭证借贷平衡的脚本
用于找出数据库中借贷不平衡的凭证
"""

import sqlite3
import os
from datetime import datetime

def check_all_vouchers():
    """检查数据库中所有凭证的借贷平衡情况"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        print("=" * 80)
        print(f"          数据库凭证借贷平衡检查工具")
        print("=" * 80)
        print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"数据库: {db_path}")
        print()
        
        # 检查表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('voucher_main', 'voucher_detail')")
        tables = cursor.fetchall()
        
        if len(tables) < 2:
            print(f"❌ 数据库表不完整，找到的表: {[t['name'] for t in tables]}")
            conn.close()
            return False
        
        print("1. 数据库表检查:")
        print(f"   ✅ voucher_main 表: {'存在' if 'voucher_main' in [t['name'] for t in tables] else '不存在'}")
        print(f"   ✅ voucher_detail 表: {'存在' if 'voucher_detail' in [t['name'] for t in tables] else '不存在'}")
        print()
        
        # 获取所有凭证
        print("2. 凭证统计:")
        cursor.execute("SELECT COUNT(*) as count FROM voucher_main")
        total_vouchers = cursor.fetchone()['count']
        print(f"   总凭证数: {total_vouchers}")
        
        cursor.execute("SELECT COUNT(*) as count FROM voucher_detail")
        total_details = cursor.fetchone()['count']
        print(f"   总分录数: {total_details}")
        
        cursor.execute("SELECT MIN(voucher_no) as min_no, MAX(voucher_no) as max_no FROM voucher_main")
        range_row = cursor.fetchone()
        min_no = range_row['min_no']
        max_no = range_row['max_no']
        print(f"   凭证号范围: {min_no} - {max_no}")
        print()
        
        # 检查每个凭证的借贷平衡
        print("3. 凭证借贷平衡检查:")
        print("   " + "-" * 90)
        print("   凭证号 | 日期       | 制单人 | 借方合计 | 贷方合计 | 差额     | 状态")
        print("   " + "-" * 90)
        
        unbalanced_vouchers = []
        cursor.execute("SELECT voucher_no, voucher_date, maker, summary FROM voucher_main ORDER BY voucher_no")
        
        for main_row in cursor.fetchall():
            voucher_no = main_row['voucher_no']
            voucher_date = main_row['voucher_date']
            maker = main_row['maker']
            
            # 计算借方合计和贷方合计
            cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
            sum_row = cursor.fetchone()
            
            if sum_row:
                debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
                credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
                difference = abs(debit_total - credit_total)
                
                # 检查平衡（允许0.01的微小误差）
                is_balanced = difference < 0.01
                status = "✅ 平衡" if is_balanced else "❌ 不平衡"
                
                print(f"   {voucher_no:6d} | {voucher_date:10s} | {maker:6s} | {debit_total:9,.2f} | {credit_total:9,.2f} | {difference:8,.2f} | {status}")
                
                if not is_balanced:
                    unbalanced_vouchers.append({
                        'voucher_no': voucher_no,
                        'voucher_date': voucher_date,
                        'maker': maker,
                        'debit_total': debit_total,
                        'credit_total': credit_total,
                        'difference': difference
                    })
            else:
                print(f"   {voucher_no:6d} | {voucher_date:10s} | {maker:6s} | {'无数据':9s} | {'无数据':9s} | {'N/A':8s} | ❌ 无明细")
        
        print("   " + "-" * 90)
        print()
        
        # 显示不平衡凭证的详细信息
        if unbalanced_vouchers:
            print(f"4. 发现 {len(unbalanced_vouchers)} 张借贷不平衡的凭证:")
            for i, voucher in enumerate(unbalanced_vouchers, 1):
                print(f"   {i}. 凭证号 {voucher['voucher_no']} ({voucher['voucher_date']}, 制单人: {voucher['maker']})")
                print(f"      借方合计: {voucher['debit_total']:,.2f}")
                print(f"      贷方合计: {voucher['credit_total']:,.2f}")
                print(f"      差额: {voucher['difference']:,.2f}")
                
                # 显示该凭证的明细 - 使用DISTINCT避免重复
                cursor.execute("""
                    SELECT DISTINCT d.id, d.voucher_no, d.subject_code, d.summary, d.debit, d.credit, s.subject_name 
                    FROM voucher_detail d 
                    LEFT JOIN base_subject s ON d.subject_code = s.subject_code 
                    WHERE d.voucher_no = ? 
                    ORDER BY d.id
                """, (voucher['voucher_no'],))
                
                details = cursor.fetchall()
                print(f"      共 {len(details)} 行分录:")
                for j, detail in enumerate(details, 1):
                    detail_dict = dict(detail)
                    subject_code = detail_dict.get('subject_code', '')
                    subject_name = detail_dict.get('subject_name', '')
                    summary = detail_dict.get('summary', '')
                    debit = float(detail_dict.get('debit', 0.0))
                    credit = float(detail_dict.get('credit', 0.0))
                    
                    subject_display = f"{subject_code} - {subject_name}" if subject_name else subject_code
                    print(f"        {j:2d}. {subject_display:20s} | {summary:20s} | 借: {debit:10,.2f} | 贷: {credit:10,.2f}")
                print()
        else:
            print(f"4. ✅ 所有凭证借贷平衡")
            print()
        
        # 检查重复数据
        print("5. 重复数据检查:")
        cursor.execute("""
            SELECT voucher_no, subject_code, summary, debit, credit, COUNT(*) as count 
            FROM voucher_detail 
            GROUP BY voucher_no, subject_code, summary, debit, credit 
            HAVING COUNT(*) > 1
            ORDER BY voucher_no, subject_code
        """)
        
        duplicates = cursor.fetchall()
        
        if duplicates:
            print(f"   ⚠️  发现重复分录数据：")
            for dup in duplicates:
                dup_dict = dict(dup)
                print(f"      凭证号 {dup_dict['voucher_no']}: 科目 {dup_dict['subject_code']}, 摘要 '{dup_dict['summary']}', "
                      f"借方 {dup_dict['debit']}, 贷方 {dup_dict['credit']}, 重复 {dup_dict['count']} 次")
        else:
            print(f"   ✅ 未发现重复分录数据")
        print()
        
        # 检查数据完整性
        print("6. 数据完整性检查:")
        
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
            for row in missing_details:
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
            for row in orphan_details:
                print(f"      凭证号 {row['voucher_no']}")
        else:
            print(f"   ✅ 所有明细都有对应的主表记录")
        print()
        
        conn.close()
        
        # 总结报告
        print("=" * 80)
        print("检查总结报告")
        print("=" * 80)
        print(f"1. 总凭证数: {total_vouchers}")
        print(f"2. 总分录数: {total_details}")
        print(f"3. 借贷不平衡凭证: {len(unbalanced_vouchers)} 张")
        print(f"4. 重复分录: {len(duplicates)} 处")
        print(f"5. 数据完整性问题: {len(missing_details) + len(orphan_details)} 处")
        print()
        
        if unbalanced_vouchers or duplicates or missing_details or orphan_details:
            print("❌ 数据库中存在数据问题，建议：")
            if unbalanced_vouchers:
                print(f"   - 修复 {len(unbalanced_vouchers)} 张借贷不平衡的凭证")
            if duplicates:
                print(f"   - 清理 {len(duplicates)} 处重复分录")
            if missing_details:
                print(f"   - 补充 {len(missing_details)} 张凭证的明细")
            if orphan_details:
                print(f"   - 清理 {len(orphan_details)} 个孤儿明细")
            print(f"\n   建议先运行 `clear_vouchers.py` 清除所有凭证数据，然后重新导入正确的数据。")
        else:
            print("✅ 数据库数据完整且正确")
        
        print("=" * 80)
        
        return len(unbalanced_vouchers) == 0
        
    except sqlite3.Error as e:
        print(f"❌ 数据库操作失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        return False

def main():
    """主函数"""
    print("开始检查数据库中的所有凭证...")
    print()
    check_all_vouchers()

if __name__ == "__main__":
    main()

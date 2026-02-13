#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查凭证借贷平衡的脚本
用于验证凭证"记-0037"的借贷平衡问题
"""

import sqlite3
import os
from datetime import datetime

def check_voucher_balance(voucher_no=37):
    """检查指定凭证的借贷平衡情况"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        print("=" * 60)
        print(f"          凭证借贷平衡检查工具")
        print("=" * 60)
        print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"检查凭证: 记-{voucher_no:04d}")
        print()
        
        # 检查凭证主表
        print("1. 凭证主表信息:")
        cursor.execute("SELECT * FROM voucher_main WHERE voucher_no = ?", (voucher_no,))
        main_row = cursor.fetchone()
        
        if not main_row:
            print(f"   ❌ 未找到凭证号 {voucher_no} 的信息")
            conn.close()
            return False
        
        # 显示主表信息
        main_data = dict(main_row)
        print(f"   凭证号: 记-{main_data.get('voucher_no', 'N/A'):04d}")
        print(f"   凭证日期: {main_data.get('voucher_date', 'N/A')}")
        print(f"   制单人: {main_data.get('maker', 'N/A')}")
        print(f"   状态: {'正常' if main_data.get('status', 1) == 1 else '作废'}")
        print(f"   摘要: {main_data.get('summary', 'N/A')}")
        print()
        
        # 检查凭证明细
        print("2. 凭证明细信息:")
        cursor.execute("""
            SELECT d.*, s.subject_name 
            FROM voucher_detail d 
            LEFT JOIN base_subject s ON d.subject_code = s.subject_code 
            WHERE d.voucher_no = ? 
            ORDER BY d.id
        """, (voucher_no,))
        
        detail_rows = cursor.fetchall()
        
        if not detail_rows:
            print("   ❌ 未找到凭证明细")
            conn.close()
            return False
        
        # 显示明细并计算
        print(f"   共找到 {len(detail_rows)} 行分录:")
        print("   " + "-" * 80)
        print("   序号 | 科目编码 | 科目名称 | 摘要 | 借方金额 | 贷方金额")
        print("   " + "-" * 80)
        
        debit_total = 0.0
        credit_total = 0.0
        
        for i, row in enumerate(detail_rows):
            row_dict = dict(row)
            subject_code = row_dict.get('subject_code', '')
            subject_name = row_dict.get('subject_name', '')
            summary = row_dict.get('summary', '')
            debit = float(row_dict.get('debit', 0.0))
            credit = float(row_dict.get('credit', 0.0))
            
            # 累加合计
            debit_total += debit
            credit_total += credit
            
            # 显示行信息
            subject_display = f"{subject_code} - {subject_name}" if subject_name else subject_code
            print(f"   {i+1:3d} | {subject_code:10s} | {subject_name:15s} | {summary:20s} | {debit:10,.2f} | {credit:10,.2f}")
        
        print("   " + "-" * 80)
        print()
        
        # 显示合计
        print("3. 金额合计:")
        print(f"   借方合计: {debit_total:,.2f}")
        print(f"   贷方合计: {credit_total:,.2f}")
        print(f"   差额: {abs(debit_total - credit_total):,.2f}")
        
        # 检查平衡
        is_balanced = abs(debit_total - credit_total) < 0.01
        balance_status = "✅ 借贷平衡" if is_balanced else "❌ 借贷不平衡"
        print(f"   平衡状态: {balance_status}")
        print()
        
        # 使用SQL SUM函数验证
        print("4. SQL SUM函数验证:")
        cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
        sum_row = cursor.fetchone()
        
        if sum_row:
            sql_debit = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
            sql_credit = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
            print(f"   SQL借方合计: {sql_debit:,.2f}")
            print(f"   SQL贷方合计: {sql_credit:,.2f}")
            print(f"   SQL差额: {abs(sql_debit - sql_credit):,.2f}")
            
            # 检查Python计算和SQL计算是否一致
            if abs(debit_total - sql_debit) < 0.01 and abs(credit_total - sql_credit) < 0.01:
                print("   ✅ Python计算与SQL计算一致")
            else:
                print("   ⚠️  Python计算与SQL计算不一致！")
                print(f"      Python借方: {debit_total:,.2f}, SQL借方: {sql_debit:,.2f}, 差异: {abs(debit_total - sql_debit):,.2f}")
                print(f"      Python贷方: {credit_total:,.2f}, SQL贷方: {sql_credit:,.2f}, 差异: {abs(credit_total - sql_credit):,.2f}")
        else:
            print("   ❌ SQL SUM查询失败")
        
        print()
        
        # 分析问题
        print("5. 问题分析:")
        if not is_balanced:
            print(f"   ❌ 凭证借贷不平衡，差额为 {abs(debit_total - credit_total):,.2f}")
            print(f"   🔍 可能的原因:")
            print(f"      1. 数据录入错误：借方或贷方金额录入有误")
            print(f"      2. 分录数量不匹配：借贷方分录数量不一致")
            print(f"      3. 金额计算错误：系统计算逻辑有误")
            
            # 检查借贷方分录数量
            debit_rows = sum(1 for row in detail_rows if float(dict(row).get('debit', 0.0)) > 0)
            credit_rows = sum(1 for row in detail_rows if float(dict(row).get('credit', 0.0)) > 0)
            print(f"      4. 借贷方分录数量：借方 {debit_rows} 行，贷方 {credit_rows} 行")
            
            # 检查是否有重复数据
            print(f"      5. 检查重复数据...")
            cursor.execute("""
                SELECT subject_code, summary, debit, credit, COUNT(*) as count 
                FROM voucher_detail 
                WHERE voucher_no = ? 
                GROUP BY subject_code, summary, debit, credit 
                HAVING COUNT(*) > 1
            """, (voucher_no,))
            duplicates = cursor.fetchall()
            if duplicates:
                print(f"      ⚠️  发现重复数据：")
                for dup in duplicates:
                    dup_dict = dict(dup)
                    print(f"         科目: {dup_dict['subject_code']}, 摘要: {dup_dict['summary']}, "
                          f"借方: {dup_dict['debit']:,.2f}, 贷方: {dup_dict['credit']:,.2f}, 重复次数: {dup_dict['count']}")
            else:
                print(f"      ✅ 未发现重复数据")
        else:
            print(f"   ✅ 凭证借贷平衡")
            print(f"   ℹ️  但图片显示有问题，可能是显示错误或数据已被修复")
        
        conn.close()
        
        print()
        print("=" * 60)
        print("✅ 检查完成")
        print("=" * 60)
        
        return is_balanced
        
    except sqlite3.Error as e:
        print(f"❌ 数据库操作失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        return False

def main():
    """主函数"""
    # 可以指定其他凭证号进行检查
    voucher_no = 37  # 对应"记-0037"
    
    print("开始检查凭证借贷平衡...")
    print()
    
    check_voucher_balance(voucher_no)
    
    print()
    print("使用说明:")
    print("1. 如果发现借贷不平衡，需要修复数据")
    print("2. 可以修改voucher_no变量检查其他凭证")
    print("3. 修复后重新运行此脚本验证")

if __name__ == "__main__":
    main()

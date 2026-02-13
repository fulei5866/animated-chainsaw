#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复凭证40重复数据的脚本
用于修复银行存款科目重复导入7次的问题
"""

import sqlite3
import os
from datetime import datetime

def check_voucher_40():
    """检查凭证40的数据问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        print("=" * 60)
        print(f"          凭证40数据检查工具")
        print("=" * 60)
        print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"检查凭证: 记-0040")
        print()
        
        # 检查凭证主表
        print("1. 凭证主表信息:")
        cursor.execute("SELECT * FROM voucher_main WHERE voucher_no = ?", (40,))
        main_row = cursor.fetchone()
        
        if not main_row:
            print(f"   ❌ 未找到凭证号 40 的信息")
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
        """, (40,))
        
        detail_rows = cursor.fetchall()
        
        if not detail_rows:
            print("   ❌ 未找到凭证明细")
            conn.close()
            return False
        
        # 显示明细
        print(f"   共找到 {len(detail_rows)} 行分录:")
        print("   " + "-" * 80)
        print("   序号 | 科目编码 | 科目名称 | 摘要 | 借方金额 | 贷方金额")
        print("   " + "-" * 80)
        
        for i, row in enumerate(detail_rows):
            row_dict = dict(row)
            subject_code = row_dict.get('subject_code', '')
            subject_name = row_dict.get('subject_name', '')
            summary = row_dict.get('summary', '')
            debit = float(row_dict.get('debit', 0.0))
            credit = float(row_dict.get('credit', 0.0))
            
            subject_display = f"{subject_code} - {subject_name}" if subject_name else subject_code
            print(f"   {i+1:3d} | {subject_code:10s} | {subject_name:15s} | {summary:20s} | {debit:10.2f} | {credit:10.2f}")
        
        print("   " + "-" * 80)
        print()
        
        # 检查重复数据
        print("3. 重复数据检查:")
        cursor.execute("""
            SELECT subject_code, summary, debit, credit, COUNT(*) as count 
            FROM voucher_detail 
            WHERE voucher_no = ? 
            GROUP BY subject_code, summary, debit, credit 
            HAVING COUNT(*) > 1
            ORDER BY subject_code, summary
        """, (40,))
        
        duplicates = cursor.fetchall()
        
        if duplicates:
            print(f"   ⚠️  发现重复数据：")
            for dup in duplicates:
                dup_dict = dict(dup)
                print(f"     科目: {dup_dict['subject_code']}, 摘要: {dup_dict['summary']}, "
                      f"借方: {dup_dict['debit']}, 贷方: {dup_dict['credit']}, 重复次数: {dup_dict['count']}")
            
            # 检查银行存款科目（1002）的重复情况
            cursor.execute("""
                SELECT COUNT(*) as count 
                FROM voucher_detail 
                WHERE voucher_no = ? AND subject_code = '1002'
            """, (40,))
            bank_count = cursor.fetchone()['count']
            print(f"   🔍 银行存款科目（1002）共有 {bank_count} 行记录")
            
            if bank_count > 1:
                print(f"   ❌ 问题确认：银行存款科目重复 {bank_count} 次，应只有1次")
        else:
            print(f"   ✅ 未发现重复数据")
        
        print()
        
        # 计算合计
        print("4. 金额合计:")
        cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no = ?", (40,))
        sum_row = cursor.fetchone()
        
        if sum_row:
            debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
            credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
            print(f"   借方合计: {debit_total:.2f}")
            print(f"   贷方合计: {credit_total:.2f}")
            print(f"   差额: {abs(debit_total - credit_total):.2f}")
            
            # 检查平衡
            is_balanced = abs(debit_total - credit_total) < 0.01
            balance_status = "✅ 借贷平衡" if is_balanced else "❌ 借贷不平衡"
            print(f"   平衡状态: {balance_status}")
        else:
            print("   ❌ 无法计算合计")
        
        conn.close()
        
        print()
        print("=" * 60)
        print("✅ 检查完成")
        print("=" * 60)
        
        return len(duplicates) > 0
        
    except sqlite3.Error as e:
        print(f"❌ 数据库操作失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        return False

def fix_voucher_40():
    """修复凭证40的重复数据问题"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        print("=" * 60)
        print(f"          凭证40数据修复工具")
        print("=" * 60)
        print(f"修复时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # 检查当前数据
        print("1. 检查当前数据...")
        cursor.execute("SELECT COUNT(*) as count FROM voucher_detail WHERE voucher_no = ? AND subject_code = '1002'", (40,))
        bank_count = cursor.fetchone()['count']
        print(f"   当前银行存款科目（1002）记录数: {bank_count}")
        
        if bank_count <= 1:
            print("   ✅ 无需修复：银行存款科目没有重复")
            conn.close()
            return True
        
        # 获取所有银行存款科目记录
        cursor.execute("""
            SELECT id, subject_code, summary, debit, credit 
            FROM voucher_detail 
            WHERE voucher_no = ? AND subject_code = '1002' 
            ORDER BY id
        """, (40,))
        
        bank_rows = cursor.fetchall()
        
        if not bank_rows:
            print("   ❌ 未找到银行存款科目记录")
            conn.close()
            return False
        
        print(f"   找到 {len(bank_rows)} 条银行存款科目记录")
        
        # 保留第一条，删除其他重复记录
        keep_id = bank_rows[0]['id']
        delete_ids = [row['id'] for row in bank_rows[1:]]
        
        print(f"   保留记录 ID: {keep_id}")
        print(f"   删除记录 IDs: {delete_ids}")
        
        # 删除重复记录
        if delete_ids:
            placeholders = ','.join(['?'] * len(delete_ids))
            cursor.execute(f"DELETE FROM voucher_detail WHERE id IN ({placeholders})", delete_ids)
            deleted_count = cursor.rowcount
            print(f"   已删除 {deleted_count} 条重复记录")
        
        # 重新计算合计
        cursor.execute("SELECT SUM(debit) as debit_sum, SUM(credit) as credit_sum FROM voucher_detail WHERE voucher_no = ?", (40,))
        sum_row = cursor.fetchone()
        
        if sum_row:
            debit_total = float(sum_row['debit_sum']) if sum_row['debit_sum'] else 0.0
            credit_total = float(sum_row['credit_sum']) if sum_row['credit_sum'] else 0.0
            print(f"   修复后借方合计: {debit_total:.2f}")
            print(f"   修复后贷方合计: {credit_total:.2f}")
            
            # 检查平衡
            is_balanced = abs(debit_total - credit_total) < 0.01
            if not is_balanced:
                print(f"   ⚠️  修复后借贷不平衡，差额: {abs(debit_total - credit_total):.2f}")
                conn.rollback()
                print("   ❌ 修复失败：借贷不平衡，已回滚")
                conn.close()
                return False
        
        # 提交事务
        conn.commit()
        print("   ✅ 修复成功")
        
        # 验证修复
        print()
        print("2. 验证修复结果...")
        cursor.execute("SELECT COUNT(*) as count FROM voucher_detail WHERE voucher_no = ? AND subject_code = '1002'", (40,))
        new_bank_count = cursor.fetchone()['count']
        print(f"   修复后银行存款科目记录数: {new_bank_count}")
        
        if new_bank_count == 1:
            print("   ✅ 修复验证通过：银行存款科目只有1条记录")
        else:
            print(f"   ❌ 修复验证失败：银行存款科目仍有 {new_bank_count} 条记录")
        
        conn.close()
        
        print()
        print("=" * 60)
        print("✅ 修复完成")
        print("=" * 60)
        
        return new_bank_count == 1
        
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
        print(f"❌ 修复失败: {e}")
        return False
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"❌ 修复过程中发生错误: {e}")
        return False

def main():
    """主函数"""
    print("开始检查并修复凭证40的重复数据问题...")
    print()
    
    # 首先检查问题
    has_duplicates = check_voucher_40()
    
    print()
    if has_duplicates:
        print("发现重复数据，开始修复...")
        print()
        fix_voucher_40()
    else:
        print("未发现重复数据，无需修复")
    
    print()
    print("使用说明:")
    print("1. 运行此脚本检查凭证40的数据问题")
    print("2. 如果发现重复数据，脚本会自动修复")
    print("3. 修复后重新运行检查验证修复结果")

if __name__ == "__main__":
    main()

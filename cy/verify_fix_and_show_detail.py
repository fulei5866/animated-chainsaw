#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证修复结果并模拟显示凭证详情
"""

import sqlite3
import os

def verify_and_show_detail():
    """验证修复结果并模拟显示凭证详情"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("验证修复结果并模拟显示凭证详情")
    print("=" * 80)
    
    # 1. 验证ID唯一性
    print("1. 验证ID唯一性:")
    cursor.execute("SELECT COUNT(DISTINCT id), COUNT(*) FROM voucher_detail")
    distinct_ids, total_rows = cursor.fetchone()
    
    if distinct_ids == total_rows:
        print(f"  ✅ ID唯一性验证通过: {distinct_ids}个唯一ID, {total_rows}条记录")
    else:
        print(f"  ❌ ID唯一性验证失败: {distinct_ids}个唯一ID, {total_rows}条记录, 有{total_rows - distinct_ids}个重复ID")
        print("  需要重新运行修复脚本")
        conn.close()
        return
    
    print()
    
    # 2. 检查凭证11的数据
    print("2. 凭证11的数据检查:")
    
    # 获取凭证11的主表信息
    cursor.execute("SELECT voucher_date, maker, summary FROM voucher_main WHERE voucher_no = 11")
    main_info = cursor.fetchone()
    
    if main_info:
        voucher_date, maker, summary = main_info
        print(f"  凭证号: 11")
        print(f"  日期: {voucher_date}")
        print(f"  制单人: {maker}")
        print(f"  摘要: {summary}")
    else:
        print("  ❌ 未找到凭证11的主表信息")
    
    print()
    
    # 获取凭证11的明细（模拟get_voucher_detail函数）
    print("3. 凭证11的明细（模拟显示）:")
    cursor.execute("""
        SELECT d.id, d.subject_code, s.subject_name, d.summary, d.debit, d.credit
        FROM voucher_detail d
        LEFT JOIN base_subject s ON d.subject_code = s.subject_code
        WHERE d.voucher_no = 11
        ORDER BY d.id
    """)
    
    details = cursor.fetchall()
    
    if not details:
        print("  ❌ 未找到凭证11的明细数据")
        conn.close()
        return
    
    print(f"  共 {len(details)} 行分录:")
    print("  " + "-" * 90)
    print("  序号 | ID   | 科目编码 | 科目名称 | 摘要 | 借方金额 | 贷方金额")
    print("  " + "-" * 90)
    
    total_debit = 0.0
    total_credit = 0.0
    
    for i, (id_val, subject_code, subject_name, summary, debit, credit) in enumerate(details, 1):
        debit_val = float(debit) if debit else 0.0
        credit_val = float(credit) if credit else 0.0
        total_debit += debit_val
        total_credit += credit_val
        
        subject_display = f"{subject_code} - {subject_name}" if subject_name else subject_code
        print(f"  {i:4d} | {id_val:4d} | {subject_code:8s} | {subject_name:10s} | {summary:15s} | {debit_val:10.2f} | {credit_val:10.2f}")
    
    print("  " + "-" * 90)
    print(f"  借方合计: {total_debit:.2f}")
    print(f"  贷方合计: {total_credit:.2f}")
    print(f"  差额: {abs(total_debit - total_credit):.2f}")
    
    if abs(total_debit - total_credit) < 0.01:
        print("  ✅ 借贷平衡")
    else:
        print("  ❌ 借贷不平衡")
    
    print()
    
    # 3. 检查其他几个凭证
    print("4. 抽查其他凭证:")
    cursor.execute("SELECT voucher_no FROM voucher_main WHERE voucher_no != 11 ORDER BY voucher_no LIMIT 5")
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
        
        status = "✅" if detail_count == distinct_id_count else "❌"
        balance_status = "✅" if abs(debit_total - credit_total) < 0.01 else "❌"
        
        print(f"  凭证 {voucher_no:2d}: {detail_count:2d}行分录, {distinct_id_count:2d}个唯一ID {status} 借={debit_total:10.2f} 贷={credit_total:10.2f} {balance_status}")
    
    print()
    
    # 4. 检查显示逻辑问题
    print("5. 检查可能的显示逻辑问题:")
    print("  如果数据正确但显示仍然有问题，可能是以下原因:")
    print("  a) 程序缓存了旧数据 - 重启财务系统")
    print("  b) 显示逻辑有bug - 检查get_voucher_detail函数")
    print("  c) 表格渲染问题 - 检查show_voucher_detail函数")
    
    # 模拟get_voucher_detail函数的实际查询
    print()
    print("6. 模拟get_voucher_detail函数查询:")
    voucher_no = 11
    cursor.execute("""
        SELECT d.*, s.subject_name
        FROM voucher_detail d
        LEFT JOIN base_subject s ON d.subject_code = s.subject_code
        WHERE d.voucher_no = ?
        ORDER BY d.id
    """, (voucher_no,))
    
    simulated_details = cursor.fetchall()
    print(f"  凭证{voucher_no}的get_voucher_detail查询返回 {len(simulated_details)} 行")
    
    # 检查是否有完全相同的行（除了ID）
    print("  检查重复内容（忽略ID）:")
    content_set = set()
    duplicate_content = 0
    
    for row in simulated_details:
        # 创建内容的哈希（排除ID）
        id_val, voucher_no, subject_code, summary, debit, credit, subject_name = row
        content_key = (voucher_no, subject_code, summary, debit, credit)
        
        if content_key in content_set:
            duplicate_content += 1
            print(f"    ❌ 发现重复内容: 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
        else:
            content_set.add(content_key)
    
    if duplicate_content == 0:
        print("    ✅ 没有重复内容")
    
    conn.close()
    
    print()
    print("=" * 80)
    print("总结:")
    print("1. 如果ID唯一性验证通过，数据层面的问题已解决")
    print("2. 如果显示仍然有问题，可能是程序缓存或显示逻辑问题")
    print("3. 建议重启财务系统后重新测试")
    print("=" * 80)

if __name__ == "__main__":
    verify_and_show_detail()
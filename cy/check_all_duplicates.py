cd #!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库中所有重复分录（包括历史数据）
"""

import os
import sys
import sqlite3

def check_all_duplicates():
    """检查数据库中所有重复分录"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件不存在: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print(f"{'='*80}")
    print("检查数据库中所有重复分录")
    print(f"{'='*80}")
    
    # 1. 检查总记录数
    cursor.execute("SELECT COUNT(*) FROM voucher_detail")
    total_rows = cursor.fetchone()[0]
    print(f"1. voucher_detail表总记录数: {total_rows}")
    
    # 2. 检查唯一记录数 - SQLite不支持COUNT(DISTINCT col1, col2, ...)语法
    # 使用子查询替代
    cursor.execute("""
        SELECT COUNT(*) FROM (
            SELECT DISTINCT voucher_no, subject_code, summary, debit, credit 
            FROM voucher_detail
        )
    """)
    unique_rows = cursor.fetchone()[0]
    print(f"2. 唯一记录数: {unique_rows}")
    
    # 3. 计算重复记录数
    duplicate_rows = total_rows - unique_rows
    print(f"3. 重复记录数: {duplicate_rows}")
    
    if duplicate_rows > 0:
        print(f"\n❌ 发现 {duplicate_rows} 行重复记录 ({duplicate_rows/total_rows*100:.1f}%)")
    else:
        print(f"\n✅ 没有发现重复记录")
    
    # 4. 详细检查重复分组
    cursor.execute("""
        SELECT voucher_no, subject_code, summary, debit, credit, COUNT(*) as dup_count
        FROM voucher_detail 
        GROUP BY voucher_no, subject_code, summary, debit, credit
        HAVING COUNT(*) > 1
        ORDER BY dup_count DESC, voucher_no
    """)
    
    duplicates = cursor.fetchall()
    
    if duplicates:
        print(f"\n4. 详细重复分组 ({len(duplicates)} 组):")
        for voucher_no, subject_code, summary, debit, credit, dup_count in duplicates:
            print(f"   凭证{voucher_no}: 科目{subject_code}, 摘要='{summary}', 借={debit}, 贷={credit} - 重复{dup_count}次")
            
            # 显示重复行的ID
            cursor.execute("""
                SELECT id FROM voucher_detail 
                WHERE voucher_no=? AND subject_code=? AND summary=? AND debit=? AND credit=?
                ORDER BY id
            """, (voucher_no, subject_code, summary, debit, credit))
            
            ids = [str(row[0]) for row in cursor.fetchall()]
            print(f"      ID: {', '.join(ids)}")
    
    # 5. 按凭证号统计
    print(f"\n5. 按凭证号统计:")
    cursor.execute("""
        SELECT voucher_no, COUNT(*) as total, 
               COUNT(DISTINCT subject_code, summary, debit, credit) as unique_count
        FROM voucher_detail 
        GROUP BY voucher_no
        HAVING total != unique_count
        ORDER BY voucher_no
    """)
    
    problem_vouchers = cursor.fetchall()
    
    if problem_vouchers:
        print(f"   有问题的凭证 ({len(problem_vouchers)} 个):")
        for voucher_no, total, unique_count in problem_vouchers:
            duplicate_count = total - unique_count
            print(f"     凭证{voucher_no}: 总数={total}, 唯一数={unique_count}, 重复数={duplicate_count}")
    else:
        print(f"   所有凭证都没有重复分录")
    
    # 6. 检查voucher_main表
    print(f"\n6. 检查voucher_main表:")
    cursor.execute("SELECT COUNT(*) FROM voucher_main")
    main_count = cursor.fetchone()[0]
    print(f"   voucher_main表记录数: {main_count}")
    
    # 7. 检查凭证号范围
    cursor.execute("SELECT MIN(voucher_no), MAX(voucher_no) FROM voucher_main")
    min_no, max_no = cursor.fetchone()
    print(f"   凭证号范围: {min_no} 到 {max_no}")
    
    # 8. 检查是否有凭证在main表但不在detail表
    cursor.execute("""
        SELECT m.voucher_no 
        FROM voucher_main m
        LEFT JOIN voucher_detail d ON m.voucher_no = d.voucher_no
        WHERE d.voucher_no IS NULL
    """)
    
    missing_details = cursor.fetchall()
    if missing_details:
        print(f"\n⚠️  有 {len(missing_details)} 个凭证在main表但不在detail表:")
        for row in missing_details:
            print(f"   凭证{row[0]}")
    
    # 9. 检查是否有凭证在detail表但不在main表
    cursor.execute("""
        SELECT DISTINCT d.voucher_no 
        FROM voucher_detail d
        LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
        WHERE m.voucher_no IS NULL
    """)
    
    missing_main = cursor.fetchall()
    if missing_main:
        print(f"\n⚠️  有 {len(missing_main)} 个凭证在detail表但不在main表:")
        for row in missing_main:
            print(f"   凭证{row[0]}")
    
    conn.close()
    
    print(f"\n{'='*80}")
    print("总结")
    print(f"{'='*80}")
    
    if duplicate_rows == 0:
        print("✅ 数据库中没有发现重复分录")
        print("\n可能的问题:")
        print("1. 用户查看的是其他数据源（如备份数据库、历史数据）")
        print("2. 用户界面显示有误（查询语句问题、UI渲染问题）")
        print("3. 用户误解了数据显示（如汇总行、统计信息）")
        print("4. 有其他数据库文件（如cy_finance.db.bak、test.db等）")
    else:
        print(f"❌ 发现 {duplicate_rows} 行重复分录")
        print(f"\n建议运行清理脚本:")
        print("python clean_duplicate_voucher_details.py")
        print("python auto_fix_id_duplicates.py")
    
    return duplicate_rows == 0

def check_other_databases():
    """检查是否有其他数据库文件"""
    print(f"\n{'='*80}")
    print("检查其他数据库文件")
    print(f"{'='*80}")
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    db_files = []
    for file in os.listdir(current_dir):
        if file.endswith('.db') or file.endswith('.db.bak') or file.endswith('.sqlite'):
            db_files.append(file)
    
    if db_files:
        print(f"发现数据库文件 ({len(db_files)} 个):")
        for db_file in db_files:
            file_path = os.path.join(current_dir, db_file)
            size_kb = os.path.getsize(file_path) / 1024
            print(f"  {db_file} ({size_kb:.1f} KB)")
    else:
        print("未发现其他数据库文件")
    
    return db_files

def main():
    """主函数"""
    try:
        # 检查主数据库
        db_clean = check_all_duplicates()
        
        # 检查其他数据库文件
        other_dbs = check_other_databases()
        
        print(f"\n{'='*80}")
        print("建议操作")
        print(f"{'='*80}")
        
        if db_clean:
            print("1. 检查用户界面如何显示数据")
            print("   运行应用程序，查看凭证详情，截图显示'乱加分录行'")
            print("\n2. 检查查询语句")
            print("   查看main.py中的get_voucher_detail函数")
            print("\n3. 检查是否有其他数据源")
            print("   查看应用程序是否连接了其他数据库")
        else:
            print("1. 清理重复数据:")
            print("   python clean_duplicate_voucher_details.py")
            print("\n2. 修复ID序列:")
            print("   python auto_fix_id_duplicates.py")
        
        return db_clean
        
    except Exception as e:
        print(f"\n❌ 检查过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 脚本执行失败: {e}")
        sys.exit(1)
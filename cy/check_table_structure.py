#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库表结构
"""

import sqlite3
import os
import sys

def check_table_structure():
    """检查数据库表结构"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")
    output_file = "table_structure.txt"
    
    # 重定向输出到文件
    original_stdout = sys.stdout
    
    with open(output_file, 'w', encoding='utf-8') as f:
        sys.stdout = f
        
        try:
            if not os.path.exists(db_path):
                print(f"❌ 数据库文件不存在: {db_path}")
                return False
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            print("=" * 80)
            print(f"          数据库表结构检查")
            print("=" * 80)
            
            # 获取所有表
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            print(f"数据库中的表 ({len(tables)} 个):")
            for table in tables:
                print(f"  - {table[0]}")
            print()
            
            # 检查关键表的结构
            key_tables = ['voucher_main', 'voucher_detail', 'base_subject']
            
            for table_name in key_tables:
                print(f"表: {table_name}")
                
                # 获取表结构
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                
                if not columns:
                    print(f"  ❌ 表不存在")
                    continue
                
                print(f"  列结构 ({len(columns)} 列):")
                for col in columns:
                    col_id, col_name, col_type, not_null, default_val, pk = col
                    pk_str = "PRIMARY KEY" if pk else ""
                    not_null_str = "NOT NULL" if not_null else ""
                    print(f"    {col_id:2d}. {col_name:20s} {col_type:15s} {not_null_str:10s} {pk_str:15s} 默认值: {default_val}")
                
                # 获取索引信息
                cursor.execute(f"PRAGMA index_list({table_name})")
                indexes = cursor.fetchall()
                
                if indexes:
                    print(f"  索引 ({len(indexes)} 个):")
                    for idx in indexes:
                        idx_seq, idx_name, unique = idx
                        unique_str = "UNIQUE" if unique else ""
                        print(f"    - {idx_name} {unique_str}")
                        
                        # 获取索引列
                        cursor.execute(f"PRAGMA index_info({idx_name})")
                        idx_cols = cursor.fetchall()
                        if idx_cols:
                            col_names = [col[2] for col in idx_cols]
                            print(f"      列: {', '.join(col_names)}")
                
                # 获取外键信息
                cursor.execute(f"PRAGMA foreign_key_list({table_name})")
                fks = cursor.fetchall()
                
                if fks:
                    print(f"  外键约束 ({len(fks)} 个):")
                    for fk in fks:
                        id, seq, table, from_col, to_col, on_update, on_delete, match = fk
                        print(f"    - {from_col} -> {table}.{to_col} (更新: {on_update}, 删除: {on_delete})")
                
                print()
            
            # 检查voucher_detail表的详细问题
            print("=" * 80)
            print("voucher_detail表详细检查:")
            print("=" * 80)
            
            # 检查ID重复问题
            cursor.execute("""
                SELECT id, COUNT(*) as count 
                FROM voucher_detail 
                GROUP BY id 
                HAVING COUNT(*) > 1
                ORDER BY count DESC
            """)
            
            duplicate_ids = cursor.fetchall()
            
            if duplicate_ids:
                print(f"发现 {len(duplicate_ids)} 个重复的ID:")
                for dup_id, count in duplicate_ids:
                    print(f"  ID {dup_id}: 重复 {count} 次")
                    
                    # 显示该ID的所有记录
                    cursor.execute("SELECT voucher_no, subject_code, summary, debit, credit FROM voucher_detail WHERE id = ?", (dup_id,))
                    records = cursor.fetchall()
                    
                    for i, record in enumerate(records, 1):
                        voucher_no, subject_code, summary, debit, credit = record
                        print(f"    记录{i}: 凭证号={voucher_no}, 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
            else:
                print("✅ 没有重复的ID")
            
            print()
            
            # 检查凭证11的ID问题
            print("凭证11的ID详细检查:")
            cursor.execute("SELECT id, voucher_no, subject_code, summary, debit, credit FROM voucher_detail WHERE voucher_no = 11 ORDER BY id")
            records_11 = cursor.fetchall()
            
            print(f"凭证11有 {len(records_11)} 条记录:")
            
            id_counts = {}
            for record in records_11:
                id_val = record[0]
                id_counts[id_val] = id_counts.get(id_val, 0) + 1
            
            for id_val, count in id_counts.items():
                print(f"  ID {id_val}: {count} 条记录")
            
            # 显示每个ID的记录
            for id_val in sorted(id_counts.keys()):
                cursor.execute("SELECT subject_code, summary, debit, credit FROM voucher_detail WHERE voucher_no = 11 AND id = ?", (id_val,))
                id_records = cursor.fetchall()
                
                if len(id_records) > 1:
                    print(f"  ID {id_val} 的 {len(id_records)} 条记录:")
                    for i, record in enumerate(id_records, 1):
                        subject_code, summary, debit, credit = record
                        print(f"    记录{i}: 科目={subject_code}, 摘要={summary}, 借={debit}, 贷={credit}")
            
            conn.close()
            
            print()
            print("=" * 80)
            print("分析:")
            print("如果ID有重复，说明数据库表的主键约束可能被绕过，或者插入逻辑有问题。")
            print("这可能是导入时使用了错误的事务处理或并发插入导致的。")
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
    print("开始检查数据库表结构...")
    result = check_table_structure()
    if result:
        print("检查完成，结果已保存到 table_structure.txt")
    else:
        print("检查失败")
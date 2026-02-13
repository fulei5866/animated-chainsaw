#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证invoice表中invoice_number字段的约束
"""

import sqlite3
import os

def verify_constraints():
    """验证invoice_number字段的约束"""
    db_path = 'cy_finance.db'
    
    if not os.path.exists(db_path):
        print(f"❌ 数据库文件 {db_path} 不存在")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. 检查表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoice'")
        if not cursor.fetchone():
            print("❌ invoice表不存在")
            return False
        
        print("✅ invoice表存在")
        
        # 2. 检查字段约束
        cursor.execute('PRAGMA table_info(invoice)')
        columns = cursor.fetchall()
        
        print("\n📋 invoice表字段约束检查:")
        print("-" * 70)
        print(f"{'字段名':<20} {'类型':<15} {'非空':<8} {'主键':<8} {'默认值':<15}")
        print("-" * 70)
        
        invoice_number_found = False
        invoice_number_notnull = False
        
        for col in columns:
            col_id, name, type_, notnull, default_value, pk = col
            notnull_str = "NOT NULL" if notnull else "NULL"
            pk_str = "PRIMARY KEY" if pk else ""
            default_str = str(default_value) if default_value else ""
            
            print(f"{name:<20} {type_:<15} {notnull_str:<8} {pk_str:<8} {default_str:<15}")
            
            if name == 'invoice_number':
                invoice_number_found = True
                invoice_number_notnull = bool(notnull)
        
        print("-" * 70)
        
        # 3. 检查UNIQUE约束
        print("\n🔍 检查UNIQUE约束:")
        
        # 检查索引
        cursor.execute("""
            SELECT il.name, ii.name, il.unique 
            FROM sqlite_master AS m
            JOIN pragma_index_list(m.name) AS il
            JOIN pragma_index_info(il.name) AS ii
            WHERE m.type = 'table' 
            AND m.name = 'invoice'
            AND ii.name = 'invoice_number'
        """)
        
        unique_indexes = cursor.fetchall()
        
        if unique_indexes:
            print("✅ 找到invoice_number字段的索引:")
            for idx in unique_indexes:
                idx_name, col_name, is_unique = idx
                unique_str = "UNIQUE" if is_unique else "NON-UNIQUE"
                print(f"  索引名: {idx_name}, 字段: {col_name}, 类型: {unique_str}")
        else:
            # 检查表定义中的UNIQUE约束
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='invoice'")
            table_sql = cursor.fetchone()[0]
            
            if 'invoice_number TEXT NOT NULL UNIQUE' in table_sql or '"invoice_number" TEXT NOT NULL UNIQUE' in table_sql:
                print("✅ 表定义中包含invoice_number TEXT NOT NULL UNIQUE")
            else:
                print("⚠️ 未找到明确的UNIQUE约束，检查表定义:")
                print(f"  {table_sql}")
        
        # 4. 测试NOT NULL约束
        print("\n🧪 测试NOT NULL约束:")
        try:
            # 尝试插入NULL值
            cursor.execute("INSERT INTO invoice (invoice_number) VALUES (NULL)")
            print("❌ 可以插入NULL值，NOT NULL约束未生效")
            conn.rollback()
        except sqlite3.IntegrityError as e:
            if 'NOT NULL' in str(e):
                print("✅ NOT NULL约束生效: 无法插入NULL值")
            else:
                print(f"⚠️ 其他完整性错误: {e}")
            conn.rollback()
        except Exception as e:
            print(f"⚠️ 测试错误: {e}")
            conn.rollback()
        
        # 5. 测试UNIQUE约束
        print("\n🧪 测试UNIQUE约束:")
        
        # 获取一个现有的invoice_number
        cursor.execute("SELECT invoice_number FROM invoice WHERE invoice_number != '' LIMIT 1")
        existing_number = cursor.fetchone()
        
        if existing_number:
            existing_value = existing_number[0]
            print(f"  使用现有值测试: {existing_value}")
            
            try:
                # 尝试插入重复值
                cursor.execute("INSERT INTO invoice (invoice_number) VALUES (?)", (existing_value,))
                print("❌ 可以插入重复值，UNIQUE约束未生效")
                conn.rollback()
            except sqlite3.IntegrityError as e:
                if 'UNIQUE' in str(e) or 'unique' in str(e).lower():
                    print("✅ UNIQUE约束生效: 无法插入重复值")
                else:
                    print(f"⚠️ 其他完整性错误: {e}")
                conn.rollback()
            except Exception as e:
                print(f"⚠️ 测试错误: {e}")
                conn.rollback()
        else:
            print("⚠️ 没有非空invoice_number值可用于测试UNIQUE约束")
        
        # 6. 总结
        print("\n📊 验证总结:")
        print("-" * 40)
        
        if invoice_number_found:
            print(f"✅ invoice_number字段存在")
            if invoice_number_notnull:
                print(f"✅ invoice_number字段具有NOT NULL约束")
            else:
                print(f"❌ invoice_number字段缺少NOT NULL约束")
        else:
            print(f"❌ invoice_number字段不存在")
        
        conn.close()
        
        return invoice_number_found and invoice_number_notnull
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("验证invoice_number字段约束")
    print("=" * 60)
    
    if verify_constraints():
        print("\n" + "=" * 60)
        print("✅ 验证通过: invoice_number字段约束正确")
    else:
        print("\n" + "=" * 60)
        print("❌ 验证失败: invoice_number字段约束有问题")
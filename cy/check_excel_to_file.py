#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查凭证导入模板.xlsx文件的内容并输出到文件
"""

import pandas as pd
import os
import sys

def check_excel_to_file():
    """检查Excel模板文件并输出到文件"""
    excel_path = "凭证导入模板.xlsx"
    output_file = "excel_check_result.txt"
    
    # 重定向输出到文件
    original_stdout = sys.stdout
    
    with open(output_file, 'w', encoding='utf-8') as f:
        sys.stdout = f
        
        try:
            if not os.path.exists(excel_path):
                print(f"❌ Excel文件不存在: {excel_path}")
                return False
            
            # 读取Excel文件
            df = pd.read_excel(excel_path)
            
            print("=" * 80)
            print(f"          检查Excel模板文件")
            print("=" * 80)
            print(f"文件: {excel_path}")
            print(f"总行数: {len(df)}")
            print(f"列名: {list(df.columns)}")
            print()
            
            # 显示数据概览
            print("数据概览:")
            print(df.head(50).to_string())
            print()
            
            # 按凭证号分组统计
            print("按凭证号分组统计:")
            voucher_groups = df.groupby("凭证号")
            
            for voucher_no, group in voucher_groups:
                print(f"\n凭证号 {voucher_no}: {len(group)} 行")
                
                # 检查该凭证是否有重复行
                duplicate_rows = group[group.duplicated()]
                if len(duplicate_rows) > 0:
                    print(f"  ⚠️  发现 {len(duplicate_rows)} 行重复数据")
                
                # 显示该凭证的所有行
                for i, (_, row) in enumerate(group.iterrows(), 1):
                    date_val = row.get('凭证日期', '')
                    if hasattr(date_val, 'strftime'):
                        date_val = date_val.strftime('%Y-%m-%d')
                    
                    subject = row.get('科目', '')
                    summary = row.get('摘要', '')
                    debit = row.get('借方金额', 0)
                    credit = row.get('贷方金额', 0)
                    
                    print(f"  行{i}: 日期={date_val}, 科目={subject}, 摘要={summary}, 借={debit}, 贷={credit}")
            
            # 检查所有重复行
            print("\n" + "=" * 80)
            print("重复行检查:")
            all_duplicates = df[df.duplicated(keep=False)]  # 标记所有重复行
            if len(all_duplicates) > 0:
                print(f"发现 {len(all_duplicates)} 行重复数据（包括所有重复项）:")
                
                # 按凭证号分组显示重复行
                dup_groups = all_duplicates.groupby("凭证号")
                for voucher_no, group in dup_groups:
                    print(f"\n凭证号 {voucher_no} 的重复行:")
                    print(group.to_string())
            else:
                print("未发现重复数据")
            
            # 检查凭证11的详细数据
            print("\n" + "=" * 80)
            print("凭证11的详细检查:")
            voucher_11_data = df[df["凭证号"] == 11]
            print(f"凭证11有 {len(voucher_11_data)} 行数据")
            
            if len(voucher_11_data) > 0:
                print("凭证11的所有行:")
                for i, (_, row) in enumerate(voucher_11_data.iterrows(), 1):
                    date_val = row.get('凭证日期', '')
                    if hasattr(date_val, 'strftime'):
                        date_val = date_val.strftime('%Y-%m-%d')
                    
                    subject = row.get('科目', '')
                    summary = row.get('摘要', '')
                    debit = row.get('借方金额', 0)
                    credit = row.get('贷方金额', 0)
                    
                    print(f"  行{i}: 日期={date_val}, 科目={subject}, 摘要={summary}, 借={debit}, 贷={credit}")
                
                # 检查凭证11是否有重复
                dup_11 = voucher_11_data[voucher_11_data.duplicated()]
                if len(dup_11) > 0:
                    print(f"\n⚠️  凭证11有 {len(dup_11)} 行重复数据")
                else:
                    print(f"\n✅ 凭证11没有重复数据")
            
            print("\n" + "=" * 80)
            print("分析:")
            print("如果Excel文件中没有重复数据，但数据库中有重复，问题可能出在导入逻辑上。")
            print("如果Excel文件中就有重复数据，那么需要清理Excel文件。")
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
    print("开始检查Excel模板文件...")
    result = check_excel_to_file()
    if result:
        print("检查完成，结果已保存到 excel_check_result.txt")
    else:
        print("检查失败")
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查凭证导入模板.xlsx文件的内容
"""

import pandas as pd
import os

def check_excel_template():
    """检查Excel模板文件"""
    excel_path = "凭证导入模板.xlsx"
    
    if not os.path.exists(excel_path):
        print(f"❌ Excel文件不存在: {excel_path}")
        return False
    
    try:
        # 读取Excel文件
        df = pd.read_excel(excel_path)
        
        print("=" * 80)
        print(f"          检查Excel模板文件")
        print("=" * 80)
        print(f"文件: {excel_path}")
        print(f"总行数: {len(df)}")
        print(f"列名: {list(df.columns)}")
        print()
        
        # 显示前20行数据
        print("前20行数据:")
        print(df.head(20).to_string())
        print()
        
        # 按凭证号分组统计
        print("按凭证号分组统计:")
        voucher_groups = df.groupby("凭证号")
        for voucher_no, group in voucher_groups:
            print(f"  凭证号 {voucher_no}: {len(group)} 行")
            # 显示该凭证的前几行
            print(f"    前3行:")
            for i, (_, row) in enumerate(group.head(3).iterrows(), 1):
                print(f"      行{i}: 日期={row.get('凭证日期', '')}, 科目={row.get('科目', '')}, "
                      f"摘要={row.get('摘要', '')}, 借={row.get('借方金额', 0)}, 贷={row.get('贷方金额', 0)}")
            print()
        
        # 检查重复行
        print("重复行检查:")
        duplicate_rows = df[df.duplicated()]
        print(f"  发现 {len(duplicate_rows)} 行完全重复的数据")
        if len(duplicate_rows) > 0:
            print("  重复行示例:")
            print(duplicate_rows.head(5).to_string())
        print()
        
        # 检查凭证11的数据
        print("凭证11的详细数据:")
        voucher_11_data = df[df["凭证号"] == 11]
        print(f"  凭证11有 {len(voucher_11_data)} 行数据")
        if len(voucher_11_data) > 0:
            print(voucher_11_data.to_string())
        
        print("=" * 80)
        return True
        
    except Exception as e:
        print(f"❌ 检查过程中发生错误: {e}")
        return False

if __name__ == "__main__":
    check_excel_template()
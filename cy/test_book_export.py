#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本：验证账簿查询导出Excel功能
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os

# 添加当前目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_book_export():
    """测试账簿查询导出功能"""
    print("=" * 80)
    print("账簿查询导出Excel功能测试")
    print("=" * 80)
    
    # 检查main.py文件
    main_file = "main.py"
    if not os.path.exists(main_file):
        print(f"❌ 错误：找不到{main_file}文件")
        return
    
    # 检查导出方法是否存在
    with open(main_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查关键方法
    methods_to_check = [
        ("create_book_ui", "创建账簿查询界面"),
        ("switch_to_book", "切换到账簿界面"),
        ("export_detail_excel", "导出科目明细账"),
        ("export_balance_excel", "导出科目余额表"),
        ("query_detail_book", "查询科目明细账"),
        ("query_balance_book", "查询科目余额表"),
    ]
    
    print("\n📋 方法检查：")
    for method, desc in methods_to_check:
        if f"def {method}" in content:
            print(f"  ✅ {desc}方法存在")
        else:
            print(f"  ❌ {desc}方法不存在")
    
    # 检查按钮添加
    print("\n📋 按钮检查：")
    if 'ttk.Button(d_filter_frame, text="导出Excel"' in content:
        print("  ✅ 科目明细账导出按钮已添加")
    else:
        print("  ❌ 科目明细账导出按钮未添加")
    
    if 'ttk.Button(b_filter_frame, text="导出Excel"' in content:
        print("  ✅ 科目余额表导出按钮已添加")
    else:
        print("  ❌ 科目余额表导出按钮未添加")
    
    # 检查菜单项
    print("\n📋 菜单检查：")
    if 'query_menu.add_command(label="科目明细账"' in content:
        print("  ✅ 科目明细账菜单项存在")
    else:
        print("  ❌ 科目明细账菜单项不存在")
    
    if 'query_menu.add_command(label="科目余额表"' in content:
        print("  ✅ 科目余额表菜单项存在")
    else:
        print("  ❌ 科目余额表菜单项不存在")
    
    # 使用说明
    print("\n" + "=" * 80)
    print("使用说明：")
    print("=" * 80)
    print("1. 启动财务系统：运行 main.py")
    print("2. 登录系统：使用默认账户 admin / 123456")
    print("3. 进入账簿查询界面：")
    print("   - 点击顶部菜单栏的【数据查询】")
    print("   - 选择【科目明细账】或【科目余额表】")
    print("4. 查询数据：")
    print("   - 选择查询条件（科目、日期范围）")
    print("   - 点击【查询】按钮")
    print("5. 导出Excel：")
    print("   - 查询数据后，点击【导出Excel】按钮")
    print("   - 选择保存位置和文件名")
    print("   - 系统将生成Excel文件")
    print("\n注意：")
    print("- 导出按钮位于查询按钮旁边")
    print("- 需要先查询数据才能导出")
    print("- 需要openpyxl库支持（如未安装会提示）")
    print("=" * 80)

if __name__ == "__main__":
    test_book_export()
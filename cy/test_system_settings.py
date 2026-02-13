#!/usr/bin/env python3
# test_system_settings.py
# 测试系统设置窗口是否能正常打开

import tkinter as tk
from tkinter import ttk
import sys
import os

# 添加当前目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入必要的模块
try:
    # 导入main.py中的必要函数和类
    from main import SystemSettingsWindow, get_db_conn, DB_PATH
    
    # 创建主窗口
    root = tk.Tk()
    root.title("测试系统设置窗口")
    root.geometry("400x300")
    
    # 隐藏主窗口
    root.withdraw()
    
    # 测试数据库连接
    print("测试数据库连接...")
    try:
        conn = get_db_conn()
        if conn:
            print("✅ 数据库连接成功")
            conn.close()
        else:
            print("❌ 数据库连接失败")
    except Exception as e:
        print(f"❌ 数据库连接错误: {e}")
    
    # 测试系统设置窗口
    print("\n测试系统设置窗口...")
    try:
        # 创建系统设置窗口
        settings_window = SystemSettingsWindow(root)
        
        # 检查窗口是否创建成功
        if settings_window:
            print("✅ 系统设置窗口创建成功")
            
            # 检查窗口标题
            title = settings_window.title()
            print(f"✅ 窗口标题: {title}")
            
            # 检查Notebook是否存在
            notebook = None
            for child in settings_window.winfo_children():
                if isinstance(child, ttk.Notebook):
                    notebook = child
                    break
            
            if notebook:
                print("✅ Notebook找到")
                # 检查标签页
                tabs = notebook.tabs()
                print(f"✅ 找到 {len(tabs)} 个标签页")
                for i, tab in enumerate(tabs):
                    tab_text = notebook.tab(tab, "text")
                    print(f"  标签页 {i+1}: {tab_text}")
            else:
                print("❌ Notebook未找到")
            
            # 显示窗口
            settings_window.deiconify()
            
            print("\n✅ 测试成功！系统设置窗口可以正常打开。")
            print("请检查窗口是否显示正常，然后关闭窗口继续。")
            
            # 运行主循环
            root.mainloop()
        else:
            print("❌ 系统设置窗口创建失败")
            
    except Exception as e:
        print(f"❌ 系统设置窗口创建失败: {e}")
        import traceback
        traceback.print_exc()
        
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"❌ 测试失败: {e}")
    import traceback
    traceback.print_exc()
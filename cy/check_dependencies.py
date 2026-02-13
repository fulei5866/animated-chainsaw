#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
依赖检查脚本 - 验证财务系统所需的所有Python包
"""

import sys
import importlib

# 必需的核心依赖
REQUIRED_PACKAGES = [
    "pymysql",      # MySQL数据库连接
    "aip",          # 百度AI平台SDK
    "tkinter",      # GUI界面
    "PIL",          # 图像处理（可选）
    "openpyxl",     # Excel处理（可选）
]

def check_dependency(package_name):
    """检查单个依赖包是否可用"""
    try:
        importlib.import_module(package_name)
        return True, f"✅ {package_name} 已安装"
    except ImportError:
        return False, f"❌ {package_name} 未安装"

def main():
    """主检查函数"""
    print("=" * 50)
    print("长缨财务系统 - 依赖包检查")
    print("=" * 50)
    
    all_ok = True
    results = []
    
    for package in REQUIRED_PACKAGES:
        success, message = check_dependency(package)
        results.append(message)
        if not success:
            all_ok = False
    
    print("\n".join(results))
    print("=" * 50)
    
    if all_ok:
        print("✅ 所有必需依赖包已安装，系统可以正常运行")
    else:
        print("❌ 缺少必需依赖包，请使用以下命令安装：")
        print("pip install pymysql baidu-aip")
        print("\n对于GUI相关依赖，请确保已安装：")
        print("pip install pillow openpyxl")
    
    return all_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

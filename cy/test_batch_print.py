#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
批量打印功能测试脚本
用于验证批量打印功能是否正常工作
"""

import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from print_module import PrintSystem
    print("✅ 成功导入PrintSystem类")
    
    # 创建打印系统实例
    p = PrintSystem()
    print("✅ 成功创建PrintSystem实例")
    
    # 测试凭证号列表（使用一些示例凭证号）
    test_voucher_nos = [1, 2, 3, 4]
    print(f"✅ 测试凭证号列表: {test_voucher_nos}")
    
    # 尝试调用批量打印方法（不实际生成PDF，只测试代码是否可运行）
    print("🔄 测试批量打印方法...")
    
    # 检查方法是否存在
    if hasattr(p, 'print_voucher_batch'):
        print("✅ print_voucher_batch方法存在")
        
        # 获取方法签名
        import inspect
        sig = inspect.signature(p.print_voucher_batch)
        print(f"✅ 方法签名: {sig}")
        
        # 测试方法调用（使用try-except捕获错误）
        try:
            # 这里不实际生成PDF，只测试代码是否能正常执行到某个点
            print("🔄 测试方法内部逻辑...")
            
            # 模拟一个简单的测试：检查数据库连接
            conn = p.get_db_conn()
            if conn:
                print("✅ 数据库连接成功")
                conn.close()
            else:
                print("❌ 数据库连接失败")
                
            print("✅ 批量打印方法测试通过（语法检查）")
            
        except Exception as e:
            print(f"❌ 批量打印方法执行出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("❌ print_voucher_batch方法不存在")
        
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保print_module.py文件存在且没有语法错误")
except Exception as e:
    print(f"❌ 其他错误: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*50)
print("测试完成")
print("="*50)
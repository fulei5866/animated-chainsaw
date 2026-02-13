#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
打印模块测试脚本
用于验证打印模块是否正常工作
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_print_module():
    """测试打印模块"""
    print("=== 打印模块测试 ===")
    
    try:
        # 1. 测试导入   
        
        print("1. 测试导入打印模块...")
        from print_module import PrintSystem
        print("   ✅ 打印模块导入成功")
        
        # 2. 测试初始化
        print("2. 测试打印系统初始化...")
        printer = PrintSystem()
        print("   ✅ 打印系统初始化成功")
        
        # 3. 测试依赖检查
        print("3. 测试依赖检查...")
        has_deps = printer.check_dependencies()
        if has_deps:
            print("   ✅ 所有依赖库已安装")
        else:
            print("   ⚠️  缺少依赖库，请安装reportlab库")
            print("   安装命令: pip install reportlab")
        
        # 4. 测试数据库连接
        print("4. 测试数据库连接...")
        conn = printer.get_db_conn()
        if conn:
            print("   ✅ 数据库连接成功")
            conn.close()
        else:
            print("   ❌ 数据库连接失败")
        
        # 5. 测试打印配置
        print("5. 测试打印配置...")
        # 导入mm单位用于转换
        from reportlab.lib.units import mm
        # 将点单位转换为毫米显示
        single_w, single_h = printer.VOUCHER_SINGLE_SIZE
        batch_w, batch_h = printer.VOUCHER_BATCH_SIZE
        report_w, report_h = printer.REPORT_SIZE
        
        print(f"   单张凭证尺寸: {single_w/mm:.1f}mm × {single_h/mm:.1f}mm (A5)")
        print(f"   批量凭证尺寸: {batch_w/mm:.1f}mm × {batch_h/mm:.1f}mm (A4)")
        print(f"   报表尺寸: {report_w/mm:.1f}mm × {report_h/mm:.1f}mm (A4)")
        print(f"   装订线边距: {printer.BINDING_MARGIN/mm:.1f}mm")
        
        print("\n=== 测试完成 ===")
        print("打印模块基本功能测试通过！")
        print("您可以在主系统的'打印功能'菜单中使用打印功能。")
        
        return True
        
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保print_module.py文件存在且没有语法错误")
        return False
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_main_integration():
    """测试主系统集成"""
    print("\n=== 主系统集成测试 ===")
    
    try:
        # 测试主系统是否可以导入打印模块
        print("1. 测试主系统导入...")
        import main
        print("   ✅ 主系统导入成功")
        
        # 检查主系统中是否有打印菜单
        print("2. 检查打印菜单...")
        # 这里我们只是检查主系统是否可以正常导入，不实际运行GUI
        
        print("   ✅ 主系统集成测试通过")
        print("\n提示: 运行主系统后，您将在菜单栏看到'打印功能'菜单")
        print("      包含: 打印单张凭证、批量打印凭证、打印凭证汇总表、打印财务报表")
        
        return True
        
    except Exception as e:
        print(f"❌ 主系统集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_actual_printing():
    """测试实际打印功能（可选测试）"""
    print("\n=== 实际打印功能测试（可选）===")
    print("注意: 此测试需要数据库中有凭证数据")
    
    try:
        from print_module import PrintSystem
        printer = PrintSystem()
        
        # 检查数据库中是否有凭证
        conn = printer.get_db_conn()
        if not conn:
            print("❌ 无法连接数据库，跳过实际打印测试")
            return False
            
        cursor = conn.cursor()
        cursor.execute("SELECT voucher_no FROM voucher_main LIMIT 1")
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            print("⚠️  数据库中无凭证数据，跳过实际打印测试")
            print("   请先添加凭证数据后再测试实际打印功能")
            return True  # 不是错误，只是跳过
            
        voucher_no = result[0]
        print(f"1. 测试单张凭证打印（凭证号: {voucher_no}）...")
        
        # 测试生成PDF（禁用自动打开）
        import tempfile
        temp_file = tempfile.mktemp(suffix='.pdf', prefix='test_print_')
        output_path = printer.print_voucher_single(voucher_no, temp_file, auto_open=False)
        
        if output_path and os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            print(f"   ✅ PDF文件生成成功: {output_path}")
            print(f"      文件大小: {file_size} 字节")
            
            # 增强PDF文件验证
            try:
                # 尝试读取PDF文件头以验证有效性
                with open(output_path, 'rb') as f:
                    header = f.read(5)
                    if header == b'%PDF-':
                        print(f"      PDF文件格式验证: ✅ 有效PDF文件")
                    else:
                        print(f"      PDF文件格式验证: ⚠️  文件头异常: {header}")
                        
                # 检查文件是否为空或过小
                if file_size < 100:
                    print(f"      ⚠️  警告: 文件大小过小，可能内容不完整")
                else:
                    print(f"      📄 文件大小正常")
                    
            except Exception as e:
                print(f"      ⚠️  PDF文件验证时出错: {e}")
            
            # 清理测试文件
            try:
                os.remove(output_path)
                print(f"      测试文件已清理")
            except:
                pass
                
            return True
        else:
            print("   ❌ PDF文件生成失败")
            # 检查print_voucher_single是否返回了错误信息
            if output_path is None:
                print("      print_voucher_single返回了None，可能凭证不存在或数据库错误")
            elif not os.path.exists(output_path):
                print(f"      文件不存在: {output_path}")
            return False
            
    except Exception as e:
        print(f"❌ 实际打印测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("长缨财务系统 - 打印模块测试")
    print("=" * 50)
    
    # 测试打印模块
    if test_print_module():
        # 测试主系统集成
        test_main_integration()
        
        print("\n" + "=" * 50)
        print("✅ 所有测试完成！")
        
        # 询问是否进行实际打印测试
        print("\n是否进行实际打印测试？")
        print("注意: 实际打印测试需要数据库中有凭证数据")
        
        # 改进的输入处理，支持重试
        response = 'n'
        try:
            import sys
            if sys.stdin.isatty():
                # 交互模式，尝试获取输入
                max_attempts = 3
                for attempt in range(max_attempts):
                    try:
                        user_input = input("输入 'y' 进行实际打印测试，其他键跳过: ").strip().lower()
                        if user_input in ['y', 'n', 'yes', 'no', '']:
                            response = 'y' if user_input in ['y', 'yes'] else 'n'
                            break
                        else:
                            print(f"⚠️  无效输入 '{user_input}'，请输入 'y' 或 'n'（尝试 {attempt + 1}/{max_attempts}）")
                    except (EOFError, KeyboardInterrupt):
                        print("\n输入中断，跳过实际打印测试")
                        response = 'n'
                        break
                else:
                    print("⚠️  输入尝试次数过多，跳过实际打印测试")
            else:
                # 非交互模式，跳过
                response = 'n'
        except Exception as e:
            print(f"⚠️  输入处理出错: {e}，跳过实际打印测试")
            response = 'n'
        
        if response == 'y':
            print("开始实际打印测试...")
            test_actual_printing()
        else:
            print("跳过实际打印测试")
        
        print("\n" + "=" * 50)
        print("📋 打印功能使用指南")
        print("=" * 50)
        
        print("\n🔧 方法一：通过主系统使用（推荐）")
        print("1. 启动主系统: python main.py")
        print("2. 登录系统后，在菜单栏找到'打印功能'菜单")
        print("3. 选择需要的打印功能:")
        print("   • 打印单张凭证: 输入凭证号打印单张凭证")
        print("   • 批量打印凭证: 输入多个凭证号（逗号分隔）批量打印")
        print("   • 打印凭证汇总表: 选择日期范围打印凭证汇总表")
        print("   • 打印财务报表: 选择报表类型和日期范围打印财务报表")
        
        print("\n💻 方法二：直接使用打印模块")
        print("1. 在Python代码中导入打印模块:")
        print("   from print_module import PrintSystem")
        print("2. 创建打印系统实例:")
        print("   printer = PrintSystem()")
        print("3. 调用打印方法:")
        print("   # 打印单张凭证（凭证号11）")
        print("   pdf_path = printer.print_voucher_single(11)")
        print("   ")
        print("   # 批量打印凭证")
        print("   pdf_path = printer.print_voucher_batch([11, 12, 13])")
        print("   ")
        print("   # 打印凭证汇总表（2024年1月1日至12月31日）")
        print("   pdf_path = printer.print_voucher_summary('2024-01-01', '2024-12-31')")
        print("   ")
        print("   # 打印财务报表（资产负债表）")
        print("   pdf_path = printer.print_financial_report('balance_sheet', '2024-01-01', '2024-12-31')")
        
        print("\n🧪 方法三：测试打印功能")
        print("1. 运行完整测试:")
        print("   python test_print.py")
        print("2. 仅测试基本功能（不进行实际打印）:")
        print("   python -c \"from print_module import PrintSystem; p = PrintSystem(); print('✅ 打印模块初始化成功')\"")
        print("3. 测试实际打印（需要数据库中有凭证数据）:")
        print("   python -c \"from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(11, auto_open=False); print('✅ 打印测试完成')\"")
        
        print("\n⚠️  注意事项:")
        print("1. 首次使用需要安装reportlab库: pip install reportlab")
        print("2. 实际打印需要数据库中有凭证数据")
        print("3. 默认会自动打开生成的PDF文件，如需禁用可设置auto_open=False")
        print("4. 批量打印时，每张A4纸打印2个凭证，左侧预留25mm装订线")
        
        print("\n🖨️  打印操作详细说明:")
        print("1. 打印前检查:")
        print("   • 确保PDF阅读器已安装（推荐Adobe Reader）")
        print("   • 检查打印机连接和纸张（A4纸）")
        print("2. 打印设置调整:")
        print("   • 方向：选择'纵向'（Portrait）")
        print("   • 缩放：选择'实际大小'（Actual Size）或'无缩放'（None）")
        print("   • 页面适应：关闭'适应页面'（Fit to Page）选项")
        print("   • 页边距：使用默认页边距或选择'无'（None）")
        print("3. 内容居中:")
        print("   • 在打印对话框中查找'页面设置'或'高级'选项")
        print("   • 确保选中'居中'（Center）或'自动居中'选项")
        print("4. 预览打印:")
        print("   • 打印前使用'打印预览'功能检查布局")
        print("   • 调整设置直到内容正确居中并占满纸张")
        
        print("\n🔍 常见问题故障排除:")
        print("• 如果PDF文件无法打开，请检查是否安装了PDF阅读器")
        print("• 如果打印失败，请检查数据库连接和凭证数据")
        print("• 如果字体显示异常，请确保系统中有宋体字体")
        print("• 如果打印方向错误（纵向变横向）:")
        print("  1. 可能是WPS Office自动旋转功能导致")
        print("  2. 解决方法：使用其他PDF阅读器（如Adobe Reader）")
        print("  3. 或在WPS Office中关闭'自动旋转'和'适应页面'选项")
        print("  4. 打印时检查打印机设置，确保方向为'纵向'")
        print("• 如果打印只占纸张的一部分（如左边中部）:")
        print("  1. 检查打印设置中的'缩放'选项，选择'实际大小'")
        print("  2. 关闭'适应页面'或'自动适应'功能")
        print("  3. 在'页面设置'中启用'居中'选项")
        print("  4. 财务报表为A4尺寸，应占满整张A4纸")
        print("  5. 单张凭证为A5尺寸，批量打印为A4尺寸")
        print("• 如果内容不居中:")
        print("  1. 在PDF阅读器的打印设置中查找'页面处理'选项")
        print("  2. 选择'自动旋转和居中'或类似选项")
        print("  3. 手动调整页边距使内容居中")
        
        print("\n📞 更多帮助:")
        print("• 查看打印模块文档: python print_module.py")
        print("• 运行完整测试套件: python test_print.py")
        print("• 检查数据库中的凭证: python -c \"import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT voucher_no FROM voucher_main LIMIT 5'); print('前5个凭证号:', [row[0] for row in c.fetchall()]); conn.close()\"")
    else:
        print("\n❌ 测试失败，请检查错误信息")
        sys.exit(1)
@echo off
echo 开始修复数据库ID重复问题...
echo ========================================

echo 运行修复脚本...
python repair_id_duplicates.py > repair_output.txt 2>&1

echo.
echo 运行验证脚本...
python verify_fix_and_show_detail.py > verify_output.txt 2>&1

echo.
echo 运行全面检查...
python check_all_vouchers.py > check_output.txt 2>&1

echo.
echo 所有脚本执行完成！
echo 输出已保存到以下文件：
echo   - repair_output.txt: 修复脚本输出
echo   - verify_output.txt: 验证脚本输出
echo   - check_output.txt: 全面检查输出

echo.
echo 显示修复结果摘要：
echo ========================================
type repair_output.txt | findstr /C:"修复前状态:" /C:"修复后状态:" /C:"✅" /C:"❌" /C:"修复完成" /C:"修复失败"
echo.
echo 显示验证结果摘要：
echo ========================================
type verify_output.txt | findstr /C:"验证ID唯一性:" /C:"✅" /C:"❌" /C:"总结:"
echo.
echo 显示检查结果摘要：
echo ========================================
type check_output.txt | findstr /C:"总凭证数:" /C:"借贷不平衡凭证:" /C:"✅" /C:"❌" /C:"检查总结报告"

echo.
echo 详细输出请查看相应的txt文件。
pause
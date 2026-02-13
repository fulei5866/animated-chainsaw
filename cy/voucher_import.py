import pandas as pd
import sqlite3
from db_config import DB_PATH
from datetime import datetime

def get_subject_code(conn, subject_name):
    """根据科目名称获取科目代码"""
    cursor = conn.cursor()
    # 修正：查询base_subject表，字段名为subject_code和subject_name
    cursor.execute("SELECT subject_code FROM base_subject WHERE subject_name = ?", (subject_name,))
    result = cursor.fetchone()
    return result[0] if result else None

def import_vouchers_from_excel(excel_path, maker="系统导入"):
    """从Excel导入凭证数据到数据库(使用voucher_main和voucher_detail表)"""
    conn = None
    try:
        # 读取Excel文件
        df = pd.read_excel(excel_path)

        # 数据校验
        required_columns = ["凭证日期", "凭证号", "摘要", "科目", "借方金额", "贷方金额"]
        if not all(col in df.columns for col in required_columns):
            raise ValueError("Excel文件缺少必要字段，请检查列名是否正确")

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # 按凭证号分组
        voucher_groups = df.groupby("凭证号")
        success_count = 0
        fail_count = 0
        
        for voucher_no, group in voucher_groups:
            try:
                # 检查凭证号是否已存在
                cursor.execute("SELECT * FROM voucher_main WHERE voucher_no=?", (voucher_no,))
                if cursor.fetchone():
                    print(f"❌ 凭证号 {voucher_no} 已存在，跳过")
                    fail_count += 1
                    continue
                
                # 新增：检查并去除重复分录（相同科目+相同摘要+相同金额）
                # 会计中同一个凭证内不应有完全相同的分录
                original_count = len(group)
                group = group.drop_duplicates(subset=["科目", "摘要", "借方金额", "贷方金额"], keep='first')
                removed_count = original_count - len(group)
                if removed_count > 0:
                    print(f"⚠️  凭证 {voucher_no} 去除 {removed_count} 行重复分录")
                
                # 检查借贷平衡（会计等式：有借必有贷，借贷必相等）
                debit_total = 0.0
                credit_total = 0.0
                
                for _, row in group.iterrows():
                    debit = float(row["借方金额"]) if row["借方金额"] else 0.0
                    credit = float(row["贷方金额"]) if row["贷方金额"] else 0.0
                    debit_total += debit
                    credit_total += credit
                
                # 验证借贷平衡（允许微小误差0.01）
                if abs(debit_total - credit_total) > 0.01:
                    print(f"❌ 凭证号 {voucher_no} 借贷不平衡：借方合计={debit_total:,.2f}，贷方合计={credit_total:,.2f}，差额={abs(debit_total - credit_total):,.2f}")
                    fail_count += 1
                    continue
                
                # 获取凭证日期（使用第一条记录的日期）
                voucher_date = group.iloc[0]["凭证日期"]
                if isinstance(voucher_date, pd.Timestamp):
                    voucher_date = voucher_date.strftime("%Y-%m-%d")
                
                # 获取摘要（使用第一条分录的摘要作为凭证摘要）
                summary = group.iloc[0]["摘要"] if "摘要" in group.iloc[0] else ""
                
                # 插入voucher_main表（每个凭证只插入一次）
                cursor.execute("""
                    INSERT INTO voucher_main (voucher_no, voucher_date, maker, status, summary)
                    VALUES (?, ?, ?, 0, ?)
                """, (voucher_no, voucher_date, maker, summary))
                
                # 插入voucher_detail表
                for _, row in group.iterrows():
                    subject_code = get_subject_code(conn, row["科目"])
                    if not subject_code:
                        raise ValueError(f"科目'{row['科目']}'不存在")

                    cursor.execute("""
                        INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        voucher_no,
                        subject_code,
                        row["摘要"],
                        row["借方金额"],
                        row["贷方金额"]
                    ))
                
                conn.commit()
                success_count += 1
                print(f"✅ 成功导入凭证 {voucher_no}：借方合计={debit_total:,.2f}，贷方合计={credit_total:,.2f}，分录数={len(group)}")
                
            except Exception as e:
                conn.rollback()
                print(f"❌ 导入凭证 {voucher_no} 失败：{str(e)}")
                fail_count += 1
        
        print(f"✅ 导入完成：成功 {success_count} 张凭证，失败 {fail_count} 张凭证")
        return success_count > 0

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"❌ 导入失败：{str(e)}")
        return False
    finally:
        if conn:
            conn.close()

def import_vouchers_from_csv(csv_path, maker="系统导入"):
    """从CSV导入凭证数据到数据库(使用voucher_main和voucher_detail表)"""
    conn = None
    try:
        df = pd.read_csv(csv_path, encoding="utf-8")
        required_columns = ["凭证日期", "凭证号", "摘要", "科目", "借方金额", "贷方金额"]
        if not all(col in df.columns for col in required_columns):
            raise ValueError("CSV文件缺少必要字段，请检查列名是否正确")

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # 按凭证号分组
        voucher_groups = df.groupby("凭证号")
        success_count = 0
        fail_count = 0
        
        for voucher_no, group in voucher_groups:
            try:
                # 检查凭证号是否已存在
                cursor.execute("SELECT * FROM voucher_main WHERE voucher_no=?", (voucher_no,))
                if cursor.fetchone():
                    print(f"❌ 凭证号 {voucher_no} 已存在，跳过")
                    fail_count += 1
                    continue
                
                # 新增：检查并去除重复分录（相同科目+相同摘要+相同金额）
                # 会计中同一个凭证内不应有完全相同的分录
                original_count = len(group)
                group = group.drop_duplicates(subset=["科目", "摘要", "借方金额", "贷方金额"], keep='first')
                removed_count = original_count - len(group)
                if removed_count > 0:
                    print(f"⚠️  凭证 {voucher_no} 去除 {removed_count} 行重复分录")
                
                # 检查借贷平衡（会计等式：有借必有贷，借贷必相等）
                debit_total = 0.0
                credit_total = 0.0
                
                for _, row in group.iterrows():
                    debit = float(row["借方金额"]) if row["借方金额"] else 0.0
                    credit = float(row["贷方金额"]) if row["贷方金额"] else 0.0
                    debit_total += debit
                    credit_total += credit
                
                # 验证借贷平衡（允许微小误差0.01）
                if abs(debit_total - credit_total) > 0.01:
                    print(f"❌ 凭证号 {voucher_no} 借贷不平衡：借方合计={debit_total:,.2f}，贷方合计={credit_total:,.2f}，差额={abs(debit_total - credit_total):,.2f}")
                    fail_count += 1
                    continue
                
                # 获取凭证日期（使用第一条记录的日期）
                voucher_date = group.iloc[0]["凭证日期"]
                if isinstance(voucher_date, pd.Timestamp):
                    voucher_date = voucher_date.strftime("%Y-%m-%d")
                
                # 获取摘要（使用第一条分录的摘要作为凭证摘要）
                summary = group.iloc[0]["摘要"] if "摘要" in group.iloc[0] else ""
                
                # 插入voucher_main表（每个凭证只插入一次）
                cursor.execute("""
                    INSERT INTO voucher_main (voucher_no, voucher_date, maker, status, summary)
                    VALUES (?, ?, ?, 0, ?)
                """, (voucher_no, voucher_date, maker, summary))
                
                # 插入voucher_detail表
                for _, row in group.iterrows():
                    subject_code = get_subject_code(conn, row["科目"])
                    if not subject_code:
                        raise ValueError(f"科目'{row['科目']}'不存在")

                    cursor.execute("""
                        INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        voucher_no,
                        subject_code,
                        row["摘要"],
                        row["借方金额"],
                        row["贷方金额"]
                    ))
                
                conn.commit()
                success_count += 1
                print(f"✅ 成功导入凭证 {voucher_no}：借方合计={debit_total:,.2f}，贷方合计={credit_total:,.2f}，分录数={len(group)}")
                
            except Exception as e:
                conn.rollback()
                print(f"❌ 导入凭证 {voucher_no} 失败：{str(e)}")
                fail_count += 1
        
        print(f"✅ 导入完成：成功 {success_count} 张凭证，失败 {fail_count} 张凭证")
        return success_count > 0

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"❌ 导入失败：{str(e)}")
        return False
    finally:
        if conn:
            conn.close()

# 测试代码
if __name__ == "__main__":
    # 测试Excel导入
    excel_path = "凭证导入模板.xlsx"
    if os.path.exists(excel_path):
        result = import_vouchers_from_excel(excel_path)
        print(f"Excel导入结果：{'成功' if result else '失败'}")
    else:
        print(f"Excel文件不存在：{excel_path}")
    
    # 测试CSV导入
    csv_path = "凭证导入模板.csv"
    if os.path.exists(csv_path):
        result = import_vouchers_from_csv(csv_path)
        print(f"CSV导入结果：{'成功' if result else '失败'}")
    else:
        print(f"CSV文件不存在：{csv_path}")

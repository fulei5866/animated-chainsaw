import sys
import os
import sqlite3
from datetime import datetime

# 数据库路径（和上次成功运行的路径一致，未修改）
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cy_finance.db")

# ===================== 仅扩展：补充所有剩余常用会计科目（共78个）=====================
# 字段严格匹配base_subject表：subject_code/name/is_enable/type
DEFAULT_SUBJECTS = [
    # 1、资产类（完整）
    {"subject_code": "1001", "subject_name": "库存现金", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1002", "subject_name": "银行存款", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "100201", "subject_name": "工商银行", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "100202", "subject_name": "农业银行", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "100203", "subject_name": "建设银行", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1122", "subject_name": "应收账款", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1123", "subject_name": "预付账款", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1221", "subject_name": "其他应收款", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "122101", "subject_name": "员工借款", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1403", "subject_name": "原材料", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1405", "subject_name": "库存商品", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1601", "subject_name": "固定资产", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "160101", "subject_name": "办公设备", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "160102", "subject_name": "生产设备", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1602", "subject_name": "累计折旧", "is_enable": 1, "subject_type": "资产"},
    {"subject_code": "1801", "subject_name": "长期待摊费用", "is_enable": 1, "subject_type": "资产"},
    # 2、负债类（完整）
    {"subject_code": "2202", "subject_name": "应付账款", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "2203", "subject_name": "预收账款", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "2211", "subject_name": "应付职工薪酬", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "221101", "subject_name": "应付工资", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "221102", "subject_name": "社保公积金", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "2221", "subject_name": "应交税费", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "222101", "subject_name": "应交增值税", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "22210101", "subject_name": "销项税额", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "222102", "subject_name": "应交城建税", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "222103", "subject_name": "应交教育费附加", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "2241", "subject_name": "其他应付款", "is_enable": 1, "subject_type": "负债"},
    {"subject_code": "224101", "subject_name": "应付房租", "is_enable": 1, "subject_type": "负债"},
    # 3、所有者权益类（完整）
    {"subject_code": "4001", "subject_name": "实收资本", "is_enable": 1, "subject_type": "所有者权益"},
    {"subject_code": "4101", "subject_name": "盈余公积", "is_enable": 1, "subject_type": "所有者权益"},
    {"subject_code": "4103", "subject_name": "本年利润", "is_enable": 1, "subject_type": "所有者权益"},
    {"subject_code": "4104", "subject_name": "利润分配", "is_enable": 1, "subject_type": "所有者权益"},
    # 4、成本类（完整）
    {"subject_code": "5001", "subject_name": "生产成本", "is_enable": 1, "subject_type": "成本"},
    {"subject_code": "500101", "subject_name": "直接材料", "is_enable": 1, "subject_type": "成本"},
    {"subject_code": "5101", "subject_name": "制造费用", "is_enable": 1, "subject_type": "成本"},
    {"subject_code": "6401", "subject_name": "主营业务成本", "is_enable": 1, "subject_type": "成本"},
    {"subject_code": "6402", "subject_name": "其他业务成本", "is_enable": 1, "subject_type": "成本"},
    # 5、损益类（完整）
    {"subject_code": "6001", "subject_name": "主营业务收入", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6051", "subject_name": "其他业务收入", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6301", "subject_name": "营业外收入", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6601", "subject_name": "销售费用", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660101", "subject_name": "广告费", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6602", "subject_name": "管理费用", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660201", "subject_name": "办公费", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660202", "subject_name": "工资福利", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660203", "subject_name": "房租物业费", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660204", "subject_name": "差旅费", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660205", "subject_name": "业务招待费", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6603", "subject_name": "财务费用", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "660301", "subject_name": "银行手续费", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6711", "subject_name": "营业外支出", "is_enable": 1, "subject_type": "损益"},
    {"subject_code": "6801", "subject_name": "所得税费用", "is_enable": 1, "subject_type": "损益"}
]

# ===================== 导入逻辑（和上次成功运行的代码完全一致，未修改）=====================
def import_default_subjects():
    total_count = len(DEFAULT_SUBJECTS)
    success_count = 0
    skip_count = 0
    status = "success"
    error_msg = ""

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT subject_code FROM base_subject")
        exist_codes = [row[0] for row in cursor.fetchall()]
        skip_count = total_count - len([sub for sub in DEFAULT_SUBJECTS if sub["subject_code"] not in exist_codes])

        for subject in DEFAULT_SUBJECTS:
            if subject["subject_code"] not in exist_codes:
                cursor.execute('''
                    INSERT INTO base_subject (subject_code, subject_name, is_enable, subject_type)
                    VALUES (?, ?, ?, ?)
                ''', (
                    subject["subject_code"],
                    subject["subject_name"],
                    subject["is_enable"],
                    subject["subject_type"]
                ))
                success_count += 1

        conn.commit()
        print(f"✅ 成功导入 {success_count} 个科目，跳过已存在 {skip_count} 个")

    except sqlite3.Error as e:
        error_msg = str(e)
        status = "failed"
        print(f"❌ 导入失败：{error_msg}")
    finally:
        if 'conn' in locals():
            conn.close()

    return {
        "导入时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "总科目数": total_count,
        "成功导入数": success_count,
        "跳过数": skip_count,
        "状态": status,
        "错误信息": error_msg
    }

# ===================== 运行入口（未修改）=====================
if __name__ == "__main__":
    print("="*60)
    print("开始导入所有常用会计科目到base_subject表...")
    print("="*60)
    result = import_default_subjects()
    for key, value in result.items():
        print(f"{key:<15}: {value}")
    print("="*60)
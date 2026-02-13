import sys
import os
import sqlite3
from datetime import datetime
# ensure repo root is on sys.path so imports like `import main` work
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import main
import finance_reports

DB = "cy_finance.db"

def run_compare(start_date, end_date):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 调用 main.get_subject_balance
    main_list = main.get_subject_balance(start_date, end_date)
    main_map = {row['subject_full'].split(' - ')[0]: row for row in main_list}

    # 调用 finance_reports 的方法（无需实例化，直接以None作为self传入）
    fr_map = finance_reports.FinanceReportSystem._get_subject_balance(None, cursor, start_date, end_date)

    # 比较两个结果的主要数值
    codes = set(list(main_map.keys()) + list(fr_map.keys()))
    diffs = []
    for code in sorted(codes):
        m = main_map.get(code)
        f = fr_map.get(code)
        if m and f:
            # main的end_balance为借贷差(可能为负)，finance_reports的final_bal按科目方向为正值
            # 比较绝对值的期末余额与期初+发生量勾稽
            m_end = abs(float(m['end_balance']))
            f_end = abs(float(f['final_bal']))
            if abs(m_end - f_end) > 0.01:
                diffs.append((code, m_end, f_end))
        else:
            diffs.append((code, m and 'main_only' or None, f and 'fr_only' or None))

    print(f"比较 {start_date} 至 {end_date}，科目数：main={len(main_map)} fr={len(fr_map)}，差异行数={len(diffs)}")
    for d in diffs[:50]:
        print(d)
    if len(diffs) > 50:
        print("... (更多差异未显示) ...")

    conn.close()

if __name__ == '__main__':
    start = '2025-01-01'
    end = datetime.now().strftime('%Y-%m-%d')
    run_compare(start, end)

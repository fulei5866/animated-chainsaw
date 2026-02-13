import tkinter as tk
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from datetime import datetime
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

EXPORT_PATH = r"c:\Users\Administrator\Desktop\cy\subject_balance_export.xlsx"

root = tk.Tk()
root.withdraw()
import finance_reports
app = finance_reports.FinanceReportSystem(root)
start = '2025-01-01'
end = datetime.now().strftime('%Y-%m-%d')
conn = app._get_db_conn()
cursor = conn.cursor()
subj_data = app._get_subject_balance(cursor, start, end)
wb = openpyxl.Workbook()
ws = wb.active
ws.title = '科目余额明细'
ws.append(['科目编码','科目名称','期初余额','本期借方','本期贷方','期末余额','方向'])
for code, d in subj_data.items():
    ws.append([
        code, d['name'], d['init_bal'], d['curr_debit'], d['curr_credit'], d['final_bal'], d['direction']
    ])
wb.save(EXPORT_PATH)
print('科目余额明细已导出:', EXPORT_PATH)
root.destroy()

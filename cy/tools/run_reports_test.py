import tkinter as tk
import tkinter.messagebox as mb
import traceback
from datetime import datetime

# 防止弹窗阻塞：重写 messagebox 方法为打印输出
mb.showinfo = lambda *a, **k: print('INFO:', a)
mb.showwarning = lambda *a, **k: print('WARN:', a)
mb.showerror = lambda *a, **k: print('ERR:', a)

import sys, os
# ensure repo root on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    import finance_reports
except Exception as e:
    print('Import finance_reports failed:', e)
    raise

try:
    root = tk.Tk()
    root.withdraw()
    app = finance_reports.FinanceReportSystem(root)
    start = '2025-01-01'
    end = datetime.now().strftime('%Y-%m-%d')
    print('Running generate_balance_sheet...')
    try:
        ok = app.generate_balance_sheet(start, end)
        print('generate_balance_sheet returned:', ok)
    except Exception:
        print('generate_balance_sheet raised:')
        traceback.print_exc()

    print('Running generate_income_statement...')
    try:
        ok = app.generate_income_statement(start, end)
        print('generate_income_statement returned:', ok)
    except Exception:
        print('generate_income_statement raised:')
        traceback.print_exc()

    print('Running generate_cash_flow_statement...')
    try:
        ok = app.generate_cash_flow_statement(start, end)
        print('generate_cash_flow_statement returned:', ok)
    except Exception:
        print('generate_cash_flow_statement raised:')
        traceback.print_exc()

    root.destroy()
except Exception:
    print('Top-level exception:')
    traceback.print_exc()

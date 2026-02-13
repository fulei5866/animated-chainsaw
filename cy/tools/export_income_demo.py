import tkinter as tk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
import traceback
from datetime import datetime

# 把弹窗替换为打印，避免阻塞
mb.showinfo = lambda *a, **k: print('INFO:', a)
mb.showwarning = lambda *a, **k: print('WARN:', a)
mb.showerror = lambda *a, **k: print('ERR:', a)

# 固定导出路径（覆盖式）
EXPORT_PATH = r"c:\Users\Administrator\Desktop\cy\income_statement_export.xlsx"
fd.asksaveasfilename = lambda **k: EXPORT_PATH

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    import finance_reports
except Exception as e:
    print('Import finance_reports failed:', e)
    raise

root = tk.Tk()
root.withdraw()
app = finance_reports.FinanceReportSystem(root)
start = '2025-01-01'
end = datetime.now().strftime('%Y-%m-%d')
print('Generating income statement...', start, end)
try:
    ok = app.generate_income_statement(start, end)
    print('generate_income_statement returned:', ok)
    if ok:
        print('Exporting to', EXPORT_PATH)
        app.export_excel()
        print('Export complete')
except Exception:
    print('Exception during generation/export:')
    traceback.print_exc()
finally:
    root.destroy()

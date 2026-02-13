import tkinter as tk
import traceback
from datetime import datetime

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
print('Generating analysis...', start, end)
try:
    ok = app.analyze_reports()
    print('analyze_reports returned:', ok)
    # Print captured analysis data
    data = app.current_reports['analysis']['data']
    headers = app.current_reports['analysis'].get('headers')
    print('headers:', headers)
    print('rows:', len(data))
    for r in data[:50]:
        print(r)
except Exception:
    print('Exception during analysis:')
    traceback.print_exc()
finally:
    root.destroy()

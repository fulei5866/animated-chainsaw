import importlib.util
import sys
from pathlib import Path

# 动态加载 main.py，避免模块搜索路径问题
main_path = Path(__file__).resolve().parents[1] / 'main.py'
spec = importlib.util.spec_from_file_location('main_dynamic', str(main_path))
main = importlib.util.module_from_spec(spec)
sys.modules['main_dynamic'] = main
spec.loader.exec_module(main)

if __name__ == '__main__':
    rows = main.query_general_ledger('2023-02-01','2023-12-31')
    print('类型:', type(rows))
    print('数量:', len(rows))
    for i, r in enumerate(rows[:10]):
        print(i, r)

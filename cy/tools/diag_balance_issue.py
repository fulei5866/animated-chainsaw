import sys, os
from datetime import datetime
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import sqlite3
import finance_reports

DB = 'cy_finance.db'
START = '2025-01-01'
END = datetime.now().strftime('%Y-%m-%d')

def run():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    subj = finance_reports.FinanceReportSystem._get_subject_balance(cur, START, END)
    classes = finance_reports.SUBJECT_CLASS

    def sum_codes(codes):
        init = 0.0
        final = 0.0
        items = []
        for code in codes:
            if code in subj:
                it = subj[code]
                items.append((code, it['name'], it['init_bal'], it['final_bal']))
                init += float(it['init_bal'] or 0.0)
                final += float(it['final_bal'] or 0.0)
        return round(init,2), round(final,2), sorted(items, key=lambda x: abs(x[3]), reverse=True)

    # 资产
    ac_init, ac_final, ac_items = sum_codes(classes['asset_current'])
    anc_init, anc_final, anc_items = sum_codes(classes['asset_noncurrent'])
    total_asset_init = round(ac_init + anc_init,2)
    total_asset_final = round(ac_final + anc_final,2)

    # 负债
    lc_init, lc_final, lc_items = sum_codes(classes['liab_current'])
    lnc_init, lnc_final, lnc_items = sum_codes(classes['liab_noncurrent'])
    total_liab_init = round(lc_init + lnc_init,2)
    total_liab_final = round(lc_final + lnc_final,2)

    # 权益
    eq_init, eq_final, eq_items = sum_codes(classes['equity'])

    total_le_init = round(total_liab_init + eq_init,2)
    total_le_final = round(total_liab_final + eq_final,2)

    print('Period:', START, 'to', END)
    print('Assets init/final:', total_asset_init, '/', total_asset_final)
    print('Liab+Equity init/final:', total_le_init, '/', total_le_final)
    print('Difference init:', round(total_asset_init - total_le_init,2))
    print('Difference final:', round(total_asset_final - total_le_final,2))
    print('\nTop asset items (final_bal):')
    for c in ac_items[:10]:
        print(c)
    for c in anc_items[:10]:
        print(c)
    print('\nTop liability items (final_bal):')
    for c in lc_items[:10]:
        print(c)
    for c in lnc_items[:10]:
        print(c)
    print('\nEquity items:')
    for c in eq_items:
        print(c)

    # List codes present in one side but not the other
    asset_codes = set(classes['asset_current'] + classes['asset_noncurrent'])
    le_codes = set(classes['liab_current'] + classes['liab_noncurrent'] + classes['equity'])
    only_asset = sorted([c for c in asset_codes if c in subj and subj[c]['final_bal']!=0 and c not in le_codes])
    only_le = sorted([c for c in le_codes if c in subj and subj[c]['final_bal']!=0 and c not in asset_codes])
    print('\nCodes only in asset classification with non-zero final_bal:', only_asset)
    print('Codes only in liab/equity classification with non-zero final_bal:', only_le)

    # Find subjects with unusually large init vs final differences
    diffs = []
    for code, info in subj.items():
        dif = round(info['final_bal'] - info['init_bal'],2)
        if abs(dif) > 100000:  # threshold large change
            diffs.append((code, info['name'], info['init_bal'], info['final_bal'], dif))
    if diffs:
        print('\nLarge shifts (>|100000|):')
        for d in sorted(diffs, key=lambda x: abs(x[4]), reverse=True):
            print(d)

    conn.close()
    
def run_by_type():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    sql = """
    SELECT s.subject_code, s.subject_name, s.subject_type,
           COALESCE(i.init_balance,0) AS init_balance,
           COALESCE(c.curr_debit,0) AS curr_debit,
           COALESCE(c.curr_credit,0) AS curr_credit,
           COALESCE(i.init_balance,0)+COALESCE(c.curr_debit,0)-COALESCE(c.curr_credit,0) AS end_balance
    FROM base_subject s
    LEFT JOIN (
        SELECT d.subject_code, COALESCE(SUM(d.debit),0)-COALESCE(SUM(d.credit),0) AS init_balance
        FROM voucher_detail d
        LEFT JOIN voucher_main m ON d.voucher_no=m.voucher_no
        WHERE m.voucher_date < ? AND m.status=1
        GROUP BY d.subject_code
    ) i ON s.subject_code=i.subject_code
    LEFT JOIN (
        SELECT d.subject_code, COALESCE(SUM(d.debit),0) AS curr_debit, COALESCE(SUM(d.credit),0) AS curr_credit
        FROM voucher_detail d
        LEFT JOIN voucher_main m ON d.voucher_no=m.voucher_no
        WHERE m.voucher_date BETWEEN ? AND ? AND m.status=1
        GROUP BY d.subject_code
    ) c ON s.subject_code=c.subject_code
    WHERE s.is_enable=1
    """
    rows = cur.execute(sql, (START, START, END)).fetchall()
    agg = {}
    for r in rows:
        t = r['subject_type'] or '其他'
        init = float(r['init_balance'] or 0.0)
        end = float(r['end_balance'] or 0.0)
        a = agg.setdefault(t, {'init':0.0, 'final':0.0})
        a['init'] += init
        a['final'] += end
    print('\nTotals by subject_type (init / final):')
    for k, v in agg.items():
        print(k, round(v['init'],2), '/', round(v['final'],2))
    conn.close()

if __name__ == '__main__':
    run()
    run_by_type()

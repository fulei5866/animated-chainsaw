import sqlite3
from pathlib import Path
DB = Path(__file__).resolve().parents[1] / 'cy_finance.db'

def _fmt(v):
    try:
        fv = float(v)
    except Exception:
        return ""
    if abs(fv) < 0.0049:
        return ""
    return "{:,.2f}".format(fv)

sql = '''
        WITH period_data AS (
            SELECT
                s.subject_code,
                s.subject_name,
                SUM(d.debit) AS period_debit,
                SUM(d.credit) AS period_credit
            FROM base_subject s
            LEFT JOIN voucher_detail d ON s.subject_code = d.subject_code
            LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
            WHERE m.voucher_date BETWEEN ? AND ? AND m.status=1
            GROUP BY s.subject_code, s.subject_name
        ),
        opening_data AS (
            SELECT
                s.subject_code,
                SUM(d.debit) - SUM(d.credit) AS opening_balance
            FROM base_subject s
            LEFT JOIN voucher_detail d ON s.subject_code = d.subject_code
            LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
            WHERE m.voucher_date < ? AND m.status=1
            GROUP BY s.subject_code
        )
        SELECT
            s.subject_code || ' ' || s.subject_name AS subject_full,
            COALESCE(o.opening_balance, 0) AS opening_balance,
            COALESCE(p.period_debit, 0) AS period_debit,
            COALESCE(p.period_credit, 0) AS period_credit,
            COALESCE(o.opening_balance, 0) + COALESCE(p.period_debit, 0) - COALESCE(p.period_credit, 0) AS end_balance
        FROM base_subject s
        LEFT JOIN period_data p ON s.subject_code = p.subject_code
        LEFT JOIN opening_data o ON s.subject_code = o.subject_code
        WHERE s.is_enable = 1
        ORDER BY s.subject_code
        '''

if __name__ == '__main__':
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    start = '2023-02-01'
    end = '2023-12-31'
    cur.execute(sql, (start, end, start))
    rows = cur.fetchall()
    formatted = []
    for r in rows[:10]:
        formatted.append((r[0], _fmt(r[1]), _fmt(r[2]), _fmt(r[3]), _fmt(r[4])))
    for i, r in enumerate(formatted):
        print(i, r)
    conn.close()

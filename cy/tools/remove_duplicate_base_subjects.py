"""
Small maintenance script: remove duplicate rows in base_subject by subject_code,
keep the one with the smallest rowid.
Run with: python tools/remove_duplicate_base_subjects.py
"""
import sqlite3
DB = 'cy_finance.db'

def remove_duplicates():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT subject_code, COUNT(*) AS cnt FROM base_subject GROUP BY subject_code HAVING cnt>1")
    dupes = cur.fetchall()
    if not dupes:
        print('No duplicate subject_code found in base_subject.')
        conn.close()
        return
    print(f'Found {len(dupes)} duplicated subject_code(s).')
    for row in dupes:
        code = row['subject_code']
        print(f'Cleaning duplicates for subject_code: {code}')
        # find all rowids for this code, keep the smallest
        cur.execute('SELECT rowid, * FROM base_subject WHERE subject_code=? ORDER BY rowid', (code,))
        rows = cur.fetchall()
        keep = rows[0]['rowid']
        to_delete = [r['rowid'] for r in rows[1:]]
        if to_delete:
            placeholders = ','.join('?' for _ in to_delete)
            cur.execute(f'DELETE FROM base_subject WHERE rowid IN ({placeholders})', to_delete)
            print(f'  Deleted {len(to_delete)} rows, kept rowid {keep}.')
    conn.commit()
    conn.close()
    print('Done.')

if __name__ == '__main__':
    remove_duplicates()

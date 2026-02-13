import sqlite3
import pymysql
import os

# 修正：使用绝对路径，避免相对路径错误
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cy_finance.db")

def get_db_conn():
    try:
        # 检查文件是否存在
        if not os.path.exists(DB_PATH):
            print(f"数据库文件不存在，正在创建：{DB_PATH}")
            # 创建空数据库并初始化表结构
            conn = sqlite3.connect(DB_PATH)
            conn.isolation_level = 'DEFERRED'
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA busy_timeout=30000')
            cursor = conn.cursor()
            # 执行初始化脚本（示例：创建科目表）
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS base_subject (
                    subject_code TEXT PRIMARY KEY,
                    subject_name TEXT NOT NULL,
                    subject_type TEXT DEFAULT '资产',
                    is_enable INTEGER DEFAULT 1
                )
            """)
            conn.commit()
            return conn
        # 连接有效数据库
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA busy_timeout=30000')
        return conn
    except sqlite3.Error as e:
        print(f"数据库连接错误：{e}")
        return None
    
# -------------------------- 账簿查询 - 底层数据库函数 --------------------------
def get_subject_balance(start_date, end_date):
    """
    获取科目余额表数据（核心：计算期初、本期发生、期末余额）
    :param start_date: 开始日期（yyyy-mm-dd）
    :param end_date: 结束日期（yyyy-mm-dd）
    :return: 余额表列表（含编码、名称、期初、本期借、本期贷、期末、方向）
    """
    conn = get_db_conn()
    if not conn: return []
    try:
        cursor = conn.cursor()
        # 确保表存在
        cursor.execute("CREATE TABLE IF NOT EXISTS base_subject (subject_code TEXT PRIMARY KEY, subject_name TEXT, subject_type TEXT DEFAULT '资产', is_enable INTEGER DEFAULT 1)")
        cursor.execute("CREATE TABLE IF NOT EXISTS voucher_main (voucher_no INTEGER PRIMARY KEY, voucher_date TEXT, maker TEXT, status INTEGER DEFAULT 1, attachment_count INTEGER DEFAULT 0, audit_status INTEGER DEFAULT 0, auditor TEXT, audit_time TEXT, audit_comment TEXT, cancel_operator TEXT, cancel_time TEXT, summary TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS voucher_detail (id INTEGER PRIMARY KEY AUTOINCREMENT, voucher_no INTEGER, subject_code VARCHAR(10), summary TEXT, debit REAL, credit REAL, FOREIGN KEY (voucher_no) REFERENCES voucher_main(voucher_no))")

        # 1. 获取所有有效科目
        cursor.execute("SELECT subject_code, subject_name FROM base_subject WHERE is_enable=1 ORDER BY subject_code")
        subjects = [dict(row) for row in cursor.fetchall()]
        # 兜底：无科目时添加基础测试科目
        if not subjects:
            subjects = [
                {"subject_code":"1001","subject_name":"库存现金"},
                {"subject_code":"1002","subject_name":"银行存款"},
                {"subject_code":"1123","subject_name":"应收账款"},
                {"subject_code":"2202","subject_name":"应付账款"},
                {"subject_code":"6001","subject_name":"主营业务收入"}
            ]

        balance_list = []
        for sub in subjects:
            code = sub["subject_code"]
            name = sub["subject_name"]
            sub_full = f"{code} - {name}"

            # 计算【期初余额】：开始日期之前的借贷差额
            cursor.execute("""
                SELECT IFNULL(SUM(debit),0), IFNULL(SUM(credit),0) 
                FROM voucher_detail d
                JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE d.subject_code=? AND m.voucher_date < ? AND m.status=1
            """, (code, start_date))
            init_debit, init_credit = cursor.fetchone()
            init_balance = round(float(init_debit) - float(init_credit), 2)  # 借-贷=期初余额

            # 计算【本期发生】：日期范围内的借贷合计
            cursor.execute("""
                SELECT IFNULL(SUM(debit),0), IFNULL(SUM(credit),0) 
                FROM voucher_detail d
                JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE d.subject_code=? AND m.voucher_date BETWEEN ? AND ? AND m.status=1
            """, (code, start_date, end_date))
            curr_debit, curr_credit = cursor.fetchone()
            curr_debit = round(float(curr_debit), 2)
            curr_credit = round(float(curr_credit), 2)

            # 计算【期末余额】：期初 + 本期借 - 本期贷
            end_balance = round(init_balance + curr_debit - curr_credit, 2)

            # 判断【余额方向】：正数=借，负数=贷，0=平（财务规范）
            if end_balance > 0:
                direction = "借"
                end_balance_show = end_balance
            elif end_balance < 0:
                direction = "贷"
                end_balance_show = abs(end_balance)
            else:
                direction = "平"
                end_balance_show = 0.00

            # 组装余额表数据
            balance_list.append({
                "subject_full": sub_full,
                "init_balance": init_balance,
                "curr_debit": curr_debit,
                "curr_credit": curr_credit,
                "end_balance": end_balance_show,
                "direction": direction
            })
        conn.close()
        return balance_list
    except Exception as e:
        conn.close()
        print(f"获取余额表失败：{str(e)}")
        return []

def get_subject_detail(subject_code, start_date, end_date):
    """
    获取科目明细账数据（核心：按凭证号排序，自动计算结存）
    :param subject_code: 科目编码
    :param start_date: 开始日期
    :param end_date: 结束日期
    :return: 明细账列表、科目全称、期初余额
    """
    conn = get_db_conn()
    if not conn: return [], "", 0.0
    try:
        cursor = conn.cursor()
        # 获取科目全称
        cursor.execute("SELECT subject_name FROM base_subject WHERE subject_code=?", (subject_code,))
        sub_name = cursor.fetchone()
        sub_name = sub_name["subject_name"] if sub_name else "未知科目"
        sub_full = f"{subject_code} - {sub_name}"

        # 计算【期初余额】：开始日期之前的借贷差额
        cursor.execute("""
            SELECT IFNULL(SUM(debit),0), IFNULL(SUM(credit),0) 
            FROM voucher_detail d
            JOIN voucher_main m ON d.voucher_no = m.voucher_no
            WHERE d.subject_code=? AND m.voucher_date < ? AND m.status=1
        """, (subject_code, start_date))
        init_debit, init_credit = cursor.fetchone()
        init_balance = round(float(init_debit) - float(init_credit), 2)

        # 获取【本期明细】：按凭证号+分录ID排序，保证顺序正确
        cursor.execute("""
            SELECT m.voucher_no, m.voucher_date, d.summary, d.debit, d.credit, d.id
            FROM voucher_detail d
            JOIN voucher_main m ON d.voucher_no = m.voucher_no
            WHERE d.subject_code=? AND m.voucher_date BETWEEN ? AND ? AND m.status=1
            ORDER BY m.voucher_no, d.id
        """, (subject_code, start_date, end_date))
        details = [dict(row) for row in cursor.fetchall()]
        # 格式化金额，补全凭证号显示（记-000X）
        for d in details:
            d["voucher_no_show"] = f"记-{d['voucher_no']:04d}" if d["voucher_no"] else ""
            d["debit"] = round(float(d["debit"]), 2) if d["debit"] else 0.00
            d["credit"] = round(float(d["credit"]), 2) if d["credit"] else 0.00

        conn.close()
        return details, sub_full, init_balance
    except Exception as e:
        conn.close()
        print(f"获取明细账失败：{str(e)}")
        return [], "", 0.0
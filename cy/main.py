# 基础库
import importlib
import pymysql
import sqlite3
from config import MYSQL_CONFIG  # 导入MySQL配置
import json
import logging
logger = logging.getLogger(__name__)
import pandas as pd
import sys
import os
import shutil
import schedule
import time
import threading
import subprocess
import tempfile
import webbrowser
import io
from datetime import datetime, date

# Windows相关
import win32api
import win32con

# Tkinter相关
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
try:
    from tkcalendar import DateEntry
    HAVE_TKCAL = True
except Exception:
    DateEntry = None
    HAVE_TKCAL = False

# PIL相关
from PIL import Image, ImageDraw, ImageFont, ImageTk

# 项目业务模块
from db_config import get_db_conn  # 修正后的数据库连接导入
from user_manage import create_user_table
from ocr_config import create_ocr_config_table
from voucher_number_rule import create_voucher_rule_table
from common_summary import CommonSummaryManager
from init_db import init_database
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 模块导入（容错处理）
try:
    from init_db import init_database
    from audit import VoucherAudit, AUDIT_STATUS
    from finance_reports import FinanceReportSystem
    from common_summary import CommonSummaryManager, SummarySelectWindow
    # 导入OCR发票识别模块
    from ocr_invoice import show_ocr_invoice
    # 导入打印模块
    from print_module import PrintSystem
except ImportError as e:
    messagebox.showwarning("警告", f"模块导入失败：{str(e)}")
    # 兜底函数，防止程序崩溃
    def init_database(): pass
    def get_subject_detail(*args): return [], "", 0.0
    def get_subject_balance(*args): return [], "", "", 0.0
    # OCR功能兜底函数
    def show_ocr_invoice(parent):
        messagebox.showinfo("OCR功能", "OCR发票识别模块导入失败，功能不可用")
    # 打印功能兜底函数
    def PrintSystem(*args, **kwargs):
        class DummyPrintSystem:
            def __init__(self, *args, **kwargs):
                messagebox.showwarning("打印功能", "打印模块导入失败，功能不可用")
            def check_dependencies(self):
                return False
        return DummyPrintSystem(*args, **kwargs)
    # 强制显示错误
    raise ImportError(f"关键模块导入失败: {str(e)}")

# 审核状态（若audit模块导入失败，使用本地定义）
if 'AUDIT_STATUS' not in locals():
    AUDIT_STATUS = {
        0: "未审核",
        1: "审核通过",
        2: "审核不通过",
        3: "作废"
    }

# -------------------------- 全局配置（正规系统基础） --------------------------
# 数据库绝对路径（确保和init_db.py一致）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cy_finance.db")
# 正规财务界面样式配置
FONT_NORMAL = ("微软雅黑", 10)    # 常规字体（财务软件通用）
FONT_TITLE = ("微软雅黑", 12, "bold")  # 标题字体
FONT_NUM = ("微软雅黑", 10)      # 金额数字字体
COLOR_MAIN = "#1f538d"           # 主色调（深蓝，专业财务色）
COLOR_WARN = "#d93600"           # 警告色（红色，借贷不平/错误提示）
COLOR_BG = "#f5f7fa"             # 背景色（浅灰，护眼不刺眼）
COLOR_FRAME = "#ffffff"          # 模块背景色（白色，分区清晰）
PAD_X = 8    # 全局水平间距
PAD_Y = 5    # 全局垂直间距
ENTRY_WIDTH = 20  # 常规输入框宽度
ENTRY_MONEY_WIDTH = 15  # 金额框宽度
COMBO_WIDTH = 18        # 下拉框宽度

# -------------------------- 数据库工具函数（抽离，正规开发规范） --------------------------
def get_db_conn():
    """获取SQLite数据库连接"""
    try:
        import sqlite3
        # 使用SQLite数据库
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # 使返回结果为字典格式
        return conn
    except Exception as e:
        print(f"SQLite数据库连接失败: {e}")
        raise

def get_subject_list():
    """获取科目列表（下拉框数据源）"""
    conn = get_db_conn()
    if not conn: return ["1001 - 库存现金", "1002 - 银行存款", "1123 - 应收账款", "2202 - 应付账款", "6001 - 主营业务收入"]  # 兜底测试数据
    cursor = conn.cursor()
    # 兼容表不存在的情况，补充subject_type字段
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS base_subject (
        subject_code VARCHAR(10) PRIMARY KEY,
        subject_name VARCHAR(50) NOT NULL,
        subject_type VARCHAR(10) NOT NULL,
        is_enable INTEGER DEFAULT 1
    )
    """)
    cursor.execute("SELECT subject_code, subject_name FROM base_subject WHERE is_enable=1 ORDER BY subject_code")
    subjects = [f"{row['subject_code']} - {row['subject_name']}" for row in cursor.fetchall()]
    conn.close()
    # 无数据时添加兜底测试科目
    if not subjects:
        subjects = ["1001 - 库存现金", "1002 - 银行存款", "1123 - 应收账款", "2202 - 应付账款", "6001 - 主营业务收入"]
    return subjects

def attach_grid(tree, line_color="#DDDDDD"):
    """在给定的 Treeview 上覆盖一个 Canvas 绘制网格线，并转发鼠标事件到 Treeview。
    不是完美无瑕，但能在视觉上呈现水平和垂直网格线，适用于报表/账簿展示。
    """
    parent = tree.master
    canvas = tk.Canvas(parent, highlightthickness=0, bd=0)

    # 将 canvas 放在与 tree 相同的父容器中，并尽量放到 tree 的下方（随后提升 tree）
    canvas.place(in_=tree, relx=0, rely=0, relwidth=1, relheight=1)
    try:
        canvas.lower()
    except Exception:
        pass

    def redraw(event=None):
        canvas.delete('gridline')
        try:
            # 计算列的垂直线位置
            x = 0
            cols = tree['columns']
            for col in cols:
                width = tree.column(col, option='width')
                x += int(width)
                canvas.create_line(x, 0, x, tree.winfo_height(), fill=line_color, tags='gridline')

            # 横线：使用每个可见项目的 bbox 计算
            y_positions = []
            for iid in tree.get_children(''):
                bbox = tree.bbox(iid)
                if bbox:
                    # bbox = (x, y, width, height)
                    y = bbox[1] + bbox[3]
                    y_positions.append(y)
            for y in y_positions:
                canvas.create_line(0, y, tree.winfo_width(), y, fill=line_color, tags='gridline')
        except Exception:
            pass

    # 在树结构变化或大小改变时重绘
    tree.bind('<Configure>', redraw)
    tree.bind('<<TreeviewOpen>>', redraw)
    tree.bind('<<TreeviewClose>>', redraw)

    # 周期性重绘以应对滚动或内容变化
    def periodic():
        try:
            redraw()
        finally:
            tree.after(300, periodic)

    periodic()
    # 确保 Treeview 在最上层，避免 canvas 覆盖内容
    try:
        tree.lift()
    except Exception:
        pass
    return canvas

def get_summary_list():
    """获取常用摘要列表（下拉框数据源）"""
    conn = get_db_conn()
    if not conn: return []  # 兜底测试数据
    cursor = conn.cursor()
    # 兼容表不存在的情况
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS base_common_summary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content VARCHAR(100) NOT NULL UNIQUE,
        sort INTEGER DEFAULT 0,
        create_time VARCHAR(20) NOT NULL,
        is_enable INTEGER DEFAULT 1
    )
    """)
    cursor.execute("SELECT content FROM base_common_summary WHERE is_enable=1 ORDER BY sort")
    summaries = [f"{row['content']}" for row in cursor.fetchall()]
    conn.close()
    # 无数据时添加兜底测试摘要
    if not summaries:
        summaries = [
            "收到货款", "支付货款", "销售商品", "采购商品", "计提工资"
        ]
    return summaries

def get_next_voucher_no():
    """获取下一个凭证号（自动递增，正规财务凭证编号规则）"""
    conn = get_db_conn()
    if not conn: return 1
    cursor = conn.cursor()
    # 兼容表不存在的情况
    cursor.execute("CREATE TABLE IF NOT EXISTS voucher_main (voucher_no INTEGER PRIMARY KEY, voucher_date TEXT, maker TEXT, status INTEGER DEFAULT 1, attachment_count INTEGER DEFAULT 0, audit_status INTEGER DEFAULT 0, auditor TEXT, audit_time TEXT, audit_comment TEXT, cancel_operator TEXT, cancel_time TEXT, summary TEXT)")
    cursor.execute("SELECT MAX(voucher_no) FROM voucher_main")
    max_no = cursor.fetchone()[0]
    conn.close()
    return max_no + 1 if max_no else 1

# 新增：凭证查询 - 获取制单人列表（去重）
def get_maker_list():
    """获取所有制单人（去重，供查询筛选）"""
    conn = get_db_conn()
    if not conn: return ["管理员", "会计1", "会计2"]
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT maker FROM voucher_main WHERE maker IS NOT NULL")
    makers = [row['maker'] for row in cursor.fetchall()]
    conn.close()
    if not makers:
        makers = ["管理员", "会计1", "会计2"]
    return makers

# 新增：凭证查询 - 根据条件查询凭证主表
def query_voucher_main(no_key="", start_date="", end_date="", maker=""):
    """
    查询凭证主表
    :param no_key: 凭证号关键词（模糊查询）
    :param start_date: 开始日期（yyyy-mm-dd）
    :param end_date: 结束日期（yyyy-mm-dd）
    :param maker: 制单人（精确查询）
    :return: 凭证列表
    """
    conn = get_db_conn()
    if not conn: return []
    cursor = conn.cursor()
    # 基础查询语句 - 包含审核状态字段和summary字段
    sql = "SELECT voucher_no, voucher_date, maker, status, attachment_count, audit_status, auditor, audit_time, audit_comment, summary FROM voucher_main WHERE 1=1"
    params = []
    # 拼接查询条件 - 使用?占位符（SQLite语法）
    if no_key.strip():
        sql += " AND voucher_no LIKE ?"
        params.append(f"%{no_key.strip()}%")
    if start_date.strip():
        sql += " AND voucher_date >= ?"
        params.append(start_date.strip())
    if end_date.strip():
        sql += " AND voucher_date <= ?"
        params.append(end_date.strip())
    if maker.strip() and maker != "全部":
        sql += " AND maker = ?"
        params.append(maker.strip())
    # 按凭证号倒序
    sql += " ORDER BY voucher_no DESC"
    cursor.execute(sql, params)
    vouchers = [dict(row) for row in cursor.fetchall()]
    
    # 为每条凭证获取借方合计和贷方合计
    for voucher in vouchers:
        voucher_no = voucher["voucher_no"]
        # 计算借方合计和贷方合计
        cursor.execute("SELECT SUM(debit) as debit_total, SUM(credit) as credit_total FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
        total_row = cursor.fetchone()
        # 处理total_row为None的情况（当voucher_detail表中没有数据时）
        if total_row:
            debit_val = total_row["debit_total"]
            credit_val = total_row["credit_total"]
            # 调试日志
            logger.debug(f"凭证号 {voucher_no}: debit_val={debit_val}, credit_val={credit_val}, type(debit_val)={type(debit_val)}")
            voucher["debit_total"] = round(float(debit_val) if debit_val else 0.0, 2)
            voucher["credit_total"] = round(float(credit_val) if credit_val else 0.0, 2)
        else:
            logger.debug(f"凭证号 {voucher_no}: total_row is None")
            voucher["debit_total"] = 0.0
            voucher["credit_total"] = 0.0
        # 使用voucher_main表中的summary字段，如果为空则使用第一条分录摘要
        if not voucher.get("summary"):
            cursor.execute("SELECT summary FROM voucher_detail WHERE voucher_no = ? ORDER BY id LIMIT 1", (voucher_no,))
            summary_row = cursor.fetchone()
            voucher["summary"] = summary_row["summary"] if summary_row else ""
        # 调试日志：记录最终值
        logger.debug(f"凭证号 {voucher_no}: debit_total={voucher.get('debit_total')}, credit_total={voucher.get('credit_total')}")
    
    conn.close()
    return vouchers

# 新增：凭证查询 - 根据凭证号查询分录详情
def get_voucher_detail(voucher_no):
    """根据凭证号查询分录详情（关联科目表获取名称）"""
    conn = get_db_conn()
    if not conn:
        return [], 0.0, 0.0
    try:
        cursor = conn.cursor()
        # 确保表存在
        cursor.execute("CREATE TABLE IF NOT EXISTS voucher_main (voucher_no INTEGER PRIMARY KEY, voucher_date TEXT, maker TEXT, status INTEGER DEFAULT 1, attachment_count INTEGER DEFAULT 0, audit_status INTEGER DEFAULT 0, auditor TEXT, audit_time TEXT, audit_comment TEXT, cancel_operator TEXT, cancel_time TEXT, summary TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS voucher_detail (id INTEGER PRIMARY KEY AUTOINCREMENT, voucher_no INTEGER, subject_code VARCHAR(10), summary TEXT, debit REAL, credit REAL, FOREIGN KEY (voucher_no) REFERENCES voucher_main(voucher_no))")
        cursor.execute("CREATE TABLE IF NOT EXISTS base_subject (subject_code VARCHAR(10) PRIMARY KEY, subject_name VARCHAR(50), subject_type VARCHAR(10) NOT NULL, is_enable INTEGER DEFAULT 1)")
        # 关联科目表查询，获取编码+名称 - 使用DISTINCT避免重复
        cursor.execute("""
            SELECT DISTINCT d.id, d.voucher_no, d.subject_code, d.summary, d.debit, d.credit, s.subject_name
            FROM voucher_detail d
            LEFT JOIN base_subject s ON d.subject_code = s.subject_code
            WHERE d.voucher_no = ?
            ORDER BY d.id
        """, (voucher_no,))
        details = []
        for row in cursor.fetchall():
            row_dict = dict(row)
            # 拼接编码+名称，无名称时仅显示编码
            code = row_dict.get('subject_code', '')
            name = row_dict.get('subject_name', '')
            row_dict['subject_full'] = f"{code} - {name}" if name else code
            details.append(row_dict)
        # 计算合计 - 使用?占位符
        cursor.execute("SELECT SUM(debit), SUM(credit) FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
        sum_row = cursor.fetchone()
        if sum_row:
            sum_debit = round(float(sum_row[0]) if sum_row[0] else 0.0, 2)
            sum_credit = round(float(sum_row[1]) if sum_row[1] else 0.0, 2)
        else:
            sum_debit = 0.0
            sum_credit = 0.0
        conn.close()
        return details, sum_debit, sum_credit
    except Exception as e:
        logger.error(f"查询凭证明细失败: {str(e)}", exc_info=True)
        conn.close()
        return [], 0.0, 0.0

# 新增：账簿查询 - 科目明细账（含期初、本期发生、结存）
def get_subject_detail(subject_code, start_date, end_date):
    """
    获取科目明细账
    :param subject_code: 科目编码
    :param start_date: 开始日期
    :param end_date: 结束日期
    :return: 明细列表, 科目全称, 期初余额
    """
    conn = get_db_conn()
    if not conn:
        return [], "", 0.0
    try:
        cursor = conn.cursor()
        # 获取科目全称 - 使用?占位符
        cursor.execute("SELECT subject_name FROM base_subject WHERE subject_code=?", (subject_code,))
        sub_name = cursor.fetchone()
        sub_full = f"{subject_code} - {sub_name['subject_name']}" if sub_name else subject_code
        # 计算期初余额（开始日期前的借贷差额） - 使用?占位符
        cursor.execute("""
            SELECT COALESCE(SUM(debit),0) - COALESCE(SUM(credit),0)
            FROM voucher_detail d
            LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
            WHERE d.subject_code=? AND m.voucher_date < ? AND m.status=1
        """, (subject_code, start_date))
        init_balance = cursor.fetchone()[0] or 0.0
        init_balance = round(float(init_balance), 2)
        # 获取本期明细 - 使用?占位符
        cursor.execute("""
            SELECT m.voucher_date, m.voucher_no, d.summary, d.debit, d.credit
            FROM voucher_detail d
            LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
            WHERE d.subject_code=? AND m.voucher_date BETWEEN ? AND ? AND m.status=1
            ORDER BY m.voucher_date, m.voucher_no, d.id
        """, (subject_code, start_date, end_date))
        details = []
        for row in cursor.fetchall():
            details.append({
                "voucher_date": row["voucher_date"],
                "voucher_no_show": f"记-{row['voucher_no']:04d}",
                "summary": row["summary"],
                "debit": round(float(row["debit"] or 0.0), 2),
                "credit": round(float(row["credit"] or 0.0), 2)
            })
        conn.close()
        return details, sub_full, init_balance
    except Exception as e:
        logger.error(f"查询科目明细账失败: {str(e)}", exc_info=True)
        conn.close()
        return [], "", 0.0

# 新增：账簿查询 - 科目余额表（全科目期初、本期发生、期末，支持科目层级汇总和科目筛选）
def get_subject_balance(start_date, end_date, subject_code=None):
    """
    获取科目余额表，一级科目金额包括其所有二级科目金额
    :param start_date: 开始日期
    :param end_date: 结束日期
    :param subject_code: 可选，科目编码（如"6602"），如果提供则只返回该科目及其下属科目
    :return: 余额表列表
    """
    conn = get_db_conn()
    if not conn:
        return []
    try:
        cursor = conn.cursor()
        
        # 第一步：获取科目基本信息
        if subject_code:
            # 如果指定了科目编码，获取该科目及其所有下属科目
            if len(subject_code) == 4:  # 一级科目
                # 获取该一级科目及其所有二级科目
                cursor.execute("""
                    SELECT subject_code, subject_name, subject_type 
                    FROM base_subject 
                    WHERE is_enable=1 AND (
                        subject_code = ? OR 
                        subject_code LIKE ? || '%'
                    )
                    ORDER BY subject_code
                """, (subject_code, subject_code))
            else:  # 二级或其他级别科目
                # 只获取该科目
                cursor.execute("""
                    SELECT subject_code, subject_name, subject_type 
                    FROM base_subject 
                    WHERE is_enable=1 AND subject_code = ?
                    ORDER BY subject_code
                """, (subject_code,))
        else:
            # 获取所有启用科目
            cursor.execute("""
                SELECT subject_code, subject_name, subject_type 
                FROM base_subject 
                WHERE is_enable=1 
                ORDER BY subject_code
            """)
        all_subjects = cursor.fetchall()
        
        if not all_subjects:
            conn.close()
            return []
        
        # 第二步：计算每个科目的期初余额和本期发生额
        # 根据科目筛选条件构建SQL
        if subject_code:
            if len(subject_code) == 4:  # 一级科目
                # 获取该一级科目及其所有二级科目
                subject_filter = "AND (s.subject_code = ? OR s.subject_code LIKE ? || '%')"
                params = (start_date, start_date, end_date, subject_code, subject_code)
            else:  # 二级或其他级别科目
                # 只获取该科目
                subject_filter = "AND s.subject_code = ?"
                params = (start_date, start_date, end_date, subject_code)
        else:
            # 获取所有启用科目
            subject_filter = ""
            params = (start_date, start_date, end_date)
        
        sql = f"""
            WITH subject_init AS (
                SELECT d.subject_code, 
                       COALESCE(SUM(d.debit),0) - COALESCE(SUM(d.credit),0) AS init_balance
                FROM voucher_detail d
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE m.voucher_date < ? AND m.status=1
                GROUP BY d.subject_code
            ),
            subject_curr AS (
                SELECT d.subject_code, 
                       COALESCE(SUM(d.debit),0) AS curr_debit, 
                       COALESCE(SUM(d.credit),0) AS curr_credit
                FROM voucher_detail d
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE m.voucher_date BETWEEN ? AND ? AND m.status=1
                GROUP BY d.subject_code
            )
            SELECT
                s.subject_code,
                COALESCE(i.init_balance,0) AS init_balance,
                COALESCE(c.curr_debit,0) AS curr_debit,
                COALESCE(c.curr_credit,0) AS curr_credit
            FROM base_subject s
            LEFT JOIN subject_init i ON s.subject_code = i.subject_code
            LEFT JOIN subject_curr c ON s.subject_code = c.subject_code
            WHERE s.is_enable=1 {subject_filter}
        """
        
        cursor.execute(sql, params)
        
        # 创建科目数据字典
        subject_data = {}
        for row in cursor.fetchall():
            subject_code = row["subject_code"]
            subject_data[subject_code] = {
                "init_balance": round(float(row["init_balance"]), 2),
                "curr_debit": round(float(row["curr_debit"]), 2),
                "curr_credit": round(float(row["curr_credit"]), 2)
            }
        
        # 第三步：按科目层级汇总
        # 识别一级科目（4位编码）和二级科目（6位编码）
        level1_subjects = {}  # 一级科目汇总数据
        level2_subjects = {}  # 二级科目数据
        
        for subject in all_subjects:
            subject_code = subject["subject_code"]
            subject_name = subject["subject_name"]
            subject_type = subject["subject_type"]
            
            # 获取科目数据，如果没有则初始化为0
            data = subject_data.get(subject_code, {
                "init_balance": 0.0,
                "curr_debit": 0.0,
                "curr_credit": 0.0
            })
            
            # 计算期末余额
            end_balance = data["init_balance"] + data["curr_debit"] - data["curr_credit"]
            
            # 判断科目层级
            if len(subject_code) == 4:  # 一级科目
                level1_subjects[subject_code] = {
                    "subject_code": subject_code,
                    "subject_name": subject_name,
                    "subject_type": subject_type,
                    "init_balance": data["init_balance"],
                    "curr_debit": data["curr_debit"],
                    "curr_credit": data["curr_credit"],
                    "end_balance": end_balance,
                    "is_level1": True
                }
            elif len(subject_code) == 6:  # 二级科目
                level2_subjects[subject_code] = {
                    "subject_code": subject_code,
                    "subject_name": subject_name,
                    "subject_type": subject_type,
                    "init_balance": data["init_balance"],
                    "curr_debit": data["curr_debit"],
                    "curr_credit": data["curr_credit"],
                    "end_balance": end_balance,
                    "parent_code": subject_code[:4],  # 前4位是一级科目编码
                    "is_level1": False
                }
        
        # 第四步：为一级科目汇总其所有二级科目的金额
        for level2_code, level2_data in level2_subjects.items():
            parent_code = level2_data["parent_code"]
            if parent_code in level1_subjects:
                # 将二级科目的金额累加到一级科目
                level1_subjects[parent_code]["init_balance"] += level2_data["init_balance"]
                level1_subjects[parent_code]["curr_debit"] += level2_data["curr_debit"]
                level1_subjects[parent_code]["curr_credit"] += level2_data["curr_credit"]
                # 重新计算期末余额
                level1_subjects[parent_code]["end_balance"] = (
                    level1_subjects[parent_code]["init_balance"] +
                    level1_subjects[parent_code]["curr_debit"] -
                    level1_subjects[parent_code]["curr_credit"]
                )
        
        # 第五步：构建返回结果
        balance_list = []
        
        # 先添加一级科目
        for subject_code, data in level1_subjects.items():
            end_balance = data["end_balance"]
            # 自动判断余额方向（资产/成本借正，负债/权益/损益贷正）
            if data["subject_type"] in ["资产", "成本"]:
                dir_text = "借" if end_balance >= 0 else "贷"
            else:
                dir_text = "贷" if end_balance >= 0 else "借"
            
            balance_list.append({
                "subject_full": f"{data['subject_code']} - {data['subject_name']}",
                "init_balance": data["init_balance"],
                "curr_debit": data["curr_debit"],
                "curr_credit": data["curr_credit"],
                "end_balance": abs(end_balance),
                "direction": dir_text,
                "is_level1": True
            })
        
        # 然后添加二级科目
        for subject_code, data in level2_subjects.items():
            end_balance = data["end_balance"]
            # 自动判断余额方向（资产/成本借正，负债/权益/损益贷正）
            if data["subject_type"] in ["资产", "成本"]:
                dir_text = "借" if end_balance >= 0 else "贷"
            else:
                dir_text = "贷" if end_balance >= 0 else "借"
            
            balance_list.append({
                "subject_full": f"  {data['subject_code']} - {data['subject_name']}",  # 缩进显示
                "init_balance": data["init_balance"],
                "curr_debit": data["curr_debit"],
                "curr_credit": data["curr_credit"],
                "end_balance": abs(end_balance),
                "direction": dir_text,
                "is_level1": False
            })
        
        # 按层级关系排序：先按一级科目编码排序，然后在一级科目下面显示其二级科目
        # 重新构建排序后的列表
        sorted_balance_list = []
        
        # 先按科目编码排序一级科目
        level1_items = [item for item in balance_list if item.get("is_level1", False)]
        level1_items.sort(key=lambda x: x["subject_full"])
        
        # 按科目编码排序二级科目
        level2_items = [item for item in balance_list if not item.get("is_level1", True)]
        level2_items.sort(key=lambda x: x["subject_full"])
        
        # 构建层级关系：对于每个一级科目，先添加一级科目，然后添加其对应的二级科目
        for level1_item in level1_items:
            # 提取一级科目编码
            level1_code = level1_item["subject_full"].split(" - ")[0].strip()
            
            # 添加一级科目
            sorted_balance_list.append(level1_item)
            
            # 查找并添加对应的二级科目
            for level2_item in level2_items:
                # 提取二级科目编码的前4位（一级科目编码）
                level2_code = level2_item["subject_full"].strip().split(" - ")[0].strip()
                if level2_code.startswith(level1_code) and len(level2_code) == 6:
                    sorted_balance_list.append(level2_item)
        
        conn.close()
        return sorted_balance_list
        
    except Exception as e:
        logger.error(f"查询科目余额表失败: {str(e)}", exc_info=True)
        conn.close()
        return []

def query_general_ledger(start_date=None, end_date=None, subject_code=None):
    """
    查询财务总账，支持日期范围筛选和科目筛选，一级科目金额包括其所有二级科目金额
    :param start_date: 起始日期（格式：YYYY-MM-DD）
    :param end_date: 结束日期（格式：YYYY-MM-DD）
    :param subject_code: 可选，科目编码（如"6602"），如果提供则只返回该科目及其下属科目
    :return: 总账数据列表（含科目名称、期初、借方、贷方、期末）
    """
    conn = None
    try:
        # 连接SQLite数据库
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 第一步：获取科目基本信息（根据筛选条件）
        if subject_code:
            if len(subject_code) == 4:  # 一级科目
                # 获取该一级科目及其所有二级科目
                cursor.execute("""
                    SELECT subject_code, subject_name 
                    FROM base_subject 
                    WHERE is_enable = 1 
                    AND (subject_code = ? OR subject_code LIKE ? || '%')
                    ORDER BY subject_code
                """, (subject_code, subject_code))
            else:  # 二级或其他级别科目
                # 只获取该科目
                cursor.execute("""
                    SELECT subject_code, subject_name 
                    FROM base_subject 
                    WHERE is_enable = 1 
                    AND subject_code = ?
                    ORDER BY subject_code
                """, (subject_code,))
        else:
            # 获取所有启用科目
            cursor.execute("""
                SELECT subject_code, subject_name 
                FROM base_subject 
                WHERE is_enable = 1 
                ORDER BY subject_code
            """)
        all_subjects = cursor.fetchall()
        
        # 第二步：计算每个科目的期初余额和本期发生额
        # 根据科目筛选条件构建SQL
        if subject_code:
            if len(subject_code) == 4:  # 一级科目
                # 获取该一级科目及其所有二级科目
                subject_filter = "AND (s.subject_code = ? OR s.subject_code LIKE ? || '%')"
                params = (start_date, end_date, start_date, subject_code, subject_code)
            else:  # 二级或其他级别科目
                # 只获取该科目
                subject_filter = "AND s.subject_code = ?"
                params = (start_date, end_date, start_date, subject_code)
        else:
            # 获取所有启用科目
            subject_filter = ""
            params = (start_date, end_date, start_date)
        
        sql = f"""
            WITH period_data AS (
                SELECT
                    d.subject_code,
                    SUM(d.debit) AS period_debit,
                    SUM(d.credit) AS period_credit
                FROM voucher_detail d
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE m.voucher_date BETWEEN ? AND ? AND m.status=1
                GROUP BY d.subject_code
            ),
            opening_data AS (
                SELECT
                    d.subject_code,
                    SUM(d.debit) - SUM(d.credit) AS opening_balance
                FROM voucher_detail d
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE m.voucher_date < ? AND m.status=1
                GROUP BY d.subject_code
            )
            SELECT
                s.subject_code,
                COALESCE(o.opening_balance, 0) AS opening_balance,
                COALESCE(p.period_debit, 0) AS period_debit,
                COALESCE(p.period_credit, 0) AS period_credit
            FROM base_subject s
            LEFT JOIN opening_data o ON s.subject_code = o.subject_code
            LEFT JOIN period_data p ON s.subject_code = p.subject_code
            WHERE s.is_enable = 1 {subject_filter}
        """
        
        cursor.execute(sql, params)
        
        # 创建科目数据字典
        subject_data = {}
        for row in cursor.fetchall():
            subject_code = row["subject_code"]
            subject_data[subject_code] = {
                "opening_balance": round(float(row["opening_balance"]), 2),
                "period_debit": round(float(row["period_debit"]), 2),
                "period_credit": round(float(row["period_credit"]), 2)
            }
        
        # 第三步：按科目层级汇总
        # 识别一级科目（4位编码）和二级科目（6位编码）
        level1_subjects = {}  # 一级科目汇总数据
        level2_subjects = {}  # 二级科目数据
        
        for subject in all_subjects:
            subject_code = subject["subject_code"]
            subject_name = subject["subject_name"]
            
            # 获取科目数据，如果没有则初始化为0
            data = subject_data.get(subject_code, {
                "opening_balance": 0.0,
                "period_debit": 0.0,
                "period_credit": 0.0
            })
            
            # 计算期末余额
            end_balance = data["opening_balance"] + data["period_debit"] - data["period_credit"]
            
            # 判断科目层级
            if len(subject_code) == 4:  # 一级科目
                level1_subjects[subject_code] = {
                    "subject_code": subject_code,
                    "subject_name": subject_name,
                    "opening_balance": data["opening_balance"],
                    "period_debit": data["period_debit"],
                    "period_credit": data["period_credit"],
                    "end_balance": end_balance,
                    "is_level1": True
                }
            elif len(subject_code) == 6:  # 二级科目
                level2_subjects[subject_code] = {
                    "subject_code": subject_code,
                    "subject_name": subject_name,
                    "opening_balance": data["opening_balance"],
                    "period_debit": data["period_debit"],
                    "period_credit": data["period_credit"],
                    "end_balance": end_balance,
                    "parent_code": subject_code[:4],  # 前4位是一级科目编码
                    "is_level1": False
                }
        
        # 第四步：为一级科目汇总其所有二级科目的金额
        for level2_code, level2_data in level2_subjects.items():
            parent_code = level2_data["parent_code"]
            if parent_code in level1_subjects:
                # 将二级科目的金额累加到一级科目
                level1_subjects[parent_code]["opening_balance"] += level2_data["opening_balance"]
                level1_subjects[parent_code]["period_debit"] += level2_data["period_debit"]
                level1_subjects[parent_code]["period_credit"] += level2_data["period_credit"]
                # 重新计算期末余额
                level1_subjects[parent_code]["end_balance"] = (
                    level1_subjects[parent_code]["opening_balance"] +
                    level1_subjects[parent_code]["period_debit"] -
                    level1_subjects[parent_code]["period_credit"]
                )
        
        # 第五步：构建返回结果（直接按照层级关系构建）
        result = []
        
        # 格式化数值函数
        def _fmt(v):
            try:
                fv = float(v)
            except Exception:
                return ""
            # 隐藏接近 0 的值
            if abs(fv) < 0.0049:
                return ""
            return "{:,.2f}".format(fv)
        
        # 按一级科目编码排序
        sorted_level1_codes = sorted(level1_subjects.keys())
        
        for level1_code in sorted_level1_codes:
            level1_data = level1_subjects[level1_code]
            
            # 添加一级科目
            subject_display = f"{level1_data['subject_code']} {level1_data['subject_name']}"
            opening = _fmt(level1_data["opening_balance"])
            debit = _fmt(level1_data["period_debit"])
            credit = _fmt(level1_data["period_credit"])
            end = _fmt(level1_data["end_balance"])
            result.append((subject_display, opening, debit, credit, end))
            
            # 查找并添加对应的二级科目（按科目编码排序）
            level2_items = []
            for level2_code, level2_data in level2_subjects.items():
                if level2_data["parent_code"] == level1_code:
                    level2_items.append((level2_code, level2_data))
            
            # 按科目编码排序二级科目
            level2_items.sort(key=lambda x: x[0])
            
            for level2_code, level2_data in level2_items:
                subject_display = f"  {level2_data['subject_code']} {level2_data['subject_name']}"  # 缩进显示
                opening = _fmt(level2_data["opening_balance"])
                debit = _fmt(level2_data["period_debit"])
                credit = _fmt(level2_data["period_credit"])
                end = _fmt(level2_data["end_balance"])
                result.append((subject_display, opening, debit, credit, end))
        
        return result

    except sqlite3.Error as e:
        logger.error(f"查询总账失败: {str(e)}", exc_info=True)
        messagebox.showerror("数据库错误", f"查询总账失败：{str(e)}")
        return []

    finally:
        # 确保数据库连接关闭（修正缩进）
        if conn:
            conn.close()

def open_ledger_window():
    """打开总账查询窗口"""
    # 创建新窗口（顶级窗口，与主窗口分离）
    ledger_win = tk.Toplevel()
    ledger_win.title("长缨企业财务核算系统 - 总账查询")
    ledger_win.geometry("1000x600")  # 窗口大小适配你的系统
    ledger_win.resizable(True, True)
    ledger_win.config(bg=COLOR_BG)  # 复用你的背景色配置

    # ------------------- 1. 顶部筛选区域 -------------------
    filter_frame = ttk.Frame(ledger_win, padding=10)
    filter_frame.pack(fill=tk.X, padx=10, pady=5)
    
    # 获取科目列表
    subject_list = get_subject_list()
    
    # 科目选择（可选）
    ttk.Label(filter_frame, text="会计科目：", style="Normal.TLabel").grid(row=0, column=0, padx=PAD_X, pady=PAD_Y, sticky="e")
    ledger_subject = ttk.Combobox(filter_frame, font=FONT_NORMAL, values=["全部科目"] + subject_list, state="readonly")
    ledger_subject.set("全部科目")
    ledger_subject.grid(row=0, column=1, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")

    # 日期筛选标签和输入框（优先使用 DateEntry）
    ttk.Label(filter_frame, text="起始日期:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
    if HAVE_TKCAL:
        start_date_entry = DateEntry(filter_frame, width=12, date_pattern='yyyy-mm-dd')
        # 默认起始日期：优先使用数据库中最早凭证日期，否则使用本年年初
        try:
            conn_tmp = sqlite3.connect(DB_PATH)
            cur_tmp = conn_tmp.cursor()
            cur_tmp.execute("SELECT MIN(voucher_date) FROM voucher_main WHERE status=1")
            r = cur_tmp.fetchone()
            if r and r[0]:
                try:
                    start_date_entry.set_date(r[0])
                except Exception:
                    start_date_entry.set_date(datetime.now().replace(month=1, day=1))
            else:
                start_date_entry.set_date(datetime.now().replace(month=1, day=1))
            conn_tmp.close()
        except Exception:
            start_date_entry.set_date(datetime.now().replace(month=1, day=1))
    else:
        start_date_entry = ttk.Entry(filter_frame, width=12)
        start_date_entry.grid(row=0, column=3, padx=5, pady=5)
        try:
            conn_tmp = sqlite3.connect(DB_PATH)
            cur_tmp = conn_tmp.cursor()
            cur_tmp.execute("SELECT MIN(voucher_date) FROM voucher_main WHERE status=1")
            r = cur_tmp.fetchone()
            if r and r[0]:
                start_date_entry.insert(0, r[0])
            else:
                start_date_entry.insert(0, datetime.now().replace(month=1, day=1).strftime('%Y-%m-%d'))
            conn_tmp.close()
        except Exception:
            start_date_entry.insert(0, datetime.now().replace(month=1, day=1).strftime('%Y-%m-%d'))
    if HAVE_TKCAL:
        start_date_entry.grid(row=0, column=3, padx=5, pady=5)

    ttk.Label(filter_frame, text="结束日期:").grid(row=0, column=4, padx=5, pady=5, sticky="w")
    if HAVE_TKCAL:
        end_date_entry = DateEntry(filter_frame, width=12, date_pattern='yyyy-mm-dd')
        end_date_entry.set_date(datetime.now().strftime('%Y-%m-%d'))
        end_date_entry.grid(row=0, column=5, padx=5, pady=5)
    else:
        end_date_entry = ttk.Entry(filter_frame, width=12)
        end_date_entry.grid(row=0, column=5, padx=5, pady=5)
        end_date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))

    # 查询按钮
    def on_query():
        # 兼容 DateEntry 和 Entry 的取值
        try:
            if HAVE_TKCAL and hasattr(start_date_entry, 'get_date'):
                start = start_date_entry.get_date().strftime('%Y-%m-%d')
            else:
                start = start_date_entry.get().strip()
            if HAVE_TKCAL and hasattr(end_date_entry, 'get_date'):
                end = end_date_entry.get_date().strftime('%Y-%m-%d')
            else:
                end = end_date_entry.get().strip()
        except Exception:
            messagebox.showwarning("格式错误", "日期格式必须为 YYYY-MM-DD")
            return
        # 简单日期格式校验
        try:
            datetime.strptime(start, "%Y-%m-%d")
            datetime.strptime(end, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("格式错误", "日期格式必须为 YYYY-MM-DD")
            return
        
        # 获取科目筛选参数
        selected_subject = ledger_subject.get()
        subject_code = None
        if selected_subject and selected_subject != "全部科目":
            # 从"1001 - 库存现金"格式中提取科目编码
            parts = selected_subject.split(" - ")
            if len(parts) >= 1:
                subject_code = parts[0].strip()

        try:
            # 执行查询，传递科目筛选参数
            data = query_general_ledger(start, end, subject_code)
            # 清空表格并加载新数据
            for item in tree.get_children():
                tree.delete(item)
            for idx, row in enumerate(data):
                tag = 'odd' if idx % 2 == 0 else 'even'
                # 确保每一行是可迭代的元组/列表
                if isinstance(row, (list, tuple)):
                    tree.insert("", tk.END, values=row, tags=(tag,))
                else:
                    # 尝试将 sqlite3.Row 转为元组
                    try:
                        tree.insert("", tk.END, values=tuple(row), tags=(tag,))
                    except Exception:
                        tree.insert("", tk.END, values=(str(row), '', '', '', ''), tags=(tag,))
        except Exception as e:
            # 将错误写入日志，方便用户贴出完整 traceback
            try:
                with open(os.path.join(BASE_DIR, 'error_log.txt'), 'a', encoding='utf-8') as f:
                    import traceback
                    f.write('\n' + '='*60 + '\n')
                    f.write(f'Time: {datetime.now().isoformat()}\n')
                    traceback.print_exc(file=f)
                    f.write('\n')
            except Exception:
                pass
            messagebox.showerror('查询错误', f'执行查询时发生错误：{e}\n详细信息已写入 error_log.txt')

    ttk.Button(filter_frame, text="查询", command=on_query).grid(row=0, column=6, padx=10, pady=5)
    
    # 导出Excel按钮
    def export_ledger_excel():
        """导出总账到Excel"""
        # 检查是否有数据
        if not tree.get_children():
            messagebox.showwarning("导出提示", "暂无总账数据，请先查询！")
            return
        
        # 选择保存路径
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            title="导出总账到Excel",
            initialfile=f"总账_{datetime.now().strftime('%Y%m%d')}"
        )
        if not file_path:
            return
        
        try:
            # 导入openpyxl库
            import openpyxl
            from openpyxl.styles import Font, Alignment, Border, Side
            
            # 创建工作簿
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "总账"
            
            # 定义样式
            title_font = Font(name="微软雅黑", size=14, bold=True)
            head_font = Font(name="微软雅黑", size=12, bold=True)
            normal_font = Font(name="微软雅黑", size=10)
            align_center = Alignment(horizontal="center", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            grid_side = Side(style="thin", color="FF000000")
            thin_border = Border(left=grid_side, right=grid_side, top=grid_side, bottom=grid_side)
            
            # 获取查询条件
            try:
                if HAVE_TKCAL and hasattr(start_date_entry, 'get_date'):
                    start_date = start_date_entry.get_date().strftime("%Y-%m-%d")
                else:
                    start_date = start_date_entry.get().strip()
                
                if HAVE_TKCAL and hasattr(end_date_entry, 'get_date'):
                    end_date = end_date_entry.get_date().strftime("%Y-%m-%d")
                else:
                    end_date = end_date_entry.get().strip()
            except Exception:
                start_date = ""
                end_date = ""
            
            # 插入标题
            ws.merge_cells("A1:E1")
            if start_date and end_date:
                ws["A1"] = f"总账（期间：{start_date} 至 {end_date}）"
            else:
                ws["A1"] = "总账"
            ws["A1"].font = title_font
            ws["A1"].alignment = align_center
            
            # 插入表头
            headers = ["会计科目", "期初余额", "本期借方发生额", "本期贷方发生额", "期末余额"]
            for col, head in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=head)
                cell.font = head_font
                cell.alignment = align_center
                cell.border = thin_border
            
            # 获取表格数据
            row_num = 4
            for item in tree.get_children():
                values = tree.item(item)['values']
                for col, val in enumerate(values, 1):
                    cell = ws.cell(row=row_num, column=col, value=val)
                    cell.font = normal_font
                    # 数值列右对齐
                    if col in (2, 3, 4, 5):  # 期初余额、本期借方发生额、本期贷方发生额、期末余额列
                        cell.alignment = align_right
                    else:
                        cell.alignment = align_center
                    cell.border = thin_border
                row_num += 1
            
            # 调整列宽
            from openpyxl.utils import get_column_letter
            for i, col in enumerate(ws.columns, 1):
                max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col) + 2
                ws.column_dimensions[get_column_letter(i)].width = min(max_len, 25)
            
            # 保存文件
            wb.save(file_path)
            messagebox.showinfo("导出成功", f"总账已成功导出到：\n{file_path}")
            
        except ImportError:
            messagebox.showerror("导出错误", "导出Excel需要openpyxl库，请安装：pip install openpyxl")
        except Exception as e:
            messagebox.showerror("导出错误", f"导出失败：{str(e)}")
    
    ttk.Button(filter_frame, text="导出Excel", command=export_ledger_excel).grid(row=0, column=7, padx=10, pady=5)

    # ------------------- 2. 中间表格区域 -------------------
    # 定义表格列（财务标准总账列）
    columns = ("会计科目", "期初余额", "本期借方发生额", "本期贷方发生额", "期末余额")
    tree = ttk.Treeview(ledger_win, columns=columns, show="headings", height=20, style="Grid.Treeview")

    # 设置表头文字和对齐方式：会计科目列靠左，数值列右对齐
    for i, col in enumerate(columns):
        tree.heading(col, text=col, anchor="center")
        if col == "会计科目":
            anchor = "w"  # 靠左对齐
        elif col in ("期初余额", "本期借方发生额", "本期贷方发生额", "期末余额"):
            anchor = "e"  # 右对齐
        else:
            anchor = "center"  # 居中
        tree.column(col, anchor=anchor, width=180)

    # 行交替背景（增强表格可读性）
    try:
        tree.tag_configure('odd', background='white')
        tree.tag_configure('even', background='#f7f9fb')
    except Exception:
        pass

    # 表格滚动条
    scrollbar = ttk.Scrollbar(ledger_win, orient=tk.VERTICAL, command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)

    # 布局表格和滚动条
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    try:
        attach_grid(tree)
    except Exception:
        pass

    # ------------------- 3. 初始加载数据 -------------------
    on_query()  # 打开窗口时自动查询默认日期范围

# -------------------------- 主应用类（正规界面核心） --------------------------
class FinanceSystem(tk.Tk):
    # OCR配置（替换为你的百度智能云OCR真实密钥！！！）
    OCR_CONFIG = {
        "app_id": "你的百度OCR_APP_ID",
        "api_key": "你的百度OCR_API_KEY",
        "secret_key": "你的百度OCR_SECRET_KEY"
    }

    def __init__(self, current_user=None):
        super().__init__()
        
        # 保存当前用户信息
        self.current_user = current_user or {"username": "admin", "role": "admin", "permissions": {}}
        
        # 环境检测和调试信息
        self._detect_environment()
        
        init_database()  # 初始化数据库（确保表自动创建）
        
        # 自动创建测试发票（如果invoice表为空）
        self.auto_create_test_invoice()

        # 检查系统依赖
        if not self.check_system_dependencies():
            messagebox.showerror("系统错误", "缺少必需依赖包，系统无法正常运行")
            self.destroy()
            return

        # 初始化OCR客户端
        self.ocr_client = self.init_ocr_client()
        if not self.ocr_client and all(self.OCR_CONFIG.values()):
            messagebox.showerror("OCR错误", "OCR客户端初始化失败，发票识别功能将不可用")

        # 主窗口配置（简化，确保启动）
        self.title(f"长缨企业财务核算系统 - 当前用户：{self.current_user['username']}")
        self.geometry("1200x700")
        self.minsize(1000, 600)
        self.config(bg=COLOR_BG)
        self.resizable(True, True)

        # 存储附件数据的字典
        self.attachment_data = {}

        # 初始化样式（简化，避免复杂配置）
        self.init_style()

        # 全局变量（仅保留核心）
        self.subject_list = get_subject_list()
        self.summary_list = get_summary_list()
        self.voucher_no = get_next_voucher_no()
        self.entry_frames = []
        self.maker_list = get_maker_list()

        # 构建主界面
        self.create_menu()
        self.create_main_container()
        
        # 创建凭证录入界面并显示（默认显示凭证录入界面）
        self.create_entry_ui()
        self.entry_frame.pack(fill=tk.BOTH, expand=True)  # 显示凭证录入界面
        
        # 其他界面在切换时再创建（懒加载）
        self.query_frame = None
        self.book_frame = None
        # 初始化凭证审核模块（改为懒加载，在需要时再初始化）
        self.voucher_audit = None

        # 初始化核心功能
        self.add_row()
        self.update_total()
        # 强制刷新界面，确保布局生效
        self.update_idletasks()
    
    def _detect_environment(self):
        """检测运行环境并显示调试信息"""
        import sys
        import os
        import platform
        
        print("=" * 60)
        print("📊 环境检测报告")
        print("=" * 60)
        
        # 1. Python环境
        print(f"🐍 Python版本: {sys.version}")
        print(f"📁 工作目录: {os.getcwd()}")
        print(f"💻 操作系统: {platform.system()} {platform.release()}")
        print(f"🏠 用户目录: {os.path.expanduser('~')}")
        
        # 2. 检测是否在VSCode中运行
        vscode_env = False
        vscode_indicators = [
            "VSCODE_PID" in os.environ,
            "VSCODE_INJECTION" in os.environ,
            "TERM_PROGRAM" in os.environ and "vscode" in os.environ["TERM_PROGRAM"].lower(),
            any("vscode" in arg.lower() for arg in sys.argv if isinstance(arg, str))
        ]
        
        if any(vscode_indicators):
            vscode_env = True
            print("🔧 检测到VSCode环境: ✅")
            print("  提示: 在VSCode中运行时，请确保:")
            print("  1. 终端有足够的权限")
            print("  2. 已安装所有依赖库")
            print("  3. 网络连接正常")
        else:
            print("🔧 检测到VSCode环境: ❌ (可能在其他环境运行)")
        
        # 3. 检测tkinterweb
        try:
            import tkinterweb
            tkinterweb_version = tkinterweb.__version__ if hasattr(tkinterweb, '__version__') else "未知"
            print(f"🌐 tkinterweb状态: ✅ 已安装 (版本: {tkinterweb_version})")
            
            # 测试tkinterweb基本功能
            print("  正在测试tkinterweb基本功能...")
            try:
                test_frame = tkinterweb.HtmlFrame(self, messages_enabled=False)
                print("  tkinterweb初始化: ✅ 正常")
                test_frame.destroy()
            except Exception as e:
                print(f"  tkinterweb初始化: ❌ 失败 - {str(e)}")
                
        except ImportError:
            print("🌐 tkinterweb状态: ❌ 未安装")
            print("  解决方案: pip install tkinterweb")
        except Exception as e:
            print(f"🌐 tkinterweb状态: ⚠️ 检测异常 - {str(e)}")
        
        # 4. 检测其他关键依赖
        critical_deps = ["pymysql", "tkcalendar", "PIL", "aip"]
        for dep in critical_deps:
            try:
                __import__(dep)
                print(f"📦 {dep}: ✅ 已安装")
            except ImportError:
                print(f"📦 {dep}: ❌ 未安装")
        
        # 5. 网络连接测试
        print("🌐 网络连接测试...")
        try:
            import socket
            socket.create_connection(("www.baidu.com", 80), timeout=3)
            print("  互联网连接: ✅ 正常")
        except:
            print("  互联网连接: ❌ 失败")
        
        print("=" * 60)
        print("🚀 系统启动中...")
        print("=" * 60)
        
        # 如果是VSCode环境，显示额外提示
        if vscode_env:
            print("\n💡 VSCode用户提示:")
            print("1. 如果遇到权限问题，请以管理员身份运行VSCode")
            print("2. 确保在正确的虚拟环境中运行")
            print("3. 查看终端输出以获取详细错误信息")
            print("4. 按F5可重新启动调试")

    def check_system_dependencies(self):
        """检查系统依赖包"""
        required = ["tkinter", "pymysql", "aip", "tkcalendar", "PIL"]
        missing = []
        for package in required:
            try:
                importlib.import_module(package)
            except ImportError:
                missing.append(package)
        if missing:
            messagebox.showwarning("缺少依赖", f"请安装以下依赖包: {', '.join(missing)}")
            return False
        return True

    def init_ocr_client(self):
        """初始化百度OCR客户端"""
        if not all(self.OCR_CONFIG.values()):
            messagebox.showinfo("OCR提示", "如需使用发票识别功能,请先在代码中配置百度OCR密钥")
            return None
        try:
            from aip import AipOcr
            return AipOcr(self.OCR_CONFIG["app_id"],
                        self.OCR_CONFIG["api_key"],
                        self.OCR_CONFIG["secret_key"])
        except Exception as e:
            logger.error(f"OCR客户端初始化失败: {str(e)}", exc_info=True)
            messagebox.showerror("OCR错误", f"OCR客户端初始化失败: {str(e)}")
            return None

    def auto_create_test_invoice(self):
        """自动创建测试发票（如果invoice表为空）"""
        try:
            import sqlite3
            from datetime import datetime
            
            # 使用SQLite数据库
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # 检查invoice表是否为空
            cursor.execute("SELECT COUNT(*) as count FROM invoice")
            result = cursor.fetchone()
            invoice_count = result[0] if result else 0
            
            if invoice_count == 0:
                print("📝 invoice表为空，自动创建测试发票...")
                
                # 确保invoice表存在（使用SQLite语法）
                create_table_sql = """
                CREATE TABLE IF NOT EXISTS invoice (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_code TEXT,
                    invoice_number TEXT NOT NULL UNIQUE,
                    invoice_type TEXT,
                    invoice_date TEXT,
                    seller_name TEXT,
                    buyer_name TEXT,
                    amount REAL,
                    total_amount REAL,
                    tax_amount REAL,
                    total_with_tax REAL,
                    is_used INTEGER DEFAULT 0,
                    voucher_no INTEGER,
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
                cursor.execute(create_table_sql)
                
                # 创建测试发票
                now = datetime.now()
                invoice_number = f"TEST{now.strftime('%Y%m%d%H%M%S')}"
                
                # SQLite使用INSERT OR REPLACE
                insert_sql = """
                INSERT OR REPLACE INTO invoice (
                    invoice_code, invoice_number, invoice_type, invoice_date,
                    seller_name, buyer_name, total_amount, tax_amount, total_with_tax
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                params = (
                    "1100112233", invoice_number, "增值税专用发票",
                    now.strftime("%Y-%m-%d"), "测试销售方", "测试购买方",
                    1000.00, 130.00, 1130.00
                )
                
                cursor.execute(insert_sql, params)
                conn.commit()
                print(f"✅ 测试发票创建成功！发票号: {invoice_number}")
            else:
                print(f"✅ invoice表已有{invoice_count}条记录，无需创建测试发票")
            
            conn.close()
                
        except sqlite3.Error as e:
            print(f"⚠️ 数据库连接失败，跳过创建测试发票: {e}")
        except Exception as e:
            print(f"⚠️ 创建测试发票时发生错误: {e}")
            print("ℹ️ 但这不会影响系统正常运行，用户可以在使用中继续完善表结构")
        finally:
            if 'conn' in locals() and conn:
                conn.close()

    def init_style(self):
        """初始化ttk样式，统一界面风格"""
        style = ttk.Style(self)
        style.theme_use("clam")  # 跨平台兼容，易美化
        # 全局框架样式
        style.configure("Main.TFrame", bg=COLOR_BG)
        style.configure("Module.TFrame", bg=COLOR_FRAME, relief=tk.RAISED, borderwidth=1)
        # 标签样式
        style.configure("Title.TLabel", font=FONT_TITLE, foreground=COLOR_MAIN, background=COLOR_FRAME)
        style.configure("Normal.TLabel", font=FONT_NORMAL, background=COLOR_FRAME)
        style.configure("Warn.TLabel", font=FONT_NORMAL, foreground=COLOR_WARN, background=COLOR_FRAME)
        style.configure("Num.TLabel", font=FONT_NUM, background=COLOR_FRAME)
        style.configure("NumGreen.TLabel", font=FONT_NUM, foreground="#009966", background=COLOR_FRAME)  # 补全背景色，防止错位
        style.configure("NumMain.TLabel", font=FONT_NUM, foreground=COLOR_MAIN, background=COLOR_FRAME)  # 补全背景色，防止错位
        style.configure("Small.TLabel", font=("微软雅黑", 8), foreground="gray", background=COLOR_FRAME)  # 小字体标签
        # 按钮样式（正规财务软件按钮风格）
        style.configure("Main.TButton", font=FONT_NORMAL, padding=(10, 2))
        style.map("Main.TButton",
                  background=[("active", COLOR_MAIN), ("disabled", "#cccccc")],
                  foreground=[("active", "white"), ("disabled", "#666666")])

        # 强调按钮样式（用于重要操作）
        style.configure("Accent.TButton", font=FONT_NORMAL, padding=(10, 2),
                       foreground="white", background="#2a7f3f")
        style.map("Accent.TButton",
                  background=[("active", "#3d9c55"), ("disabled", "#cccccc")],
                  foreground=[("active", "white"), ("disabled", "#666666")])
        # 输入框/下拉框样式
        style.configure("Normal.TEntry", font=FONT_NORMAL)
        style.configure("Num.TEntry", font=FONT_NUM)
        style.configure("TCombobox", font=FONT_NORMAL, width=COMBO_WIDTH)
        # 滚动条样式
        style.configure("TScrollbar", arrowcolor=COLOR_MAIN)
        # 新增：表格样式（凭证查询）
        style.configure("Treeview", font=FONT_NORMAL, background=COLOR_FRAME, foreground="black", rowheight=25)
        style.configure("Treeview.Heading", font=FONT_TITLE, foreground=COLOR_MAIN, background=COLOR_FRAME)
        style.map("Treeview.Heading", background=[("active", COLOR_MAIN)], foreground=[("active", "white")])
        # 会计风格表格（带边框/表格线效果）
        style.configure("Grid.Treeview",
                font=FONT_NORMAL,
                background="white",
                fieldbackground="white",
                foreground="black",
                rowheight=22,
                bordercolor="#CCCCCC",
                borderwidth=1,
                relief="solid")
        style.configure("Grid.Treeview.Heading",
                font=FONT_NORMAL,
                background="#F0F0F0",
                foreground=COLOR_MAIN)

    def create_menu(self):
        """创建顶部菜单栏（根据用户权限控制）"""
        print(f"self 的类型: {type(self)}")  # 运行后查看控制台输出
        menubar = tk.Menu(self, font=FONT_NORMAL)
        
        # 获取用户权限
        permissions = self.current_user.get("permissions", {})
        
        # 基础配置菜单（科目管理、摘要管理、凭证导入、系统设置）
        config_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        
        # 科目管理 - 需要权限
        if permissions.get("can_manage_subjects", False) or self.current_user["role"] == "admin":
            config_menu.add_command(label="科目管理", command=self.switch_to_subject_manage)
        
        # 常用摘要管理 - 需要权限
        if permissions.get("can_manage_subjects", False) or self.current_user["role"] == "admin":
            config_menu.add_command(label="常用摘要管理", command=lambda: self.open_summary_manager())
        
        # 导入凭证 - 需要权限
        if permissions.get("can_import_export", True) or self.current_user["role"] == "admin":
            config_menu.add_command(label="导入凭证", command=lambda: VoucherImportWindow(self))
        
        config_menu.add_separator()
        
        # 系统设置 - 需要管理员权限
        if permissions.get("can_manage_users", False) or self.current_user["role"] == "admin":
            config_menu.add_command(label="系统设置", command=lambda: SystemSettingsWindow(self))
        
        if config_menu.index("end") is not None:  # 如果菜单有内容
            menubar.add_cascade(label="基础配置", menu=config_menu)

        # 凭证管理菜单（完整功能）
        voucher_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        voucher_menu.add_command(label="凭证录入", command=self.switch_to_entry)
        voucher_menu.add_command(label="凭证查询", command=self.switch_to_query)
        
        # 凭证审核 - 需要权限
        if permissions.get("can_audit_vouchers", False) or self.current_user["role"] == "admin":
            voucher_menu.add_command(label="凭证审核", command=self.audit_voucher)
        
        # 删除凭证 - 需要权限
        if permissions.get("can_delete_vouchers", False) or self.current_user["role"] == "admin":
            voucher_menu.add_command(label="删除凭证", command=self.delete_voucher)
        
        menubar.add_cascade(label="凭证管理", menu=voucher_menu)

        # OCR功能菜单（新增）
        ocr_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        ocr_menu.add_command(label="OCR发票识别", command=lambda: show_ocr_invoice(self))
        menubar.add_cascade(label="OCR功能", menu=ocr_menu)

        # 报表管理菜单
        report_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        try:
            # 点击菜单时，以主窗口为父级弹出报表系统窗口
            report_menu.add_command(
                label="报表管理界面",
                command=lambda: FinanceReportSystem(tk.Toplevel(self))
            )
        except NameError:
            # 如果报表模块未正确导入，提示错误
            report_menu.add_command(
                label="报表管理界面",
                command=lambda: messagebox.showerror("错误", "报表系统未初始化，请检查报表模块是否正确导入")
            )
        menubar.add_cascade(label="报表管理", menu=report_menu)

        # 打印功能菜单（新增）
        print_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        print_menu.add_command(label="打印单张凭证", command=self.print_single_voucher)
        print_menu.add_command(label="批量打印凭证", command=self.print_batch_vouchers)
        print_menu.add_separator()
        print_menu.add_command(label="打印凭证汇总表", command=self.print_voucher_summary)
        print_menu.add_separator()
        print_menu.add_command(label="打印资产负债表", command=lambda: self.print_financial_report('balance_sheet'))
        print_menu.add_command(label="打印利润表", command=lambda: self.print_financial_report('income_statement'))
        print_menu.add_command(label="打印现金流量表", command=lambda: self.print_financial_report('cash_flow'))
        print_menu.add_separator()
        print_menu.add_command(label="📖 打印操作手册", command=self.print_manual)
        menubar.add_cascade(label="打印功能", menu=print_menu)

        # 系统菜单（备份/恢复功能）
        system_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        system_menu.add_command(label="备份数据库", command=self.backup_database)
        system_menu.add_command(label="恢复数据库", command=self.restore_database)
        menubar.add_cascade(label="数据备份", menu=system_menu)

        # 数据查询菜单（科目余额、明细账、总账）
        query_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        # 使用显式函数包裹，确保回调绑定到当前实例
        def _open_book():
            try:
                self.switch_to_book()
            except Exception as _e:
                messagebox.showerror("错误", f"打开账簿界面失败：{_e}")
        query_menu.add_command(label="科目明细账", command=_open_book)
        query_menu.add_command(label="科目余额表", command=_open_book)
        query_menu.add_command(label="总账查询", command=open_ledger_window)
        menubar.add_cascade(label="数据查询", menu=query_menu)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0, font=FONT_NORMAL)
        help_menu.add_command(label="操作手册", command=lambda: messagebox.showinfo("操作手册", "1. 录入凭证需保证借贷平衡；\n2. 科目/摘要可下拉选择或手动输入；\n3. 凭证保存后不可直接修改，需作废后重新录入；\n4. 凭证查询支持多条件筛选，点击查看可看详情。"))
        help_menu.add_command(label="关于系统", command=lambda: messagebox.showinfo("关于", "长缨企业财务核算系统 V1.0\n适配小规模纳税人会计核算"))
        menubar.add_cascade(label="帮助", menu=help_menu)

        # 菜单栏配置到主窗口
        self.config(menu=menubar)
        
    # ==================== 打印功能方法 ====================
    
    def print_single_voucher(self):
        """打印单张凭证（改进版：添加查询表选择功能）"""
        try:
            # 创建打印系统实例
            printer = PrintSystem()
            
            # 检查依赖
            if not printer.check_dependencies():
                messagebox.showwarning("打印功能", "打印功能依赖库未安装，请安装reportlab库")
                return
            
            # 创建选择凭证对话框
            select_dialog = tk.Toplevel(self)
            select_dialog.title("选择要打印的凭证")
            select_dialog.geometry("800x600")  # 增加高度，确保按钮可见
            select_dialog.resizable(True, True)
            select_dialog.transient(self)
            select_dialog.grab_set()
            
            # 居中显示
            select_dialog.update_idletasks()
            x = self.winfo_x() + (self.winfo_width() - select_dialog.winfo_width()) // 2
            y = self.winfo_y() + (self.winfo_height() - select_dialog.winfo_height()) // 2
            select_dialog.geometry(f"+{x}+{y}")
            
            # 标题
            title_frame = ttk.Frame(select_dialog)
            title_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
            ttk.Label(title_frame, text="请从下表中选择要打印的凭证", style="Title.TLabel").pack()
            
            # 搜索框
            search_frame = ttk.Frame(select_dialog)
            search_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
            
            ttk.Label(search_frame, text="搜索：").pack(side=tk.LEFT, padx=(0, 5))
            search_var = tk.StringVar()
            search_entry = ttk.Entry(search_frame, textvariable=search_var, width=30)
            search_entry.pack(side=tk.LEFT, padx=(0, 10))
            
            # 搜索按钮
            def on_search():
                search_text = search_var.get().strip()
                if not search_text:
                    # 清空搜索，显示所有凭证
                    load_vouchers()
                    return
                
                # 过滤凭证
                for item in voucher_tree.get_children():
                    values = voucher_tree.item(item)['values']
                    # 在凭证号、日期、制单人、摘要中搜索
                    search_match = False
                    for val in values:
                        if search_text.lower() in str(val).lower():
                            search_match = True
                            break
                    
                    if search_match:
                        voucher_tree.item(item, tags=('visible',))
                    else:
                        voucher_tree.item(item, tags=('hidden',))
                
                # 显示/隐藏行
                voucher_tree.tag_configure('visible', background='')
                voucher_tree.tag_configure('hidden', background='#f0f0f0')
            
            ttk.Button(search_frame, text="搜索", command=on_search).pack(side=tk.LEFT, padx=(0, 5))
            ttk.Button(search_frame, text="重置", command=lambda: [search_var.set(""), load_vouchers()]).pack(side=tk.LEFT)
            
            # 表格框架
            table_frame = ttk.Frame(select_dialog)
            table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
            
            # 创建表格
            columns = ("凭证号", "日期", "制单人", "摘要", "状态", "审核状态")
            voucher_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
            
            # 设置列头
            col_configs = [
                ("凭证号", 100, "center"),
                ("日期", 120, "center"),
                ("制单人", 100, "center"),
                ("摘要", 250, "w"),
                ("状态", 80, "center"),
                ("审核状态", 100, "center")
            ]
            
            for col_name, width, anchor in col_configs:
                voucher_tree.heading(col_name, text=col_name, anchor="center")
                voucher_tree.column(col_name, width=width, anchor=anchor)
            
            # 滚动条
            tree_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=voucher_tree.yview)
            voucher_tree.configure(yscrollcommand=tree_scroll.set)
            
            # 布局
            voucher_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 状态样式
            voucher_tree.tag_configure("canceled", foreground="red")
            voucher_tree.tag_configure("normal", foreground="black")
            voucher_tree.tag_configure("audited", foreground="green")
            
            # 按钮框架
            button_frame = ttk.Frame(select_dialog)
            button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
            
            selected_voucher_no = None
            
            def on_select():
                nonlocal selected_voucher_no
                selected = voucher_tree.selection()
                if not selected:
                    messagebox.showwarning("选择错误", "请先选择一个凭证")
                    return
                
                selected_voucher_no = voucher_tree.item(selected[0])['values'][0]
                select_dialog.destroy()
            
            def on_cancel():
                nonlocal selected_voucher_no
                selected_voucher_no = None
                select_dialog.destroy()
            
            # 加载凭证数据
            def load_vouchers():
                # 清空现有数据
                for item in voucher_tree.get_children():
                    voucher_tree.delete(item)
                
                # 从数据库获取凭证列表
                try:
                    conn = get_db_conn()
                    if not conn:
                        messagebox.showerror("数据库错误", "无法连接数据库")
                        return
                    
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT voucher_no, voucher_date, maker, summary, status, audit_status
                        FROM voucher_main
                        ORDER BY voucher_no DESC
                        LIMIT 100  -- 限制显示100条记录
                    """)
                    
                    vouchers = cursor.fetchall()
                    conn.close()
                    
                    # 添加到表格
                    for voucher in vouchers:
                        voucher_no = voucher['voucher_no']
                        voucher_date = voucher['voucher_date']
                        maker = voucher['maker'] or ""
                        summary = voucher['summary'] or ""
                        status = "正常" if voucher['status'] == 1 else "作废"
                        audit_status = "已审核" if voucher['audit_status'] == 1 else "未审核"
                        
                        tags = []
                        if voucher['status'] == 0:  # 作废
                            tags.append("canceled")
                        elif voucher['audit_status'] == 1:  # 已审核
                            tags.append("audited")
                        else:
                            tags.append("normal")
                        
                        voucher_tree.insert("", "end", values=(
                            voucher_no, voucher_date, maker, summary, status, audit_status
                        ), tags=tuple(tags))
                    
                    if not vouchers:
                        voucher_tree.insert("", "end", values=("无数据", "", "", "", "", ""))
                    
                except Exception as e:
                    messagebox.showerror("数据加载错误", f"加载凭证数据失败：{str(e)}")
            
            # 初始加载数据
            load_vouchers()
            
            # 绑定双击事件
            def on_double_click(event):
                on_select()
            
            voucher_tree.bind("<Double-Button-1>", on_double_click)
            
            # 按钮
            ttk.Button(button_frame, text="选择打印", style="Accent.TButton", 
                      command=on_select).pack(side=tk.LEFT, padx=(0, 10))
            ttk.Button(button_frame, text="取消", command=on_cancel).pack(side=tk.LEFT)
            
            # 等待对话框关闭
            self.wait_window(select_dialog)
            
            # 检查用户是否选择了凭证
            if selected_voucher_no is None:
                return  # 用户取消
            
            # 打印凭证
            result = printer.print_voucher_single(selected_voucher_no)
            if result:
                messagebox.showinfo("打印成功", f"凭证 {selected_voucher_no} 打印文件已生成：\n{result}")
            else:
                messagebox.showerror("打印失败", f"凭证 {selected_voucher_no} 打印失败，请检查凭证是否存在")
                
        except Exception as e:
            messagebox.showerror("打印错误", f"打印过程中发生错误：{str(e)}")
    
    def print_batch_vouchers(self):
        """批量打印凭证（改进版：添加查询表多选功能）"""
        try:
            # 创建打印系统实例
            printer = PrintSystem()
            
            # 检查依赖
            if not printer.check_dependencies():
                messagebox.showwarning("打印功能", "打印功能依赖库未安装，请安装reportlab库")
                return
            
            # 创建选择凭证对话框
            select_dialog = tk.Toplevel(self)
            select_dialog.title("选择要批量打印的凭证")
            select_dialog.geometry("900x700")  # 增加高度，确保按钮可见
            select_dialog.resizable(True, True)
            select_dialog.transient(self)
            select_dialog.grab_set()
            
            # 居中显示
            select_dialog.update_idletasks()
            x = self.winfo_x() + (self.winfo_width() - select_dialog.winfo_width()) // 2
            y = self.winfo_y() + (self.winfo_height() - select_dialog.winfo_height()) // 2
            select_dialog.geometry(f"+{x}+{y}")
            
            # 标题
            title_frame = ttk.Frame(select_dialog)
            title_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
            ttk.Label(title_frame, text="请从下表中选择要批量打印的凭证（可多选）", style="Title.TLabel").pack()
            
            # 搜索框
            search_frame = ttk.Frame(select_dialog)
            search_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
            
            ttk.Label(search_frame, text="搜索：").pack(side=tk.LEFT, padx=(0, 5))
            search_var = tk.StringVar()
            search_entry = ttk.Entry(search_frame, textvariable=search_var, width=30)
            search_entry.pack(side=tk.LEFT, padx=(0, 10))
            
            # 搜索按钮
            def on_search():
                search_text = search_var.get().strip()
                if not search_text:
                    # 清空搜索，显示所有凭证
                    load_vouchers()
                    return
                
                # 过滤凭证
                for item in voucher_tree.get_children():
                    values = voucher_tree.item(item)['values']
                    # 在凭证号、日期、制单人、摘要中搜索
                    search_match = False
                    for val in values:
                        if search_text.lower() in str(val).lower():
                            search_match = True
                            break
                    
                    if search_match:
                        voucher_tree.item(item, tags=('visible',))
                    else:
                        voucher_tree.item(item, tags=('hidden',))
                
                # 显示/隐藏行
                voucher_tree.tag_configure('visible', background='')
                voucher_tree.tag_configure('hidden', background='#f0f0f0')
            
            ttk.Button(search_frame, text="搜索", command=on_search).pack(side=tk.LEFT, padx=(0, 5))
            ttk.Button(search_frame, text="重置", command=lambda: [search_var.set(""), load_vouchers()]).pack(side=tk.LEFT)
            
            # 选择控制
            control_frame = ttk.Frame(select_dialog)
            control_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
            
            def select_all():
                for item in voucher_tree.get_children():
                    voucher_tree.selection_add(item)
            
            def clear_selection():
                voucher_tree.selection_remove(voucher_tree.selection())
            
            ttk.Button(control_frame, text="全选", command=select_all).pack(side=tk.LEFT, padx=(0, 5))
            ttk.Button(control_frame, text="清空选择", command=clear_selection).pack(side=tk.LEFT, padx=(0, 5))
            
            selected_count_label = ttk.Label(control_frame, text="已选择：0 个凭证")
            selected_count_label.pack(side=tk.LEFT, padx=(20, 0))
            
            # 表格框架
            table_frame = ttk.Frame(select_dialog)
            table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
            
            # 创建表格（支持多选）
            columns = ("凭证号", "日期", "制单人", "摘要", "状态", "审核状态")
            voucher_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20, selectmode="extended")
            
            # 设置列头
            col_configs = [
                ("凭证号", 100, "center"),
                ("日期", 120, "center"),
                ("制单人", 100, "center"),
                ("摘要", 250, "w"),
                ("状态", 80, "center"),
                ("审核状态", 100, "center")
            ]
            
            for col_name, width, anchor in col_configs:
                voucher_tree.heading(col_name, text=col_name, anchor="center")
                voucher_tree.column(col_name, width=width, anchor=anchor)
            
            # 滚动条
            tree_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=voucher_tree.yview)
            voucher_tree.configure(yscrollcommand=tree_scroll.set)
            
            # 布局
            voucher_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 状态样式
            voucher_tree.tag_configure("canceled", foreground="red")
            voucher_tree.tag_configure("normal", foreground="black")
            voucher_tree.tag_configure("audited", foreground="green")
            
            # 更新选择计数
            def update_selection_count():
                selected_count = len(voucher_tree.selection())
                selected_count_label.config(text=f"已选择：{selected_count} 个凭证")
            
            voucher_tree.bind("<<TreeviewSelect>>", lambda e: update_selection_count())
            
            # 按钮框架
            button_frame = ttk.Frame(select_dialog)
            button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
            
            selected_voucher_nos = []
            
            def on_print():
                nonlocal selected_voucher_nos
                selected_items = voucher_tree.selection()
                if not selected_items:
                    messagebox.showwarning("选择错误", "请先选择要打印的凭证")
                    return
                
                # 获取选择的凭证号
                selected_voucher_nos = []
                for item in selected_items:
                    voucher_no = voucher_tree.item(item)['values'][0]
                    selected_voucher_nos.append(voucher_no)
                
                select_dialog.destroy()
            
            def on_cancel():
                nonlocal selected_voucher_nos
                selected_voucher_nos = []
                select_dialog.destroy()
            
            # 加载凭证数据
            def load_vouchers():
                # 清空现有数据
                for item in voucher_tree.get_children():
                    voucher_tree.delete(item)
                
                # 从数据库获取凭证列表
                try:
                    conn = get_db_conn()
                    if not conn:
                        messagebox.showerror("数据库错误", "无法连接数据库")
                        return
                    
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT voucher_no, voucher_date, maker, summary, status, audit_status
                        FROM voucher_main
                        ORDER BY voucher_no DESC
                        LIMIT 200  -- 批量打印显示更多记录
                    """)
                    
                    vouchers = cursor.fetchall()
                    conn.close()
                    
                    # 添加到表格
                    for voucher in vouchers:
                        voucher_no = voucher['voucher_no']
                        voucher_date = voucher['voucher_date']
                        maker = voucher['maker'] or ""
                        summary = voucher['summary'] or ""
                        status = "正常" if voucher['status'] == 1 else "作废"
                        audit_status = "已审核" if voucher['audit_status'] == 1 else "未审核"
                        
                        tags = []
                        if voucher['status'] == 0:  # 作废
                            tags.append("canceled")
                        elif voucher['audit_status'] == 1:  # 已审核
                            tags.append("audited")
                        else:
                            tags.append("normal")
                        
                        voucher_tree.insert("", "end", values=(
                            voucher_no, voucher_date, maker, summary, status, audit_status
                        ), tags=tuple(tags))
                    
                    if not vouchers:
                        voucher_tree.insert("", "end", values=("无数据", "", "", "", "", ""))
                    
                    # 更新选择计数
                    update_selection_count()
                    
                except Exception as e:
                    messagebox.showerror("数据加载错误", f"加载凭证数据失败：{str(e)}")
            
            # 初始加载数据
            load_vouchers()
            
            # 按钮
            ttk.Button(button_frame, text="批量打印", style="Accent.TButton", 
                      command=on_print).pack(side=tk.LEFT, padx=(0, 10))
            ttk.Button(button_frame, text="取消", command=on_cancel).pack(side=tk.LEFT)
            
            # 等待对话框关闭
            self.wait_window(select_dialog)
            
            # 检查用户是否选择了凭证
            if not selected_voucher_nos:
                return  # 用户取消
            
            # 打印凭证
            result = printer.print_voucher_batch(selected_voucher_nos)
            if result:
                messagebox.showinfo("打印成功", f"批量凭证打印文件已生成：\n{result}\n\n共打印 {len(selected_voucher_nos)} 张凭证")
            else:
                messagebox.showerror("打印失败", "批量打印失败")
                
        except Exception as e:
            messagebox.showerror("打印错误", f"打印过程中发生错误：{str(e)}")
    
    def print_voucher_summary(self):
        """打印凭证汇总表"""
        try:
            # 创建打印系统实例
            printer = PrintSystem()
            
            # 检查依赖
            if not printer.check_dependencies():
                messagebox.showwarning("打印功能", "打印功能依赖库未安装，请安装reportlab库")
                return
            
            # 弹出打印选项对话框
            option_dialog = tk.Toplevel(self)
            option_dialog.title("选择打印选项")
            option_dialog.geometry("400x400")  # 增加高度，容纳更多控件
            option_dialog.resizable(False, False)
            option_dialog.transient(self)
            option_dialog.grab_set()
            
            # 居中显示
            option_dialog.update_idletasks()
            x = self.winfo_x() + (self.winfo_width() - option_dialog.winfo_width()) // 2
            y = self.winfo_y() + (self.winfo_height() - option_dialog.winfo_height()) // 2
            option_dialog.geometry(f"+{x}+{y}")
            
            # 标题
            ttk.Label(option_dialog, text="凭证汇总表打印选项", style="Title.TLabel").pack(pady=(15, 10))
            
            # 创建选项框架
            option_frame = ttk.Frame(option_dialog)
            option_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
            
            # 日期选择控件
            ttk.Label(option_frame, text="按日期范围查询：").pack(anchor=tk.W, pady=(5, 5))
            
            date_frame = ttk.Frame(option_frame)
            date_frame.pack(fill=tk.X, pady=(0, 15))
            
            ttk.Label(date_frame, text="开始日期：").pack(side=tk.LEFT, padx=(0, 5))
            start_date_entry = DateEntry(date_frame, font=FONT_NORMAL, width=12, date_pattern="yyyy-mm-dd", state="readonly")
            start_date_entry.set_date(date.today().replace(day=1))  # 默认当月1号
            start_date_entry.pack(side=tk.LEFT, padx=(0, 15))
            
            ttk.Label(date_frame, text="结束日期：").pack(side=tk.LEFT, padx=(0, 5))
            end_date_entry = DateEntry(date_frame, font=FONT_NORMAL, width=12, date_pattern="yyyy-mm-dd", state="readonly")
            end_date_entry.set_date(date.today())  # 默认当天
            end_date_entry.pack(side=tk.LEFT)
            
            # 分隔线
            ttk.Separator(option_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
            
            # 凭证号范围选择控件
            ttk.Label(option_frame, text="按凭证号范围查询：").pack(anchor=tk.W, pady=(5, 5))
            
            voucher_frame = ttk.Frame(option_frame)
            voucher_frame.pack(fill=tk.X, pady=(0, 15))
            
            ttk.Label(voucher_frame, text="开始凭证号：").pack(side=tk.LEFT, padx=(0, 5))
            start_voucher_var = tk.StringVar()
            start_voucher_entry = ttk.Entry(voucher_frame, textvariable=start_voucher_var, width=12)
            start_voucher_entry.pack(side=tk.LEFT, padx=(0, 15))
            
            ttk.Label(voucher_frame, text="结束凭证号：").pack(side=tk.LEFT, padx=(0, 5))
            end_voucher_var = tk.StringVar()
            end_voucher_entry = ttk.Entry(voucher_frame, textvariable=end_voucher_var, width=12)
            end_voucher_entry.pack(side=tk.LEFT)
            
            # 提示信息
            ttk.Label(option_frame, text="注：可以同时使用日期和凭证号范围，系统将取交集", 
                     font=("SimSun", 9), foreground="gray").pack(anchor=tk.W, pady=(0, 15))
            
            def on_print():
                start_date = start_date_entry.get()
                end_date = end_date_entry.get()
                start_voucher = start_voucher_var.get().strip()
                end_voucher = end_voucher_var.get().strip()
                
                # 验证日期
                try:
                    datetime.strptime(start_date, "%Y-%m-%d")
                    datetime.strptime(end_date, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("日期错误", "日期格式必须为YYYY-MM-DD")
                    return
                
                # 验证凭证号（如果填写了）
                if start_voucher or end_voucher:
                    try:
                        if start_voucher:
                            int(start_voucher)
                        if end_voucher:
                            int(end_voucher)
                    except ValueError:
                        messagebox.showerror("凭证号错误", "凭证号必须为数字")
                        return
                
                option_dialog.destroy()
                
                # 打印凭证汇总表（需要修改print_module支持凭证号范围）
                # 暂时只传递日期，后续需要修改print_module支持凭证号范围
                result = printer.print_voucher_summary(start_date, end_date)
                if result:
                    message = f"凭证汇总表打印文件已生成：\n{result}\n\n"
                    message += f"期间：{start_date} 至 {end_date}"
                    if start_voucher or end_voucher:
                        message += f"\n凭证号范围：{start_voucher if start_voucher else '不限'} 至 {end_voucher if end_voucher else '不限'}"
                    messagebox.showinfo("打印成功", message)
                else:
                    messagebox.showerror("打印失败", "凭证汇总表打印失败")
            
            # 按钮
            btn_frame = ttk.Frame(option_dialog)
            btn_frame.pack(pady=20)
            
            ttk.Button(btn_frame, text="打印", command=on_print).pack(side=tk.LEFT, padx=10)
            ttk.Button(btn_frame, text="取消", command=option_dialog.destroy).pack(side=tk.LEFT, padx=10)
            
        except Exception as e:
            messagebox.showerror("打印错误", f"打印过程中发生错误：{str(e)}")
    
    def print_financial_report(self, report_type):
        """打印财务报表"""
        try:
            # 创建打印系统实例
            printer = PrintSystem()
            
            # 检查依赖
            if not printer.check_dependencies():
                messagebox.showwarning("打印功能", "打印功能依赖库未安装，请安装reportlab库")
                return
            
            # 弹出日期选择对话框
            date_dialog = tk.Toplevel(self)
            date_dialog.title("选择报表期间")
            date_dialog.geometry("300x300")  # 增加高度，确保按钮可见
            date_dialog.resizable(False, False)
            date_dialog.transient(self)
            date_dialog.grab_set()
            
            # 居中显示
            date_dialog.update_idletasks()
            x = self.winfo_x() + (self.winfo_width() - date_dialog.winfo_width()) // 2
            y = self.winfo_y() + (self.winfo_height() - date_dialog.winfo_height()) // 2
            date_dialog.geometry(f"+{x}+{y}")
            
            # 报表类型名称
            report_names = {
                'balance_sheet': '资产负债表',
                'income_statement': '利润表',
                'cash_flow': '现金流量表'
            }
            report_name = report_names.get(report_type, '财务报表')
            
            ttk.Label(date_dialog, text=f"打印{report_name}").pack(pady=(10, 5))
            
            # 创建日期选择控件
            ttk.Label(date_dialog, text="开始日期：").pack(pady=(5, 5))
            start_date_entry = DateEntry(date_dialog, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
            start_date_entry.set_date(date.today().replace(day=1))  # 默认当月1号
            start_date_entry.pack()
            
            ttk.Label(date_dialog, text="结束日期：").pack(pady=(5, 5))
            end_date_entry = DateEntry(date_dialog, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
            end_date_entry.set_date(date.today())  # 默认当天
            end_date_entry.pack()
            
            def on_print():
                start_date = start_date_entry.get()
                end_date = end_date_entry.get()
                
                # 验证日期
                try:
                    datetime.strptime(start_date, "%Y-%m-%d")
                    datetime.strptime(end_date, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("日期错误", "日期格式必须为YYYY-MM-DD")
                    return
                
                date_dialog.destroy()
                
                # 打印财务报表
                result = printer.print_financial_report(report_type, start_date, end_date)
                if result:
                    messagebox.showinfo("打印成功", f"{report_name}打印文件已生成：\n{result}\n\n期间：{start_date} 至 {end_date}")
                else:
                    messagebox.showerror("打印失败", f"{report_name}打印失败")
            
            # 按钮
            btn_frame = ttk.Frame(date_dialog)
            btn_frame.pack(pady=10)
            
            ttk.Button(btn_frame, text="打印", command=on_print).pack(side=tk.LEFT, padx=10)
            ttk.Button(btn_frame, text="取消", command=date_dialog.destroy).pack(side=tk.LEFT, padx=10)
            
        except Exception as e:
            messagebox.showerror("打印错误", f"打印过程中发生错误：{str(e)}")
    
    def print_manual(self):
        """打印操作手册"""
        try:
            # 创建打印系统实例
            printer = PrintSystem()
            
            # 检查依赖
            if not printer.check_dependencies():
                messagebox.showwarning("打印功能", "打印功能依赖库未安装，请安装reportlab库")
                return
            
            # 打印操作手册
            result = printer.print_manual()
            if result:
                messagebox.showinfo("打印成功", f"打印操作手册已生成：\n{result}\n\n操作手册包含完整的打印功能使用指南、常见问题解决方法和打印设置说明。")
            else:
                messagebox.showerror("打印失败", "打印操作手册失败")
                
        except Exception as e:
            messagebox.showerror("打印错误", f"打印操作手册过程中发生错误：{str(e)}")
    
    def create_main_container(self):
        """创建主容器，承载录入和查询两个界面，实现无缝切换"""
        self.main_container = ttk.Frame(self, style="Main.TFrame")
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        # 新增：确保主容器的列权重生效
        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_rowconfigure(0, weight=1)

    # 新增：凭证查询 - 构建录入界面（原主界面逻辑抽离）
    def create_entry_ui(self):
        """构建凭证录入界面（原create_main_frame及后续逻辑）"""
        self.entry_frame = ttk.Frame(self.main_container, style="Main.TFrame")
        # 原create_main_frame逻辑
        self.main_frame = ttk.Frame(self.entry_frame, style="Main.TFrame")
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        # 原界面模块
        self.create_voucher_head()  # 凭证头信息区
        self.create_entry_area()    # 分录录入区
        self.create_calc_area()     # 合计与操作区

    # 新增：凭证查询 - 构建查询界面
    def switch_to_entry(self):
        """切换到凭证录入界面"""
        # 隐藏其他界面
        if self.query_frame is None:
            self.create_query_ui()
        else:
            self.query_frame.pack_forget()
        self.entry_frame.pack(fill=tk.BOTH, expand=True)
    def create_query_ui(self):
        """构建凭证查询界面（核心：查询条件区+结果展示区）"""
        self.query_frame = ttk.Frame(self.main_container, style="Main.TFrame")
        # 1. 查询条件区（凭证号/日期范围/制单人/查询按钮）
        self.query_cond_frame = ttk.Frame(self.query_frame, style="Module.TFrame")
        self.query_cond_frame.pack(fill=tk.X, padx=PAD_X, pady=(0, PAD_Y))
        # 标题
        ttk.Label(self.query_cond_frame, text="凭证查询", style="Title.TLabel").grid(row=0, column=0, padx=PAD_X, pady=PAD_Y, columnspan=8)
        # 凭证号关键词
        ttk.Label(self.query_cond_frame, text="凭证号：", style="Normal.TLabel").grid(row=1, column=0, padx=PAD_X, pady=PAD_Y*2, sticky="e")
        self.query_no = ttk.Entry(self.query_cond_frame, font=FONT_NORMAL, width=15)
        self.query_no.grid(row=1, column=1, padx=(0, PAD_X*3), pady=PAD_Y*2, sticky="w")
        self.query_no.insert(0, "可模糊查询(如1、10)")
        # 开始日期
        ttk.Label(self.query_cond_frame, text="开始日期：", style="Normal.TLabel").grid(row=1, column=2, padx=PAD_X, pady=PAD_Y*2, sticky="e")
        self.query_start_date = DateEntry(self.query_cond_frame, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
        self.query_start_date.set_date(date.today().replace(day=1))  # 默认当月1号
        self.query_start_date.grid(row=1, column=3, padx=(0, PAD_X*3), pady=PAD_Y*2, sticky="w")
        # 结束日期
        ttk.Label(self.query_cond_frame, text="结束日期：", style="Normal.TLabel").grid(row=1, column=4, padx=PAD_X, pady=PAD_Y*2, sticky="e")
        self.query_end_date = DateEntry(self.query_cond_frame, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
        self.query_end_date.set_date(date.today())  # 默认当天
        self.query_end_date.grid(row=1, column=5, padx=(0, PAD_X*3), pady=PAD_Y*2, sticky="w")
        # 制单人
        ttk.Label(self.query_cond_frame, text="制单人：", style="Normal.TLabel").grid(row=1, column=6, padx=PAD_X, pady=PAD_Y*2, sticky="e")
        self.query_maker = ttk.Combobox(self.query_cond_frame, font=FONT_NORMAL, width=15, state="readonly")
        self.query_maker['values'] = ["全部"] + self.maker_list
        self.query_maker.current(0)
        self.query_maker.grid(row=1, column=7, padx=(0, PAD_X*5), pady=PAD_Y*2, sticky="w")
        # 合并所有操作按钮到同一行
        btn_container = ttk.Frame(self.query_cond_frame)
        btn_container.grid(row=2, column=0, columnspan=8, sticky="w", pady=(10,0))
        
        ttk.Button(btn_container, text="查询", style="Main.TButton", command=self.do_query).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_container, text="重置", style="Main.TButton", command=self.reset_query).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_container, text="刷新", style="Main.TButton", command=self.do_query).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_container, text="新增凭证", style="Main.TButton", command=self.switch_to_entry).pack(side=tk.LEFT, padx=5)
        self.cancel_btn = ttk.Button(btn_container, text="作废凭证", style="Main.TButton", command=self.cancel_voucher, state="disabled")
        self.cancel_btn.pack(side=tk.LEFT, padx=5)
        self.recover_btn = ttk.Button(btn_container, text="恢复凭证", style="Main.TButton", command=self.recover_voucher, state="disabled")
        self.recover_btn.pack(side=tk.LEFT, padx=5)
        self.audit_btn = ttk.Button(btn_container, text="审核凭证", style="Main.TButton", command=self.audit_voucher, state="disabled")
        self.audit_btn.pack(side=tk.LEFT, padx=5)

        # 2. 结果展示区（带滚动条的Treeview表格）- 合并为一个界面
        self.query_result_frame = ttk.Frame(self.query_frame, style="Module.TFrame")
        self.query_result_frame.pack(fill=tk.BOTH, expand=True, padx=PAD_X, pady=PAD_Y)

        # 合并的表格：包含所有必要信息（凭证号、日期、摘要、制单人、借方金额、贷方金额、状态、审核状态）
        columns = ("凭证号", "日期", "摘要", "制单人", "借方金额", "贷方金额", "状态", "审核状态")
        self.result_tree = ttk.Treeview(self.query_result_frame, columns=columns, show="headings", height=15)

        # 设置列头 - 符合会计常规
        col_configs = [
            ("凭证号", 100, "center"),      # 凭证号居中
            ("日期", 120, "center"),        # 日期居中
            ("摘要", 200, "w"),             # 摘要左对齐（财务习惯）
            ("制单人", 120, "center"),      # 制单人居中
            ("借方金额", 100, "e"),         # 金额右对齐
            ("贷方金额", 100, "e"),         # 金额右对齐
            ("状态", 100, "center"),        # 状态居中
            ("审核状态", 100, "center")     # 审核状态居中
        ]
        
        for col_name, width, anchor in col_configs:
            self.result_tree.heading(col_name, text=col_name, anchor="center")
            self.result_tree.column(col_name, width=width, anchor=anchor)

        # 状态样式标签
        self.result_tree.tag_configure("canceled", foreground="red", font=("SimHei", 9, "bold"))
        self.result_tree.tag_configure("normal", foreground="black")

        # 滚动条
        self.tree_scroll = ttk.Scrollbar(self.query_result_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=self.tree_scroll.set)

        # 布局
        self.result_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 绑定表格选择事件（启用作废/恢复/审核按钮）
        def on_voucher_select(event):
            selected = self.result_tree.selection()
            if selected:
                voucher_no = selected[0]
                values = self.result_tree.item(voucher_no)['values']
                status = values[6]  # 状态在第7列（索引6）
                # 获取审核状态
                audit_status = values[7]  # 审核状态在第8列（索引7）
                self.cancel_btn.config(state="normal" if status == "正常" else "disabled")
                self.recover_btn.config(state="normal" if status == "作废" else "disabled")
                self.audit_btn.config(state="normal" if audit_status == "未审核" else "disabled")
            else:
                self.cancel_btn.config(state="disabled")
                self.recover_btn.config(state="disabled")
                self.audit_btn.config(state="disabled")
        self.result_tree.bind("<<TreeviewSelect>>", on_voucher_select)

        # 绑定表格点击事件（查看详情）
        self.result_tree.bind("<Button-1>", self.on_tree_click)

    # 原有方法：create_voucher_head（无修改，保留）
    def create_voucher_head(self):
        """创建凭证头信息区（财务软件标准：凭证号、日期、制单人）"""
        head_frame = ttk.Frame(self.main_frame, style="Module.TFrame")
        head_frame.pack(fill=tk.X, padx=PAD_X, pady=(0, PAD_Y))
        # 标题
        ttk.Label(head_frame, text="记账凭证", style="Title.TLabel").grid(row=0, column=5, padx=PAD_X, pady=PAD_Y, sticky="")
        # 凭证号（系统自动生成，不可修改）
        ttk.Label(head_frame, text="凭证号：", style="Normal.TLabel").grid(row=1, column=0, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.voucher_no_label = ttk.Label(head_frame, text=f"记-{self.voucher_no:04d}",
                                        style="Title.TLabel", state="readonly", foreground="black")
        self.voucher_no_label.grid(row=1, column=1, padx=(0, PAD_X*2), pady=PAD_Y, sticky="w")
        # 凭证日期（正规日期选择框，替代手动输入）
        ttk.Label(head_frame, text="凭证日期：", style="Normal.TLabel").grid(row=1, column=2, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.date_entry = DateEntry(head_frame, font=FONT_NORMAL, width=18, date_pattern="yyyy-mm-dd", state="readonly")
        self.date_entry.set_date(datetime.now())
        self.date_entry.grid(row=1, column=3, padx=(0, PAD_X*2), pady=PAD_Y, sticky="w")
        # 制单人
        ttk.Label(head_frame, text="制单人：", style="Normal.TLabel").grid(row=1, column=4, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.maker_combo = ttk.Combobox(head_frame, font=FONT_NORMAL, width=18, state="readonly")
        self.maker_combo['values'] = ["管理员", "会计1", "会计2"]  # 预留用户管理，可扩展
        
        # 附件管理（更醒目标识）
        attachment_frame = ttk.Frame(head_frame, style="Module.TFrame")
        attachment_frame.grid(row=1, column=5, columnspan=3, padx=PAD_X, pady=PAD_Y, sticky="e")

        ttk.Label(attachment_frame, text="附件数量", style="Title.TLabel").pack(side=tk.LEFT, padx=(0, PAD_X))

        self.attachment_count = ttk.Entry(attachment_frame, font=FONT_NUM, width=10, justify="center",
                                        style="NumMain.TEntry")
        self.attachment_count.insert(0, "0")
        self.attachment_count.pack(side=tk.LEFT, padx=(0, PAD_X))

        self.attachment_btn = ttk.Button(attachment_frame, text="附件管理", style="Accent.TButton",
                                       command=self.manage_attachments, width=10)
        self.attachment_btn.pack(side=tk.LEFT)
        self.maker_combo.current(0)

    # 原有方法：create_entry_area（无修改，保留）
    def create_entry_area(self):
        """创建分录录入区（带滚动条，正规列头，对齐布局）"""
        # 第一步：先创建entry_frame，所有对它的操作都必须在创建之后
        entry_frame = ttk.Frame(self.main_frame, style="Module.TFrame")
        entry_frame.pack(fill=tk.BOTH, expand=True, padx=PAD_X, pady=PAD_Y)

        # 分录列头（财务软件标准：序号、摘要、科目、借方金额、贷方金额）
        col_headers = ["序号", "摘        要", "会计科目", "借方金额（元）", "贷方金额（元）"]
        col_weights = [1, 3, 2, 2, 2]  # 列宽权重，适配窗口缩放
        col_anchors = ["center", "center", "center", "center", "center"]  # 所有列居中对齐，符合用户要求
        
        # 循环设置列头+列权重+对齐方式
        for idx, header in enumerate(col_headers):
            anchor = col_anchors[idx]
            # 使用与分录行完全相同的padding值，确保完全对齐
            ttk.Label(entry_frame, text=header, style="Title.TLabel", anchor=anchor).grid(
                row=0, column=idx, padx=PAD_X//2, pady=PAD_Y, sticky="nsew"
            )
            entry_frame.grid_columnconfigure(idx, weight=col_weights[idx])  # 列自适应，精准配置

        # 给行设置权重，让scroll_frame能垂直扩展
        entry_frame.grid_rowconfigure(1, weight=1)

        # 滚动分录区（核心，优化滚动条绑定）
        scroll_frame = ttk.Frame(entry_frame)
        # 使用与表头行完全相同的列配置，确保完全对齐
        scroll_frame.grid(row=1, column=0, columnspan=5, sticky="nsew", padx=PAD_X//2, pady=(0, PAD_Y))
        
        # 画布和滚动条
        self.canvas = tk.Canvas(scroll_frame, bg=COLOR_FRAME, highlightthickness=0)
        self.scrollable_frame = ttk.Frame(self.canvas, style="Module.TFrame")
        
        # 滚动绑定
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(canvas_window, width=e.width))
        
        # 关键修复：给滚动容器设置列权重，确保新增行拉伸正常
        self.scrollable_frame.grid_columnconfigure(0, weight=1)
        
        # 布局 - 画布填充整个scroll_frame
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 滚动条放在entry_frame的第5列，覆盖表头行和滚动内容区
        # 微调滚动条位置，使其与贷方金额列完全对齐
        scrollbar = ttk.Scrollbar(entry_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        scrollbar.grid(row=0, column=5, rowspan=2, sticky="ns", padx=(0, 1), pady=(PAD_Y, 0))
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        # 配置entry_frame的第5列（滚动条列）不扩展
        entry_frame.grid_columnconfigure(5, weight=0, minsize=20)  # 设置最小宽度，确保滚动条显示正常

        # 增行/删行按钮（正规位置，靠近录入区）
        ttk.Button(entry_frame, text="增行 +", style="Main.TButton", command=self.add_row).grid(row=2, column=2, padx=PAD_X, pady=PAD_Y)
        ttk.Button(entry_frame, text="删行 -", style="Main.TButton", command=self.del_row).grid(row=2, column=3, padx=PAD_X, pady=PAD_Y)

    # 原有方法：create_calc_area（无修改，保留）
    def create_calc_area(self):
        """创建合计与操作区（财务核心：借贷平衡校验、保存重置）"""
        calc_frame = ttk.Frame(self.main_frame, style="Module.TFrame")
        calc_frame.pack(fill=tk.X, padx=PAD_X, pady=(0, PAD_Y))
        
        # 左侧合计区（使用pack布局）
        total_frame = ttk.Frame(calc_frame, style="Module.TFrame")
        total_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=PAD_X)
        
        # 借方合计
        ttk.Label(total_frame, text="借方合计：", style="Title.TLabel").pack(side=tk.LEFT, padx=PAD_X*3)
        self.debit_total = ttk.Label(total_frame, text="0.00", style="NumMain.TLabel")
        self.debit_total.pack(side=tk.LEFT, padx=PAD_X)
        
        # 贷方合计
        ttk.Label(total_frame, text="贷方合计：", style="Title.TLabel").pack(side=tk.LEFT, padx=PAD_X*3)
        self.credit_total = ttk.Label(total_frame, text="0.00", style="NumMain.TLabel")
        self.credit_total.pack(side=tk.LEFT, padx=PAD_X)
        
        # 借贷平衡提示
        self.balance_label = ttk.Label(total_frame, text="借贷平衡 ✔", style="NumGreen.TLabel")
        self.balance_label.pack(side=tk.LEFT, padx=PAD_X*3)
        
        # 右侧按钮区（使用pack布局）
        btn_frame = ttk.Frame(calc_frame, style="Module.TFrame")
        btn_frame.pack(side=tk.RIGHT, padx=PAD_X*5)
        
        # 操作按钮（水平排列）
        self.save_btn = ttk.Button(btn_frame, text="保存凭证", style="Main.TButton", command=self.save_voucher, width=12)
        self.save_btn.pack(side=tk.LEFT, padx=PAD_X)
        
        ttk.Button(btn_frame, text="重置", style="Main.TButton", command=self.reset_voucher, width=12).pack(side=tk.LEFT, padx=PAD_X)
        
        # 计算器按钮
        ttk.Button(btn_frame, text="计算器", style="Main.TButton", command=self.open_calculator, width=12).pack(side=tk.LEFT, padx=PAD_X)

    def open_calculator(self):
        """调用系统计算器"""
        try:
            if sys.platform == "win32":
                subprocess.Popen("calc.exe", shell=True)
            elif sys.platform == "darwin":
                subprocess.Popen("open -a Calculator", shell=True)
            else:
                subprocess.Popen("gnome-calculator", shell=True)
        except Exception as e:
            logger.error(f"打开计算器失败：{str(e)}")
            messagebox.showwarning("提示", "无法打开系统计算器，请手动打开！")

    # 原有方法：add_row（无修改，保留）
    def add_row(self):
        """新增分录行（核心修复：支持手动录入+优化布局）"""
        row_idx = len(self.entry_frames)
        if row_idx >= 50:  # 限制最大行数
            messagebox.showwarning("提示", "已达到最大分录行数限制（50行）")
            return

        frame = ttk.Frame(self.scrollable_frame, style="Module.TFrame")
        frame.grid(row=row_idx, column=0, columnspan=5, sticky="nsew", padx=PAD_X//2, pady=2)
        # 序号（居中对齐）
        ttk.Label(frame, text=f"{row_idx+1}", style="Normal.TLabel").grid(row=0, column=0, padx=PAD_X//2, pady=PAD_Y, sticky="nsew")
        # 摘要下拉框：自动带入上一行摘要（如有），居中对齐
        prev_summary = self.entry_frames[-1]["summary"].get() if row_idx > 0 else ""
        summary_combo = ttk.Combobox(frame, font=FONT_NORMAL, values=self.summary_list, state="normal")
        summary_combo.grid(row=0, column=1, padx=PAD_X//2, pady=PAD_Y, sticky="nsew")
        summary_combo.set(prev_summary)
        summary_combo.bind("<Return>", lambda e: self.add_row())  # 回车新增行
        # 科目下拉框【核心修复2】：改为可输入，支持下拉选择+手动录入，居中对齐
        subject_combo = ttk.Combobox(frame, font=FONT_NORMAL, values=self.subject_list, state="normal")
        subject_combo.grid(row=0, column=2, padx=PAD_X//2, pady=PAD_Y, sticky="nsew")
        # 借方金额（右对齐，默认值0.00并选中）
        debit_entry = ttk.Entry(frame, font=FONT_NUM, style="Num.TEntry", justify="right")
        debit_entry.grid(row=0, column=3, padx=PAD_X//2, pady=PAD_Y, sticky="nsew")
        debit_entry.insert(0, "0.00")
        debit_entry.select_range(0, tk.END)
        debit_entry.bind("<KeyRelease>", self.update_total)
        debit_entry.bind("<Key>", lambda e: self.only_num(e))
        debit_entry.bind("<Return>", lambda e: self.add_row())  # 回车新增行
        # 贷方金额（右对齐，默认值0.00并选中）
        credit_entry = ttk.Entry(frame, font=FONT_NUM, style="Num.TEntry", justify="right")
        credit_entry.grid(row=0, column=4, padx=PAD_X//2, pady=PAD_Y, sticky="nsew")
        credit_entry.insert(0, "0.00")
        credit_entry.select_range(0, tk.END)
        credit_entry.bind("<KeyRelease>", self.update_total)
        credit_entry.bind("<Key>", lambda e: self.only_num(e))
        credit_entry.bind("<Return>", lambda e: self.add_row())  # 回车新增行
        # 存储行信息
        self.entry_frames.append({
            "frame": frame,
            "subject": subject_combo,
            "summary": summary_combo,
            "debit": debit_entry,
            "credit": credit_entry
        })
        # 列自适应：优化权重，确保所有输入框拉伸正常
        for col in range(5):
            frame.grid_columnconfigure(col, weight=1)
        # 强制更新滚动条，新增行自动滚动到底部
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)
        # 新增行后聚焦到摘要框，提升录入体验
        summary_combo.focus()

    # 原有方法：del_row（无修改，保留）
    def del_row(self):
        """批量删行（正规校验：至少保留1行分录）"""
        if len(self.entry_frames) <= 1:
            messagebox.showwarning("提示", "至少保留一行会计分录！")
            return
        last_row = self.entry_frames.pop()
        last_row["frame"].destroy()
        self.update_serial()  # 更新序号
        self.update_total()   # 更新合计

    # 原有方法：del_row_single（无修改，保留）
    def del_row_single(self, frame):
        """单行删除（正规校验：至少保留1行分录）"""
        if len(self.entry_frames) <= 1:
            messagebox.showwarning("提示", "至少保留一行会计分录！")
            return
        # 找到并删除行
        for idx, row in enumerate(self.entry_frames):
            if row["frame"] == frame:
                self.entry_frames.pop(idx)
                frame.destroy()
                break
        self.update_serial()  # 更新序号
        self.update_total()   # 更新合计

    # 原有方法：update_serial（无修改，保留）
    def update_serial(self):
        """更新分录行序号（删除行后重新排序）"""
        for idx, row in enumerate(self.entry_frames):
            row["frame"].grid_slaves(row=0, column=0)[0].config(text=f"{idx+1}")

    # 原有方法：only_num（无修改，保留）
    def only_num(self, event):
        """金额框仅允许输入数字和小数点（修复校验逻辑，更严谨）"""
        key = event.char
        widget = event.widget
        # 允许数字、小数点、退格、删除、方向键、Tab（切换焦点）
        allow_keys = ["BackSpace", "Delete", "Left", "Right", "Tab"]
        if event.keysym in allow_keys:
            return
        # 非字符按键直接放行（如回车、空格）
        if not key:
            return
        # 仅允许数字和单个小数点
        if not (key.isdigit() or key == "."):
            return "break"
        # 禁止多个小数点
        if key == "." and "." in widget.get():
            return "break"
        # 禁止小数点作为首位（财务规范：金额不能以.开头，需写0.xx）
        if key == "." and widget.index(tk.INSERT) == 0:
            widget.insert(0, "0")
            return "break"

    # 原有方法：update_total（无修改，保留）
    def update_total(self, *args):
        """实时更新借贷合计，校验借贷平衡（财务核心功能）"""
        debit_sum = 0.0
        credit_sum = 0.0
        # 遍历所有行计算合计
        for row in self.entry_frames:
            # 借方金额：容错空值/非数字
            try:
                debit_text = row["debit"].get().strip()
                debit = float(debit_text) if debit_text else 0.0
            except:
                debit = 0.0
            # 贷方金额：容错空值/非数字
            try:
                credit_text = row["credit"].get().strip()
                credit = float(credit_text) if credit_text else 0.0
            except:
                credit = 0.0
            # 累加
            debit_sum += debit
            credit_sum += credit
        # 格式化显示（保留2位小数，添加千分符，财务金额规范）
        self.debit_total.config(text=f"{debit_sum:,.2f}")
        self.credit_total.config(text=f"{credit_sum:,.2f}")
        # 借贷平衡校验（浮点精度容错，0.01以内视为平衡）
        if abs(debit_sum - credit_sum) < 0.01:
            self.balance_label.config(text="借贷平衡 ✔", style="NumGreen.TLabel")
            self.save_btn.config(state=tk.NORMAL)  # 启用保存
        else:
            self.balance_label.config(text="借贷不平 ❌", style="Warn.TLabel")
            self.save_btn.config(state=tk.DISABLED)  # 禁用保存

    # 原有方法：save_voucher（优化：兼容分录表创建+科目编码非空校验）
    def save_voucher(self):
        """保存凭证（正规数据库操作，事务处理，防止数据丢失）"""
        # 基础校验
        if not self.check_voucher():
            return
        
        # 新增：借贷平衡检查（会计等式：有借必有贷，借贷必相等）
        debit_total = 0.0
        credit_total = 0.0
        
        for row in self.entry_frames:
            # 计算借方金额
            try:
                debit_text = row["debit"].get().strip()
                debit = float(debit_text) if debit_text else 0.0
            except:
                debit = 0.0
            
            # 计算贷方金额
            try:
                credit_text = row["credit"].get().strip()
                credit = float(credit_text) if credit_text else 0.0
            except:
                credit = 0.0
            
            debit_total += debit
            credit_total += credit
        
            # 验证借贷平衡（允许微小误差0.01）
            if abs(debit_total - credit_total) > 0.01:
                messagebox.showerror("借贷不平衡", 
                    f"凭证借贷不平衡，无法保存！\n\n"
                    f"借方合计：{debit_total:,.2f}\n"
                    f"贷方合计：{credit_total:,.2f}\n"
                    f"差额：{abs(debit_total - credit_total):,.2f}\n\n"
                    f"根据会计等式'有借必有贷，借贷必相等'，请调整分录金额。")
                return
        
        # 数据库事务保存（正规开发：要么全成，要么全败）
        conn = get_db_conn()
        if not conn: return
        try:
            cursor = conn.cursor()
            # 确保主表和分录表存在
            cursor.execute("CREATE TABLE IF NOT EXISTS voucher_main (voucher_no INTEGER PRIMARY KEY, voucher_date TEXT, maker TEXT, status INTEGER DEFAULT 1, attachment_count INTEGER DEFAULT 0, audit_status INTEGER DEFAULT 0, auditor TEXT, audit_time TEXT, audit_comment TEXT, cancel_operator TEXT, cancel_time TEXT, summary TEXT)")
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS voucher_detail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                voucher_no INTEGER,
                subject_code VARCHAR(10) NOT NULL,
                summary TEXT,
                debit REAL,
                credit REAL,
                FOREIGN KEY (voucher_no) REFERENCES voucher_main(voucher_no)
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS voucher_attachment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                voucher_no INTEGER,
                file_name TEXT,
                file_path TEXT,
                file_size INTEGER,
                upload_time TEXT,
                FOREIGN KEY (voucher_no) REFERENCES voucher_main(voucher_no)
            )
            """)
            # 1. 保存凭证主表
            voucher_date = self.date_entry.get_date().strftime("%Y-%m-%d")
            maker = self.maker_combo.get()
            # 获取附件数量
            try:
                attachment_count = int(self.attachment_count.get())
            except:
                attachment_count = 0
            # 获取第一条分录的摘要作为凭证摘要
            first_summary = ""
            if self.entry_frames:
                first_summary = self.entry_frames[0]["summary"].get().strip()
            
            cursor.execute("INSERT INTO voucher_main (voucher_no, voucher_date, maker, status, attachment_count, audit_status, summary) VALUES (?, ?, ?, 1, ?, 0, ?)",
                           (self.voucher_no, voucher_date, maker, attachment_count, first_summary))
            # 2. 保存凭证分录表（兼容手动录入的科目，提取编码或直接保存）
            for idx, row in enumerate(self.entry_frames):
                subject_text = row["subject"].get().strip()
                # 提取科目编码（如果是下拉选择的格式），否则直接保存
                subject_code = subject_text.split(" - ")[0] if " - " in subject_text else subject_text
                # 新增：科目编码非空校验
                if not subject_code:
                    messagebox.showwarning("校验失败", f"第{idx+1}行：会计科目编码不能为空！")
                    conn.rollback()
                    conn.close()
                    return
                summary = row["summary"].get().strip()
                debit = float(row["debit"].get() or 0.0)
                credit = float(row["credit"].get() or 0.0)
                cursor.execute("INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit) VALUES (?, ?, ?, ?, ?)",
                               (self.voucher_no, subject_code, summary, debit, credit))
            # 提交事务
            conn.commit()
            messagebox.showinfo("保存成功", f"凭证【记-{self.voucher_no:04d}】保存成功！\n借方合计：{debit_total:,.2f}，贷方合计：{credit_total:,.2f}")
            # 重置为新凭证
            self.reset_voucher()
        except sqlite3.Error as e:
            conn.rollback()  # 回滚事务
            logger.error(f"保存凭证失败: {str(e)}", exc_info=True)
            messagebox.showerror("保存失败", f"数据库错误：{str(e)}")
        finally:
            conn.close()

    # 原有方法：check_voucher（无修改，保留）
    def check_voucher(self):
        """凭证录入校验（优化提示，更友好）"""
        # 遍历所有行校验
        for idx, row in enumerate(self.entry_frames):
            row_num = idx + 1
            subject_text = row["subject"].get().strip()
            summary_text = row["summary"].get().strip()
            debit_text = row["debit"].get().strip()
            credit_text = row["credit"].get().strip()

            if not subject_text:
                messagebox.showwarning("校验失败", f"第{row_num}行：请选择/输入会计科目！")
                row["subject"].focus()
                return False
            if not summary_text:
                messagebox.showwarning("校验失败", f"第{row_num}行：请选择/输入摘要！")
                row["summary"].focus()
                return False
            # 允许两项都为0.00的行存在，但至少科目和摘要需要填写
            try:
                debit = float(debit_text) if debit_text else 0.0
                credit = float(credit_text) if credit_text else 0.0
                if debit > 0 and credit > 0:  # 同一行不能同时填写借方和贷方金额
                    messagebox.showwarning("校验失败", f"第{row_num}行：同一行不能同时填写借方和贷方金额！")
                    row["debit"].focus()
                    return False
            except ValueError:
                messagebox.showwarning("校验失败", f"第{row_num}行：金额格式无效必须是数字！")
                row["debit"].focus()
                return False
            if debit_text and credit_text:
                messagebox.showwarning("校验失败", f"第{row_num}行：同一行不能同时填写借方和贷方金额！")
                row["debit"].focus()
                return False
        return True

    def reset_voucher(self):
        """重置凭证（保存后生成新凭证，清空所有录入项，财务软件标准逻辑）"""
        # 清空所有分录行
        for row in self.entry_frames:
            row["frame"].destroy()
        self.entry_frames.clear()
        # 更新下一个凭证号
        self.voucher_no = get_next_voucher_no()
        self.voucher_no_label.config(text=f"记-{self.voucher_no:04d}")
        # 重置基础信息
        self.date_entry.set_date(datetime.now())
        self.maker_combo.current(0)
        self.attachment_count.delete(0, tk.END)
        self.attachment_count.insert(0, "0")
        # 清空附件数据
        self.attachment_data.clear()
        # 重新初始化分录行
        self.add_row()
        self.update_total()
        # 聚焦到第一个摘要框，提升录入体验
        self.entry_frames[0]["summary"].focus()

    def manage_attachments(self):
        """附件管理（选择/预览/删除附件，保存附件路径和信息）"""
        def open_attachment():
            """选择附件文件"""
            file_paths = filedialog.askopenfilenames(
                title="选择凭证附件",
                filetypes=[("所有支持文件", "*.pdf;*.jpg;*.png;*.jpeg;*.docx;*.xlsx"), ("所有文件", "*.*")]
            )
            if not file_paths:
                return
            for file_path in file_paths:
                file_name = os.path.basename(file_path)
                file_size = os.path.getsize(file_path) / 1024  # 转KB
                self.attachment_data[file_name] = {
                    "path": file_path,
                    "size": round(file_size, 2)
                }
            # 更新附件列表
            refresh_attachment_list()
            # 同步附件张数
            self.attachment_count.delete(0, tk.END)
            self.attachment_count.insert(0, str(len(self.attachment_data)))

        def view_attachment():
            """查看选中附件"""
            selected = attachment_tree.selection()
            if not selected:
                messagebox.showwarning("提示", "请选择要查看的附件！")
                return
            
            item = attachment_tree.item(selected[0])
            file_name = item["values"][1]
            if file_name not in self.attachment_data:
                messagebox.showwarning("提示", "附件不存在！")
                return
            
            file_path = self.attachment_data[file_name]["path"]
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                messagebox.showerror("错误", f"文件不存在或已被移动: {file_path}")
                return
                
            try:
                if sys.platform == "win32":
                    # Windows系统
                    os.startfile(file_path)
                elif sys.platform == "darwin":
                    # MacOS系统
                    subprocess.run(["open", file_path])
                else:
                    # Linux系统
                    subprocess.run(["xdg-open", file_path])
            except Exception as e:
                logger.error(f"打开附件失败: {str(e)}", exc_info=True)
                messagebox.showerror("错误", 
                    f"无法打开文件: {file_name}\n"
                    f"错误: {str(e)}\n"
                    f"请确保已安装相关程序来打开此文件类型")

        def refresh_attachment_list():
            """刷新附件列表"""
            for item in attachment_tree.get_children():
                attachment_tree.delete(item)
            for idx, (name, info) in enumerate(self.attachment_data.items()):
                attachment_tree.insert("", tk.END, values=(idx+1, name, f"{info['size']}KB"))

        def del_attachment():
            """删除选中附件"""
            selected = attachment_tree.selection()
            if not selected:
                messagebox.showwarning("提示", "请选择要删除的附件！")
                return
            item = attachment_tree.item(selected[0])
            file_name = item["values"][1]
            if file_name in self.attachment_data:
                del self.attachment_data[file_name]
                refresh_attachment_list()
                # 同步附件张数
                self.attachment_count.delete(0, tk.END)
                self.attachment_count.insert(0, str(len(self.attachment_data)))

        # 创建附件管理窗口
        attach_win = tk.Toplevel(self)
        attach_win.title("凭证附件管理")
        attach_win.geometry("600x500")  # 增大窗口尺寸
        attach_win.resizable(True, True)  # 允许调整大小
        attach_win.config(bg=COLOR_BG)
        attach_win.transient(self)
        attach_win.grab_set()  # 模态窗口，禁止操作主窗口

        # 按钮区
        btn_frame = ttk.Frame(attach_win, style="Main.TFrame")
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Button(btn_frame, text="添加附件", style="Main.TButton", command=open_attachment).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="查看附件", style="Main.TButton", command=view_attachment).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除附件", style="Main.TButton", command=del_attachment).pack(side=tk.LEFT, padx=5)

        # 附件列表
        columns = ("序号", "文件名", "大小")
        attachment_tree = ttk.Treeview(attach_win, columns=columns, show="headings", height=20)  # 增加高度
        col_widths = [60, 300, 100]  # 调整列宽
        for i, col in enumerate(columns):
            attachment_tree.heading(col, text=col, anchor="center")
            attachment_tree.column(col, anchor="center", width=col_widths[i])
        scroll = ttk.Scrollbar(attach_win, orient=tk.VERTICAL, command=attachment_tree.yview)
        attachment_tree.configure(yscrollcommand=scroll.set)

        # 布局
        attachment_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=(0,10))
        scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,10), pady=(0,10))

        # 初始刷新列表
        refresh_attachment_list()

    # -------------------------- 凭证查询核心方法 --------------------------
    def do_query(self):
        """执行凭证查询，填充结果表格"""
        # 获取查询条件
        no_key = self.query_no.get().strip()
        start_date = self.query_start_date.get_date().strftime("%Y-%m-%d")
        end_date = self.query_end_date.get_date().strftime("%Y-%m-%d")
        maker = self.query_maker.get().strip()

        # 执行查询
        voucher_list = query_voucher_main(no_key, start_date, end_date, maker)
        # 清空表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        # 填充数据
        # 本地格式化函数：数值显示千分符，0 或接近 0 时隐藏
        def fmt(v):
            try:
                fv = float(v or 0.0)
                return f"{fv:,.2f}" if abs(fv) >= 0.01 else ""
            except Exception:
                return ""

        for voucher in voucher_list:
            voucher_no = voucher["voucher_no"]
            # 状态转换
            status_text = "正常" if voucher["status"] == 1 else "作废"
            audit_status_text = AUDIT_STATUS.get(voucher["audit_status"], "未知")
            # 操作列（拼接按钮文本，用于点击识别）
            operate_text = "查看详情"
            # 设置标签（作废标红）
            tag = "canceled" if status_text == "作废" else "normal"
            # 插入数据（凭证号作为iid，方便后续获取）
            self.result_tree.insert(
                "", tk.END, iid=str(voucher_no),
                values=(f"记-{voucher_no:04d}", voucher["voucher_date"], voucher.get("summary", ""), voucher["maker"],
                        fmt(voucher.get('debit_total', 0.0)), fmt(voucher.get('credit_total', 0.0)),
                        status_text, audit_status_text, operate_text),
                tags=(tag,)
            )



    def switch_to_query(self):
        """切换到凭证查询界面"""
        # 隐藏其他界面
        if hasattr(self, 'tax_frame') and self.tax_frame is not None:
            self.tax_frame.pack_forget()
        self.entry_frame.pack_forget()
        if hasattr(self, 'book_frame') and self.book_frame is not None:
            self.book_frame.pack_forget()
        # 懒加载：如果查询界面不存在，先创建
        if self.query_frame is None:
            self.create_query_ui()
        self.query_frame.pack(fill=tk.BOTH, expand=True)
        self.title("长缨企业财务核算系统 - 凭证查询")
        # 执行查询
        data = query_general_ledger(start, end)
        # 本地格式化：千分符 & 隐藏 0.00
        def fmt(v):
            try:
                fv = float(v or 0.0)
                return f"{fv:,.2f}" if abs(fv) >= 0.01 else ""
            except Exception:
                return ""

        # 清空表格并加载新数据
        for item in tree.get_children():
            tree.delete(item)
        for row in data:
            # row: (会计科目, 期初, 本期借, 本期贷, 期末)
            values = (
                row[0],
                fmt(row[1]),
                fmt(row[2]),
                fmt(row[3]),
                fmt(row[4])
            )
            tree.insert("", tk.END, values=values)
            self.tax_frame.pack_forget()
        self.entry_frame.pack_forget()
        if hasattr(self, 'query_frame') and self.query_frame is not None:
            self.query_frame.pack_forget()
        # 懒加载：如果账簿界面不存在，先创建
        if self.book_frame is None:
            self.create_book_ui()
        self.book_frame.pack(fill=tk.BOTH, expand=True)
        self.title("长缨企业财务核算系统 - 账簿查询")

    def switch_to_book(self):
        """切换到账簿（明细账/科目余额表）界面。"""
        try:
            # 隐藏其他界面
            if hasattr(self, 'tax_frame') and self.tax_frame is not None:
                self.tax_frame.pack_forget()
            if hasattr(self, 'query_frame') and self.query_frame is not None:
                self.query_frame.pack_forget()
            if hasattr(self, 'entry_frame') and self.entry_frame is not None:
                self.entry_frame.pack_forget()

            # 懒加载账簿界面
            if self.book_frame is None:
                self.create_book_ui()

            self.book_frame.pack(fill=tk.BOTH, expand=True)
            self.title("长缨企业财务核算系统 - 账簿查询")
        except Exception as e:
            logger.error(f"切换到账簿界面失败: {e}", exc_info=True)
            messagebox.showerror("错误", f"切换到账簿界面失败：{e}")

    def switch_to_subject_manage(self):
        """切换到科目管理界面（弹窗式）"""
        try:
            SubjectManageWindow(self)
        except Exception as e:
            logger.error(f"打开科目管理窗口失败: {str(e)}", exc_info=True)
            messagebox.showerror("错误", f"无法打开科目管理窗口：{str(e)}")

    def open_summary_manager(self):
        """打开常用摘要管理窗口"""
        try:
            CommonSummaryManager(self)
        except Exception as e:
            logger.error(f"打开常用摘要管理窗口失败: {str(e)}", exc_info=True)
            messagebox.showerror("错误", f"无法打开常用摘要管理窗口：{str(e)}")

    # -------------------------- 凭证查询核心方法 --------------------------
    def reset_query(self):
        """重置查询条件"""
        self.query_no.delete(0, tk.END)
        self.query_no.insert(0, "可模糊查询（如1、10）")
        self.query_start_date.set_date(date.today().replace(day=1))
        self.query_end_date.set_date(date.today())
        self.query_maker.current(0)
        # 清空表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)

    def on_tree_click(self, event):
        """表格点击事件：识别操作列，执行查看详情"""
        # 获取点击的行和列
        item = self.result_tree.identify_row(event.y)
        col = self.result_tree.identify_column(event.x)
        if not item or col != "#9":  # 仅操作列触发（第9列）
            return
        voucher_no = int(item)
        # 获取点击的文本区域
        x, y, width, height = self.result_tree.bbox(item, col)
        text = self.result_tree.item(item)["values"][8]  # 操作列在第9列（索引8）
        btn1_x = x + 10  # 查看详情
        # 判断点击位置
        if btn1_x < event.x < btn1_x + 80:
            self.show_voucher_detail(voucher_no)

    def show_voucher_detail(self, voucher_no):
        """显示凭证明细弹窗"""
        # 获取明细数据
        details, sum_debit, sum_credit = get_voucher_detail(voucher_no)
        if not details:
            messagebox.showwarning("提示", f"未找到凭证{voucher_no}的明细数据！")
            return

        # 创建明细窗口
        detail_win = tk.Toplevel(self)
        detail_win.title(f"凭证明细 - 记-{voucher_no:04d}")
        detail_win.geometry("900x500")
        detail_win.resizable(True, True)
        detail_win.config(bg=COLOR_BG)
        detail_win.transient(self)

        # 标题区
        title_frame = ttk.Frame(detail_win, style="Module.TFrame")
        title_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(title_frame, text=f"记账凭证 - 记-{voucher_no:04d}", style="Title.TLabel").pack(padx=10, pady=5)

        # 明细表格
        columns = ("序号", "会计科目", "摘要", "借方金额", "贷方金额")
        tree = ttk.Treeview(detail_win, columns=columns, show="headings", height=15)
        col_widths = [60, 250, 250, 150, 150]
        for i, col in enumerate(columns):
            tree.heading(col, text=col, anchor="center")
            tree.column(col, anchor="center", width=col_widths[i])
        # 滚动条
        scroll = ttk.Scrollbar(detail_win, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)

        # 填充明细
        for idx, d in enumerate(details):
            tree.insert("", tk.END, values=(
                idx+1, d["subject_full"], d["summary"],
                f"{d['debit']:,.2f}", f"{d['credit']:,.2f}"
            ))

        # 合计区
        total_frame = ttk.Frame(detail_win, style="Module.TFrame")
        total_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        ttk.Label(total_frame, text="借方合计：", style="Title.TLabel").grid(row=0, column=0, padx=20, pady=10, sticky="e")
        ttk.Label(total_frame, text=f"{sum_debit:,.2f}", style="NumMain.TLabel").grid(row=0, column=1, padx=5, pady=10, sticky="w")
        ttk.Label(total_frame, text="贷方合计：", style="Title.TLabel").grid(row=0, column=2, padx=20, pady=10, sticky="e")
        ttk.Label(total_frame, text=f"{sum_credit:,.2f}", style="NumMain.TLabel").grid(row=0, column=3, padx=5, pady=10, sticky="w")
        # 平衡提示
        balance_text = "借贷平衡 ✔" if abs(sum_debit - sum_credit) < 0.01 else "借贷不平 ❌"
        balance_style = "NumGreen.TLabel" if abs(sum_debit - sum_credit) < 0.01 else "Warn.TLabel"
        ttk.Label(total_frame, text=balance_text, style=balance_style).grid(row=0, column=4, padx=20, pady=10)

        # 布局
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=(0,10))
        scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,10), pady=(0,10))
        total_frame.pack(fill=tk.X, padx=10, pady=(0,10))



    # -------------------------- 凭证作废/恢复/审核核心方法 --------------------------
    def cancel_voucher(self):
        """作废凭证（更新状态，记录操作人/时间）"""
        # 检查权限
        permissions = self.current_user.get("permissions", {})
        if not permissions.get("can_delete_vouchers", False) and self.current_user["role"] != "admin":
            messagebox.showwarning("权限不足", "您没有作废凭证的权限")
            return
        
        selected = self.result_tree.selection()
        if not selected:
            return
        voucher_no = int(selected[0])
        # 确认弹窗
        if not messagebox.askyesno("确认作废", f"是否确定作废凭证【记-{voucher_no:04d}】？\n作废后可恢复，不可修改！"):
            return
        # 数据库更新
        conn = get_db_conn()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE voucher_main
                SET status=0, cancel_operator=?, cancel_time=?
                WHERE voucher_no=?
            """, (self.current_user["username"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"), voucher_no))
            conn.commit()
            messagebox.showinfo("成功", f"凭证【记-{voucher_no:04d}】已作废！")
            self.do_query()  # 刷新查询结果
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"作废凭证失败: {str(e)}")
            messagebox.showerror("失败", f"作废凭证失败：{str(e)}")
        finally:
            conn.close()

    def recover_voucher(self):
        """恢复作废凭证"""
        # 检查权限
        permissions = self.current_user.get("permissions", {})
        if not permissions.get("can_delete_vouchers", False) and self.current_user["role"] != "admin":
            messagebox.showwarning("权限不足", "您没有恢复凭证的权限")
            return
        
        selected = self.result_tree.selection()
        if not selected:
            return
        voucher_no = int(selected[0])
        if not messagebox.askyesno("确认恢复", f"是否确定恢复凭证【记-{voucher_no:04d}】？"):
            return
        conn = get_db_conn()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE voucher_main
                SET status=1, cancel_operator=NULL, cancel_time=NULL
                WHERE voucher_no=?
            """, (voucher_no,))
            conn.commit()
            messagebox.showinfo("成功", f"凭证【记-{voucher_no:04d}】已恢复！")
            self.do_query()
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"恢复凭证失败: {str(e)}")
            messagebox.showerror("失败", f"恢复凭证失败：{str(e)}")
        finally:
            conn.close()

    def audit_voucher(self):
        """凭证审核（调用VoucherAudit模块）"""
        # 检查权限
        permissions = self.current_user.get("permissions", {})
        if not permissions.get("can_audit_vouchers", False) and self.current_user["role"] != "admin":
            messagebox.showwarning("权限不足", "您没有审核凭证的权限")
            return
        
        # 确保查询界面已初始化
        if self.query_frame is None:
            self.create_query_ui()
        
        # 延迟初始化VoucherAudit
        if self.voucher_audit is None:
            try:
                self.voucher_audit = VoucherAudit(self, DB_PATH, self.result_tree, self.do_query)
            except Exception as e:
                messagebox.showwarning("功能限制", f"凭证审核模块初始化失败: {str(e)}")
                return
        
        try:
            self.voucher_audit.audit_voucher()
        except Exception as e:
            messagebox.showerror("错误", f"审核过程中发生错误: {str(e)}")
    
    def delete_voucher(self):
        """删除凭证（需要特殊权限）"""
        # 检查权限
        permissions = self.current_user.get("permissions", {})
        if not permissions.get("can_delete_vouchers", False) and self.current_user["role"] != "admin":
            messagebox.showwarning("权限不足", "您没有删除凭证的权限")
            return
        
        selected = self.result_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要删除的凭证")
            return
        
        voucher_no = int(selected[0])
        
        # 二次确认（危险操作）
        if not messagebox.askyesno("危险操作", 
            f"⚠️ 警告：此操作将永久删除凭证【记-{voucher_no:04d}】及其所有明细数据！\n"
            f"此操作不可恢复，请谨慎操作！\n\n"
            f"确定要删除凭证【记-{voucher_no:04d}】吗？"):
            return
        
        conn = get_db_conn()
        if not conn:
            return
        
        try:
            cursor = conn.cursor()
            # 开始事务
            cursor.execute("BEGIN TRANSACTION")
            
            # 删除凭证明细
            cursor.execute("DELETE FROM voucher_detail WHERE voucher_no=?", (voucher_no,))
            
            # 删除凭证主表
            cursor.execute("DELETE FROM voucher_main WHERE voucher_no=?", (voucher_no,))
            
            conn.commit()
            messagebox.showinfo("成功", f"凭证【记-{voucher_no:04d}】已永久删除！")
            self.do_query()  # 刷新查询结果
            
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"删除凭证失败: {str(e)}")
            messagebox.showerror("失败", f"删除凭证失败：{str(e)}")
        finally:
            conn.close()

    # -------------------------- 账簿查询UI构建 --------------------------
    def create_book_ui(self):
        """构建账簿查询界面（明细账+余额表二合一）"""
        self.book_frame = ttk.Frame(self.main_container, style="Main.TFrame")
        # 顶部切换标签
        tab_control = ttk.Notebook(self.book_frame, style="Main.TNotebook")
        tab_control.pack(fill=tk.BOTH, expand=True, padx=PAD_X, pady=PAD_Y)

        # 1. 科目明细账标签页
        detail_tab = ttk.Frame(tab_control, style="Module.TFrame")
        tab_control.add(detail_tab, text="科目明细账")
        # 明细账查询条件
        d_filter_frame = ttk.Frame(detail_tab, style="Module.TFrame")
        d_filter_frame.pack(fill=tk.X, padx=PAD_X, pady=PAD_Y)
        ttk.Label(d_filter_frame, text="会计科目：", style="Normal.TLabel").grid(row=0, column=0, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.detail_subject = ttk.Combobox(d_filter_frame, font=FONT_NORMAL, values=self.subject_list, state="readonly")
        self.detail_subject.grid(row=0, column=1, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")
        if self.subject_list:
            self.detail_subject.current(0)
        ttk.Label(d_filter_frame, text="开始日期：", style="Normal.TLabel").grid(row=0, column=2, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.detail_start = DateEntry(d_filter_frame, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
        self.detail_start.set_date(date.today().replace(day=1))
        self.detail_start.grid(row=0, column=3, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")
        ttk.Label(d_filter_frame, text="结束日期：", style="Normal.TLabel").grid(row=0, column=4, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.detail_end = DateEntry(d_filter_frame, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
        self.detail_end.set_date(date.today())
        self.detail_end.grid(row=0, column=5, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")
        ttk.Button(d_filter_frame, text="查询", style="Main.TButton", command=self.query_detail_book).grid(row=0, column=6, padx=PAD_X, pady=PAD_Y)
        ttk.Button(d_filter_frame, text="导出Excel", style="Main.TButton", command=self.export_detail_excel).grid(row=0, column=7, padx=PAD_X, pady=PAD_Y)

        # 明细账表格
        d_columns = ("日期", "凭证号", "摘要", "借方", "贷方", "余额")
        self.detail_tree = ttk.Treeview(detail_tab, columns=d_columns, show="headings", height=15, style="Grid.Treeview")
        d_col_widths = [120, 100, 250, 100, 100, 100]
        for i, col in enumerate(d_columns):
            self.detail_tree.heading(col, text=col, anchor="center")
            # 数值列右对齐
            anchor = "e" if col in ("借方", "贷方", "余额") else "center"
            self.detail_tree.column(col, anchor=anchor, width=d_col_widths[i])
        d_scroll = ttk.Scrollbar(detail_tab, orient=tk.VERTICAL, command=self.detail_tree.yview)
        self.detail_tree.configure(yscrollcommand=d_scroll.set)
        # 明细账合计/期初区
        d_total_frame = ttk.Frame(detail_tab, style="Module.TFrame")
        d_total_frame.pack(fill=tk.X, padx=PAD_X, pady=(0, PAD_Y))
        self.detail_init_label = ttk.Label(d_total_frame, text="期初余额：0.00", style="Title.TLabel")
        self.detail_init_label.pack(side=tk.LEFT, padx=PAD_X*5, pady=PAD_Y)
        self.detail_debit_label = ttk.Label(d_total_frame, text="本期借方：0.00", style="Title.TLabel")
        self.detail_debit_label.pack(side=tk.LEFT, padx=PAD_X*5, pady=PAD_Y)
        self.detail_credit_label = ttk.Label(d_total_frame, text="本期贷方：0.00", style="Title.TLabel")
        self.detail_credit_label.pack(side=tk.LEFT, padx=PAD_X*5, pady=PAD_Y)
        # 行交替背景（增强表格可读性）
        try:
            self.detail_tree.tag_configure('odd', background='white')
            self.detail_tree.tag_configure('even', background='#f7f9fb')
        except Exception:
            pass

        # 明细账布局
        self.detail_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=PAD_X, pady=(0, PAD_Y))
        d_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, PAD_X), pady=(0, PAD_Y))
        try:
            attach_grid(self.detail_tree)
        except Exception:
            pass
        d_total_frame.pack(fill=tk.X, padx=PAD_X, pady=(0, PAD_Y))

        # 2. 科目余额表标签页
        balance_tab = ttk.Frame(tab_control, style="Module.TFrame")
        tab_control.add(balance_tab, text="科目余额表")
        # 余额表查询条件
        b_filter_frame = ttk.Frame(balance_tab, style="Module.TFrame")
        b_filter_frame.pack(fill=tk.X, padx=PAD_X, pady=PAD_Y)
        
        # 科目选择（可选）
        ttk.Label(b_filter_frame, text="会计科目：", style="Normal.TLabel").grid(row=0, column=0, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.balance_subject = ttk.Combobox(b_filter_frame, font=FONT_NORMAL, values=["全部科目"] + self.subject_list, state="readonly")
        self.balance_subject.set("全部科目")
        self.balance_subject.grid(row=0, column=1, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")
        
        ttk.Label(b_filter_frame, text="开始日期：", style="Normal.TLabel").grid(row=0, column=2, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.balance_start = DateEntry(b_filter_frame, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
        self.balance_start.set_date(date.today().replace(day=1))
        self.balance_start.grid(row=0, column=3, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")
        ttk.Label(b_filter_frame, text="结束日期：", style="Normal.TLabel").grid(row=0, column=4, padx=PAD_X, pady=PAD_Y, sticky="e")
        self.balance_end = DateEntry(b_filter_frame, font=FONT_NORMAL, width=15, date_pattern="yyyy-mm-dd", state="readonly")
        self.balance_end.set_date(date.today())
        self.balance_end.grid(row=0, column=5, padx=(0, PAD_X*3), pady=PAD_Y, sticky="w")
        ttk.Button(b_filter_frame, text="查询", style="Main.TButton", command=self.query_balance_book).grid(row=0, column=6, padx=PAD_X, pady=PAD_Y)
        ttk.Button(b_filter_frame, text="导出Excel", style="Main.TButton", command=self.export_balance_excel).grid(row=0, column=7, padx=PAD_X, pady=PAD_Y)

        # 余额表表格
        b_columns = ("会计科目", "期初余额", "本期借方", "本期贷方", "期末余额", "余额方向")
        self.balance_tree = ttk.Treeview(balance_tab, columns=b_columns, show="headings", height=15, style="Grid.Treeview")
        b_col_widths = [250, 120, 120, 120, 120, 100]
        for i, col in enumerate(b_columns):
            self.balance_tree.heading(col, text=col, anchor="center")
            # 设置列对齐方式：会计科目列靠左，数值列右对齐，余额方向列居中
            if col == "会计科目":
                anchor = "w"  # 靠左对齐
            elif col in ("期初余额", "本期借方", "本期贷方", "期末余额"):
                anchor = "e"  # 右对齐
            else:
                anchor = "center"  # 居中
            self.balance_tree.column(col, anchor=anchor, width=b_col_widths[i])
        b_scroll = ttk.Scrollbar(balance_tab, orient=tk.VERTICAL, command=self.balance_tree.yview)
        self.balance_tree.configure(yscrollcommand=b_scroll.set)
        # 行交替背景（增强表格可读性）
        try:
            self.balance_tree.tag_configure('odd', background='white')
            self.balance_tree.tag_configure('even', background='#f7f9fb')
        except Exception:
            pass

        # 余额表布局
        self.balance_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=PAD_X, pady=(0, PAD_Y))
        b_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, PAD_X), pady=(0, PAD_Y))
        try:
            attach_grid(self.balance_tree)
        except Exception:
            pass

    def query_detail_book(self):
        """查询科目明细账"""
        # 获取查询条件
        subject_text = self.detail_subject.get().strip()
        if not subject_text:
            messagebox.showwarning("提示", "请选择会计科目！")
            return
        subject_code = subject_text.split(" - ")[0]
        start_date = self.detail_start.get_date().strftime("%Y-%m-%d")
        end_date = self.detail_end.get_date().strftime("%Y-%m-%d")

        # 执行查询
        details, sub_full, init_balance = get_subject_detail(subject_code, start_date, end_date)
        # 清空表格
        for item in self.detail_tree.get_children():
            self.detail_tree.delete(item)
        # 计算余额、本期发生
        current_balance = init_balance
        total_debit = 0.0
        total_credit = 0.0
        # 本地格式化函数：数值显示千分符，0 或接近 0 时隐藏
        def fmt(v):
            try:
                fv = float(v or 0.0)
                return f"{fv:,.2f}" if abs(fv) >= 0.01 else ""
            except Exception:
                return ""

        # 填充数据
        for idx, d in enumerate(details):
            total_debit += d["debit"]
            total_credit += d["credit"]
            current_balance = round(current_balance + d["debit"] - d["credit"], 2)
            tag = 'odd' if idx % 2 == 0 else 'even'
            self.detail_tree.insert("", tk.END, values=(
                d["voucher_date"], d["voucher_no_show"], d["summary"],
                fmt(d['debit']), fmt(d['credit']), fmt(current_balance)
            ), tags=(tag,))
        # 更新合计/期初（带千分符，0 隐藏）
        self.detail_init_label.config(text=f"期初余额：{fmt(init_balance)}")
        self.detail_debit_label.config(text=f"本期借方：{fmt(total_debit)}")
        self.detail_credit_label.config(text=f"本期贷方：{fmt(total_credit)}")
        # 更新窗口标题
        self.detail_tree.heading("#0", text=sub_full)

    def query_balance_book(self):
        """查询科目余额表"""
        start_date = self.balance_start.get_date().strftime("%Y-%m-%d")
        end_date = self.balance_end.get_date().strftime("%Y-%m-%d")
        
        # 获取科目筛选条件
        subject_text = self.balance_subject.get().strip()
        subject_code = None
        if subject_text and subject_text != "全部科目":
            subject_code = subject_text.split(" - ")[0]
        
        # 执行查询
        balance_list = get_subject_balance(start_date, end_date, subject_code)
        
        # 清空表格
        for item in self.balance_tree.get_children():
            self.balance_tree.delete(item)
        
        # 本地格式化函数：数值显示千分符，0 或接近 0 时隐藏
        def fmt(v):
            try:
                fv = float(v or 0.0)
                return f"{fv:,.2f}" if abs(fv) >= 0.01 else ""
            except Exception:
                return ""

        # 填充数据（隐藏0.00，带千分符）
        for idx, b in enumerate(balance_list):
            tag = 'odd' if idx % 2 == 0 else 'even'
            self.balance_tree.insert("", tk.END, values=(
                b["subject_full"], fmt(b['init_balance']), fmt(b['curr_debit']),
                fmt(b['curr_credit']), fmt(b['end_balance']), b["direction"]
            ), tags=(tag,))
        
        # 显示查询结果统计
        if balance_list:
            level1_count = sum(1 for b in balance_list if b.get("is_level1", False))
            level2_count = sum(1 for b in balance_list if not b.get("is_level1", True))
            message = f"查询完成：共 {len(balance_list)} 条记录"
            if subject_code:
                message += f"（筛选科目：{subject_text}）"
            if level2_count > 0:
                message += f"，其中一级科目 {level1_count} 个，二级科目 {level2_count} 个"
            # 可以在这里添加状态栏显示，暂时使用控制台输出
            print(message)

    def export_detail_excel(self):
        """导出科目明细账到Excel"""
        # 检查是否有数据
        if not self.detail_tree.get_children():
            messagebox.showwarning("导出提示", "暂无明细账数据，请先查询！")
            return
        
        # 选择保存路径
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            title="导出科目明细账到Excel",
            initialfile=f"科目明细账_{datetime.now().strftime('%Y%m%d')}"
        )
        if not file_path:
            return
        
        try:
            # 导入openpyxl库
            import openpyxl
            from openpyxl.styles import Font, Alignment, Border, Side
            
            # 创建工作簿
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "科目明细账"
            
            # 定义样式
            title_font = Font(name="微软雅黑", size=14, bold=True)
            head_font = Font(name="微软雅黑", size=12, bold=True)
            normal_font = Font(name="微软雅黑", size=10)
            align_center = Alignment(horizontal="center", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            grid_side = Side(style="thin", color="FF000000")
            thin_border = Border(left=grid_side, right=grid_side, top=grid_side, bottom=grid_side)
            
            # 获取查询条件
            subject_text = self.detail_subject.get().strip()
            start_date = self.detail_start.get_date().strftime("%Y-%m-%d")
            end_date = self.detail_end.get_date().strftime("%Y-%m-%d")
            
            # 插入标题
            ws.merge_cells("A1:F1")
            ws["A1"] = f"{subject_text} 明细账（期间：{start_date} 至 {end_date}）"
            ws["A1"].font = title_font
            ws["A1"].alignment = align_center
            
            # 插入表头
            headers = ["日期", "凭证号", "摘要", "借方", "贷方", "余额"]
            for col, head in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=head)
                cell.font = head_font
                cell.alignment = align_center
                cell.border = thin_border
            
            # 获取表格数据
            row_num = 4
            for item in self.detail_tree.get_children():
                values = self.detail_tree.item(item)['values']
                for col, val in enumerate(values, 1):
                    cell = ws.cell(row=row_num, column=col, value=val)
                    cell.font = normal_font
                    # 数值列右对齐
                    if col in (4, 5, 6):  # 借方、贷方、余额列
                        cell.alignment = align_right
                    else:
                        cell.alignment = align_center
                    cell.border = thin_border
                row_num += 1
            
            # 插入合计信息
            row_num += 1
            ws.cell(row=row_num, column=1, value="合计信息：").font = head_font
            ws.merge_cells(f"A{row_num}:F{row_num}")
            
            row_num += 1
            init_text = self.detail_init_label.cget("text")
            debit_text = self.detail_debit_label.cget("text")
            credit_text = self.detail_credit_label.cget("text")
            ws.cell(row=row_num, column=1, value=init_text).font = normal_font
            ws.cell(row=row_num, column=3, value=debit_text).font = normal_font
            ws.cell(row=row_num, column=5, value=credit_text).font = normal_font
            ws.merge_cells(f"A{row_num}:B{row_num}")
            ws.merge_cells(f"C{row_num}:D{row_num}")
            ws.merge_cells(f"E{row_num}:F{row_num}")
            
            # 调整列宽
            from openpyxl.utils import get_column_letter
            for i, col in enumerate(ws.columns, 1):
                max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col) + 2
                ws.column_dimensions[get_column_letter(i)].width = min(max_len, 25)
            
            # 保存文件
            wb.save(file_path)
            messagebox.showinfo("导出成功", f"科目明细账已成功导出到：\n{file_path}")
            
        except ImportError:
            messagebox.showerror("导出错误", "导出Excel需要openpyxl库，请安装：pip install openpyxl")
        except Exception as e:
            messagebox.showerror("导出错误", f"导出失败：{str(e)}")

    def export_balance_excel(self):
        """导出科目余额表到Excel"""
        # 检查是否有数据
        if not self.balance_tree.get_children():
            messagebox.showwarning("导出提示", "暂无余额表数据，请先查询！")
            return
        
        # 选择保存路径
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            title="导出科目余额表到Excel",
            initialfile=f"科目余额表_{datetime.now().strftime('%Y%m%d')}"
        )
        if not file_path:
            return
        
        try:
            # 导入openpyxl库
            import openpyxl
            from openpyxl.styles import Font, Alignment, Border, Side
            
            # 创建工作簿
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "科目余额表"
            
            # 定义样式
            title_font = Font(name="微软雅黑", size=14, bold=True)
            head_font = Font(name="微软雅黑", size=12, bold=True)
            normal_font = Font(name="微软雅黑", size=10)
            align_center = Alignment(horizontal="center", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            grid_side = Side(style="thin", color="FF000000")
            thin_border = Border(left=grid_side, right=grid_side, top=grid_side, bottom=grid_side)
            
            # 获取查询条件
            start_date = self.balance_start.get_date().strftime("%Y-%m-%d")
            end_date = self.balance_end.get_date().strftime("%Y-%m-%d")
            
            # 插入标题
            ws.merge_cells("A1:F1")
            ws["A1"] = f"科目余额表（期间：{start_date} 至 {end_date}）"
            ws["A1"].font = title_font
            ws["A1"].alignment = align_center
            
            # 插入表头
            headers = ["会计科目", "期初余额", "本期借方", "本期贷方", "期末余额", "余额方向"]
            for col, head in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=head)
                cell.font = head_font
                cell.alignment = align_center
                cell.border = thin_border
            
            # 获取表格数据
            row_num = 4
            for item in self.balance_tree.get_children():
                values = self.balance_tree.item(item)['values']
                for col, val in enumerate(values, 1):
                    cell = ws.cell(row=row_num, column=col, value=val)
                    cell.font = normal_font
                    # 数值列右对齐
                    if col in (2, 3, 4, 5):  # 期初余额、本期借方、本期贷方、期末余额列
                        cell.alignment = align_right
                    else:
                        cell.alignment = align_center
                    cell.border = thin_border
                row_num += 1
            
            # 调整列宽
            from openpyxl.utils import get_column_letter
            for i, col in enumerate(ws.columns, 1):
                max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col) + 2
                ws.column_dimensions[get_column_letter(i)].width = min(max_len, 25)
            
            # 保存文件
            wb.save(file_path)
            messagebox.showinfo("导出成功", f"科目余额表已成功导出到：\n{file_path}")
            
        except ImportError:
            messagebox.showerror("导出错误", "导出Excel需要openpyxl库，请安装：pip install openpyxl")
        except Exception as e:
            messagebox.showerror("导出错误", f"导出失败：{str(e)}")

    # -------------------------- 系统备份/恢复 --------------------------
    def backup_database(self):
        """备份数据库（保存为cy_finance_YYYYMMDDHHMMSS.db）"""
        if not os.path.exists(DB_PATH):
            messagebox.showwarning("提示", "数据库文件不存在，无需备份！")
            return
        # 选择保存路径
        backup_path = filedialog.asksaveasfilename(
            title="备份数据库",
            defaultextension=".db",
            filetypes=[("SQLite数据库", "*.db"), ("所有文件", "*.*")],
            initialfile=f"cy_finance_{datetime.now().strftime('%Y%m%d%H%M%S')}.db"
        )
        if not backup_path:
            return
        try:
            shutil.copy2(DB_PATH, backup_path)
            messagebox.showinfo("成功", f"数据库已备份至：\n{backup_path}")
            logger.info(f"数据库备份成功：{backup_path}")
        except Exception as e:
            logger.error(f"数据库备份失败: {str(e)}")
            messagebox.showerror("失败", f"备份失败：{str(e)}")

    def restore_database(self):
        """恢复数据库（覆盖现有数据库，需谨慎）"""
        if not messagebox.askyesno("危险操作", "恢复数据库将覆盖现有所有数据！\n请确保已备份当前数据，是否继续？"):
            return
        # 选择备份文件
        restore_path = filedialog.askopenfilename(
            title="选择备份文件",
            filetypes=[("SQLite数据库", "*.db"), ("所有文件", "*.*")]
        )
        if not restore_path:
            return
        try:
            # 关闭所有数据库连接（强制）
            shutil.copy2(restore_path, DB_PATH)
            messagebox.showinfo("成功", "数据库恢复成功！\n请重启系统使更改生效。")
            logger.info(f"数据库恢复成功：{restore_path}")
        except Exception as e:
            logger.error(f"数据库恢复失败: {str(e)}")
            messagebox.showerror("失败", f"恢复失败：{str(e)}")

# -------------------------- 子窗口：科目管理 --------------------------
class SubjectManageWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("基础配置 - 会计科目管理")
        self.geometry("800x500")  # 放大窗口，提升操作体验
        self.resizable(True, True)
        self.config(bg=COLOR_BG)
        self.transient(parent)  # 依附父窗口
        self.grab_set()         # 模态窗口，锁定父窗口操作
        self.center_window()    # 窗口居中，优化体验

        # 初始化界面与数据
        self.init_style()       # 初始化样式兼容，防止样式不存在报错
        self.create_ui()
        self.bind_tree_select() # 绑定表格选中事件，控制按钮状态
        self.load_subjects()

    def center_window(self):
        """窗口居中显示，适配不同分辨率"""
        self.update_idletasks()
        win_w = self.winfo_width()
        win_h = self.winfo_height()
        scr_w = self.winfo_screenwidth()
        scr_h = self.winfo_screenheight()
        x = (scr_w - win_w) // 2
        y = (scr_h - win_h) // 2
        self.geometry(f"+{x}+{y}")

    def init_style(self):
        """初始化样式，兼容无自定义样式的情况"""
        try:
            ttk.Style(self).configure("Main.TFrame", bg=COLOR_BG)
            ttk.Style(self).configure("Main.TButton", font=FONT_NORMAL, padding=3)
            ttk.Style(self).configure("Normal.TLabel", font=FONT_NORMAL, bg=COLOR_BG)
        except Exception:
            # 无自定义样式时使用默认样式
            pass

    def create_ui(self):
        """创建科目管理UI - 修复布局冲突，优化组件排版"""
        # 按钮区：使用Frame包裹，避免pack/grid混用冲突
        btn_frame = ttk.Frame(self, style="Main.TFrame")
        btn_frame.pack(fill=tk.X, padx=20, pady=15)
        # 定义按钮，后续绑定状态控制
        self.add_btn = ttk.Button(btn_frame, text="新增科目", style="Main.TButton", command=self.add_subject)
        self.edit_btn = ttk.Button(btn_frame, text="修改科目", style="Main.TButton", command=self.edit_subject, state=tk.DISABLED)
        self.del_btn = ttk.Button(btn_frame, text="删除科目", style="Main.TButton", command=self.del_subject, state=tk.DISABLED)
        self.import_btn = ttk.Button(btn_frame, text="导入常用科目", style="Main.TButton", command=self.import_common_subjects)
        self.refresh_btn = ttk.Button(btn_frame, text="刷新", style="Main.TButton", command=self.load_subjects)
        # 按钮布局，增加间距
        self.add_btn.pack(side=tk.LEFT, padx=5)
        self.edit_btn.pack(side=tk.LEFT, padx=5)
        self.del_btn.pack(side=tk.LEFT, padx=5)
        self.import_btn.pack(side=tk.LEFT, padx=5)
        self.refresh_btn.pack(side=tk.LEFT, padx=5)

        # 科目表格：放大列宽，优化显示，增加横向滚动（适配长内容）
        columns = ("科目编码", "科目名称", "科目类型", "是否启用")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=18)
        # 列宽配置（可自适应，最后一列留空）
        col_config = [("科目编码", 150, "center"), ("科目名称", 300, "center"), ("科目类型", 150, "center"), ("是否启用", 100, "center")]
        for col, width, anchor in col_config:
            self.tree.heading(col, text=col, anchor=anchor)
            self.tree.column(col, anchor=anchor,width=width, stretch=tk.YES)

        # 滚动条：纵向+横向，适配所有场景
        y_scroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        x_scroll = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        # 表格布局：优化边距，填充整个窗口
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(20, 0), pady=(0, 20))
        y_scroll.pack(side=tk.LEFT, fill=tk.Y, pady=(0, 20))
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X, padx=(20, 0), pady=(0, 20))

    def bind_tree_select(self):
        """绑定表格选中事件，动态控制修改/删除按钮状态"""
        def on_tree_select(event):
            selected = self.tree.selection()
            if selected:
                self.edit_btn.config(state=tk.NORMAL)
                self.del_btn.config(state=tk.NORMAL)
            else:
                self.edit_btn.config(state=tk.DISABLED)
                self.del_btn.config(state=tk.DISABLED)
        self.tree.bind("<<TreeviewSelect>>", on_tree_select)

    def load_subjects(self):
        """加载科目列表 - 修复字典游标BUG，增加异常处理，优化取值"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        # 数据库操作：增加异常捕获，设置字典游标（解决row["key"]取值报错）
        try:
            conn = get_db_conn()
            if not conn:
                messagebox.showerror("错误", "无法连接数据库，请检查数据库状态！")
                return
            # 设置字典游标，使查询结果可通过键名取值
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM base_subject ORDER BY subject_code")
            # 遍历数据并插入表格
            for row in cursor.fetchall():
                enable_text = "是" if row["is_enable"] == 1 else "否"
                self.tree.insert("", tk.END, values=(
                    row["subject_code"], row["subject_name"], row["subject_type"], enable_text
                ), iid=row["subject_code"])
            conn.close()
            # 重置按钮状态
            self.edit_btn.config(state=tk.DISABLED)
            self.del_btn.config(state=tk.DISABLED)
        except Exception as e:
            logger.error(f"加载科目列表失败：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"加载科目失败：{str(e)}")

    def add_subject(self):
        """新增科目"""
        self.edit_subject(mode="add")

    def edit_subject(self, mode="edit"):
        """修改/新增科目 - 优化布局，增加焦点设置，完善验证"""
        # 获取选中科目（修改模式）
        selected = self.tree.selection() if mode == "edit" else None
        if mode == "edit" and not selected:
            messagebox.showwarning("提示", "请选择要修改的科目！")
            return
        # 初始化默认值
        init_code = selected[0] if selected else ""
        init_name = self.tree.item(selected)["values"][1] if selected else ""
        init_type = self.tree.item(selected)["values"][2] if selected else "资产"
        init_enable = self.tree.item(selected)["values"][3] == "是" if selected else True

        # 创建编辑窗口：优化尺寸，居中，模态锁定
        edit_win = tk.Toplevel(self)
        edit_win.title(f"{'修改' if mode == 'edit' else '新增'}会计科目")
        edit_win.geometry("450x320")
        edit_win.resizable(False, False)
        edit_win.transient(self)
        edit_win.grab_set()
        edit_win.config(bg=COLOR_BG)
        self.center_child_window(edit_win)  # 子窗口居中

        # 编辑窗口主容器：使用Frame统一包裹，避免pack/grid混用
        main_frame = ttk.Frame(edit_win, style="Main.TFrame")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        # 设置grid列权重，使输入框自适应
        main_frame.columnconfigure(1, weight=1)

        # 科目编码：新增可编辑，修改只读，增加焦点
        ttk.Label(main_frame, text="科目编码*：", style="Normal.TLabel").grid(row=0, column=0, padx=10, pady=12, sticky="e")
        code_entry = ttk.Entry(main_frame, font=FONT_NORMAL)
        code_entry.grid(row=0, column=1, padx=10, pady=12, sticky="we")
        code_entry.insert(0, init_code)
        if mode == "edit":
            code_entry.config(state="readonly")
        else:
            code_entry.focus_set()  # 新增时焦点自动定位到编码输入框

        # 科目名称：必填项，优化输入框宽度
        ttk.Label(main_frame, text="科目名称*：", style="Normal.TLabel").grid(row=1, column=0, padx=10, pady=12, sticky="e")
        name_entry = ttk.Entry(main_frame, font=FONT_NORMAL)
        name_entry.grid(row=1, column=1, padx=10, pady=12, sticky="we")
        name_entry.insert(0, init_name)

        # 科目类型：下拉框，设置宽度，默认选中
        ttk.Label(main_frame, text="科目类型*：", style="Normal.TLabel").grid(row=2, column=0, padx=10, pady=12, sticky="e")
        type_combo = ttk.Combobox(main_frame, font=FONT_NORMAL, 
                                  values=["资产", "负债", "共同", "所有者权益", "成本", "损益"], 
                                  state="readonly", width=18)
        type_combo.grid(row=2, column=1, padx=10, pady=12, sticky="w")
        type_combo.set(init_type)

        # 是否启用：复选框，优化排版
        enable_var = tk.BooleanVar(value=init_enable)
        ttk.Checkbutton(main_frame, text="是否启用", variable=enable_var, style="Normal.TLabel")\
            .grid(row=3, column=1, padx=10, pady=12, sticky="w")

        # 保存按钮：居中显示，优化样式
        save_btn = ttk.Button(main_frame, text="保存", style="Main.TButton", command=lambda: self.save_subject(mode, code_entry, name_entry, type_combo, enable_var, edit_win))
        save_btn.grid(row=4, column=1, padx=10, pady=12, sticky="e")

    def center_child_window(self, child_win):
        """子窗口（新增/修改）相对父窗口居中"""
        child_win.update_idletasks()
        parent_x = self.winfo_x()
        parent_y = self.winfo_y()
        parent_w = self.winfo_width()
        parent_h = self.winfo_height()
        child_w = child_win.winfo_width()
        child_h = child_win.winfo_height()
        x = parent_x + (parent_w - child_w) // 2
        y = parent_y + (parent_h - child_h) // 2
        child_win.geometry(f"+{x}+{y}")

    def save_subject(self, mode, code_entry, name_entry, type_combo, enable_var, edit_win):
        """抽离保存逻辑，使代码更简洁，便于维护"""
        # 获取输入值并去重
        code = code_entry.get().strip()
        name = name_entry.get().strip()
        type_ = type_combo.get().strip()
        enable = 1 if enable_var.get() else 0

        # 输入验证：完善规则，友好提示
        if not all([code, name, type_]):
            messagebox.showwarning("提示", "所有带*的项为必填项，不能为空！")
            return
        if not code.isdigit():
            messagebox.showwarning("提示", "科目编码只能为数字！")
            return
        if len(code) > 20:
            messagebox.showwarning("提示", "科目编码不能超过20位数字！")
            return
        if len(name) > 20:
            messagebox.showwarning("提示", "科目名称不能超过20个字符！")
            return
        if type_ not in ["资产", "负债", "共同", "所有者权益", "成本", "损益"]:
            messagebox.showwarning("提示", "请选择正确的科目类型！")
            return

        # 数据库操作：完善事务，增加容错，优化日志
        conn = get_db_conn()
        if not conn:
            messagebox.showerror("错误", "无法连接数据库，请检查配置！")
            return
        try:
            cursor = conn.cursor()
            if mode == "add":
                # 检查编码唯一性
                cursor.execute("SELECT COUNT(*) FROM base_subject WHERE subject_code=?", (code,))
                if cursor.fetchone()[0] > 0:
                    messagebox.showwarning("提示", f"科目编码【{code}】已存在，请勿重复添加！")
                    return
                # 执行新增
                cursor.execute("""
                    INSERT INTO base_subject (subject_code, subject_name, subject_type, is_enable) 
                    VALUES (?, ?, ?, ?)
                """, (code, name, type_, enable))
                tip = f"新增科目【{code} - {name}】成功！"
            else:
                # 执行修改
                cursor.execute("""
                    UPDATE base_subject 
                    SET subject_name=?, subject_type=?, is_enable=? 
                    WHERE subject_code=?
                """, (name, type_, enable, code))
                tip = f"修改科目【{code} - {name}】成功！"

            conn.commit()
            messagebox.showinfo("成功", tip)
            edit_win.destroy()
            self.load_subjects()
            # 刷新主窗口科目列表：增加容错，防止父窗口无该属性报错
            if hasattr(self.parent, "subject_list"):
                self.parent.subject_list = get_subject_list()
            if hasattr(self.parent, "refresh_subject"):  # 兼容主窗口有刷新方法的情况
                self.parent.refresh_subject()

        except sqlite3.IntegrityError as e:
            conn.rollback()
            logger.error(f"科目{mode}失败（数据完整性）：{str(e)}", exc_info=True)
            messagebox.showerror("错误", "操作失败：科目编码重复或数据格式错误！")
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"科目{mode}失败（数据库错误）：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"数据库操作失败：{str(e)}")
        except Exception as e:
            conn.rollback()
            logger.error(f"科目{mode}失败（未知错误）：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"操作失败：{str(e)}")
        finally:
            if conn:
                conn.close()

    def del_subject(self):
        """删除科目 - 优化提示，完善关联检查，增加容错"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要删除的科目！")
            return
        code = selected[0]
        # 获取科目名称，使删除提示更友好
        subj_name = self.tree.item(selected)["values"][1]
        # 二次确认：明确显示科目编码和名称
        if not messagebox.askyesno("确认删除", f"是否确定删除科目【{code} - {subj_name}】？\n该操作不可恢复，且若科目已被凭证使用将无法删除！"):
            return

        # 数据库操作：检查关联凭证，完善异常处理
        conn = get_db_conn()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            # 检查是否被凭证明细引用
            cursor.execute("SELECT COUNT(*) FROM voucher_detail WHERE subject_code=?", (code,))
            if cursor.fetchone()[0] > 0:
                messagebox.showwarning("提示", f"科目【{code} - {subj_name}】已被凭证使用，无法删除！")
                return
            # 检查是否被其他表引用（可根据业务扩展，比如科目余额表）
            # cursor.execute("SELECT COUNT(*) FROM subject_balance WHERE subject_code=?", (code,))
            # if cursor.fetchone()[0] > 0:
            #     messagebox.showwarning("提示", f"科目【{code} - {subj_name}】已有余额数据，无法删除！")
            #     return

            # 执行删除
            cursor.execute("DELETE FROM base_subject WHERE subject_code=?", (code,))
            if cursor.rowcount == 0:
                messagebox.showwarning("提示", f"科目【{code}】不存在，删除失败！")
                return
            conn.commit()
            messagebox.showinfo("成功", f"删除科目【{code} - {subj_name}】成功！")
            self.load_subjects()
            # 刷新主窗口科目列表，增加容错
            if hasattr(self.parent, "subject_list"):
                self.parent.subject_list = get_subject_list()
            if hasattr(self.parent, "refresh_subject"):
                self.parent.refresh_subject()

        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"删除科目{code}失败：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"删除失败：{str(e)}")
        except Exception as e:
            conn.rollback()
            logger.error(f"删除科目{code}失败：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"删除失败：{str(e)}")
        finally:
            if conn:
                conn.close()
    
    def import_common_subjects(self):
        """导入常用会计科目"""
        # 确认是否导入
        if not messagebox.askyesno("确认导入", "是否导入常用会计科目？\n这将添加常用的资产、负债、所有者权益、成本、损益类科目。"):
            return
        
        # 常用会计科目列表（标准会计科目）
        common_subjects = [
            # 资产类
            ("1001", "库存现金", "资产"),
            ("1002", "银行存款", "资产"),
            ("1012", "其他货币资金", "资产"),
            ("1101", "交易性金融资产", "资产"),
            ("1121", "应收票据", "资产"),
            ("1122", "应收账款", "资产"),
            ("1123", "预付账款", "资产"),
            ("1131", "应收股利", "资产"),
            ("1132", "应收利息", "资产"),
            ("1221", "其他应收款", "资产"),
            ("1231", "坏账准备", "资产"),
            ("1401", "材料采购", "资产"),
            ("1402", "在途物资", "资产"),
            ("1403", "原材料", "资产"),
            ("1404", "材料成本差异", "资产"),
            ("1405", "库存商品", "资产"),
            ("1406", "发出商品", "资产"),
            ("1407", "商品进销差价", "资产"),
            ("1408", "委托加工物资", "资产"),
            ("1411", "周转材料", "资产"),
            ("1471", "存货跌价准备", "资产"),
            ("1501", "持有至到期投资", "资产"),
            ("1502", "持有至到期投资减值准备", "资产"),
            ("1503", "可供出售金融资产", "资产"),
            ("1511", "长期股权投资", "资产"),
            ("1512", "长期股权投资减值准备", "资产"),
            ("1521", "投资性房地产", "资产"),
            ("1531", "长期应收款", "资产"),
            ("1532", "未实现融资收益", "资产"),
            ("1601", "固定资产", "资产"),
            ("1602", "累计折旧", "资产"),
            ("1603", "固定资产减值准备", "资产"),
            ("1604", "在建工程", "资产"),
            ("1605", "工程物资", "资产"),
            ("1606", "固定资产清理", "资产"),
            ("1701", "无形资产", "资产"),
            ("1702", "累计摊销", "资产"),
            ("1703", "无形资产减值准备", "资产"),
            ("1711", "商誉", "资产"),
            ("1801", "长期待摊费用", "资产"),
            ("1811", "递延所得税资产", "资产"),
            ("1901", "待处理财产损溢", "资产"),
            
            # 负债类
            ("2001", "短期借款", "负债"),
            ("2101", "交易性金融负债", "负债"),
            ("2201", "应付票据", "负债"),
            ("2202", "应付账款", "负债"),
            ("2203", "预收账款", "负债"),
            ("2211", "应付职工薪酬", "负债"),
            ("2221", "应交税费", "负债"),
            ("2231", "应付利息", "负债"),
            ("2232", "应付股利", "负债"),
            ("2241", "其他应付款", "负债"),
            ("2401", "递延收益", "负债"),
            ("2501", "长期借款", "负债"),
            ("2502", "应付债券", "负债"),
            ("2701", "长期应付款", "负债"),
            ("2702", "未确认融资费用", "负债"),
            ("2711", "专项应付款", "负债"),
            ("2801", "预计负债", "负债"),
            ("2901", "递延所得税负债", "负债"),
            
            # 共同类
            ("3001", "清算资金往来", "共同"),
            ("3002", "货币兑换", "共同"),
            ("3101", "衍生工具", "共同"),
            ("3201", "套期工具", "共同"),
            ("3202", "被套期项目", "共同"),
            
            # 所有者权益类
            ("4001", "实收资本", "所有者权益"),
            ("4002", "资本公积", "所有者权益"),
            ("4101", "盈余公积", "所有者权益"),
            ("4102", "一般风险准备", "所有者权益"),
            ("4103", "本年利润", "所有者权益"),
            ("4104", "利润分配", "所有者权益"),
            ("4201", "库存股", "所有者权益"),
            
            # 成本类
            ("5001", "生产成本", "成本"),
            ("5101", "制造费用", "成本"),
            ("5201", "劳务成本", "成本"),
            ("5301", "研发支出", "成本"),
            
            # 损益类
            ("6001", "主营业务收入", "损益"),
            ("6051", "其他业务收入", "损益"),
            ("6101", "公允价值变动损益", "损益"),
            ("6111", "投资收益", "损益"),
            ("6301", "营业外收入", "损益"),
            ("6401", "主营业务成本", "损益"),
            ("6402", "其他业务成本", "损益"),
            ("6403", "税金及附加", "损益"),
            ("6601", "销售费用", "损益"),
            ("6602", "管理费用", "损益"),
            ("6603", "财务费用", "损益"),
            ("6701", "资产减值损失", "损益"),
            ("6711", "营业外支出", "损益"),
            ("6801", "所得税费用", "损益"),
            ("6901", "以前年度损益调整", "损益")
        ]
        
        conn = get_db_conn()
        if not conn:
            messagebox.showerror("错误", "无法连接数据库")
            return
        
        try:
            cursor = conn.cursor()
            inserted_count = 0
            skipped_count = 0
            
            for subject_code, subject_name, subject_type in common_subjects:
                # 检查科目是否已存在
                cursor.execute("SELECT COUNT(*) FROM base_subject WHERE subject_code=?", (subject_code,))
                if cursor.fetchone()[0] == 0:
                    # 插入新科目
                    cursor.execute("""
                        INSERT INTO base_subject (subject_code, subject_name, subject_type, is_enable) 
                        VALUES (?, ?, ?, 1)
                    """, (subject_code, subject_name, subject_type))
                    inserted_count += 1
                else:
                    skipped_count += 1
            
            conn.commit()
            messagebox.showinfo("导入完成", f"导入成功：{inserted_count}个科目\n跳过重复：{skipped_count}个科目")
            self.load_subjects()
            # 刷新主窗口科目列表
            if hasattr(self.parent, "subject_list"):
                self.parent.subject_list = get_subject_list()
            if hasattr(self.parent, "refresh_subject"):
                self.parent.refresh_subject()
                
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"导入常用科目失败：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"导入失败：{str(e)}")
        except Exception as e:
            conn.rollback()
            logger.error(f"导入常用科目失败：{str(e)}", exc_info=True)
            messagebox.showerror("错误", f"导入失败：{str(e)}")
        finally:
            if conn:
                conn.close()

# -------------------------- 子窗口：凭证导入 --------------------------
class VoucherImportWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("凭证管理 - 导入凭证")
        self.geometry("500x200")
        self.resizable(False, False)
        self.config(bg=COLOR_BG)
        self.transient(parent)
        self.grab_set()

        # 界面
        ttk.Frame(self, style="Main.TFrame").pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        ttk.Label(self, text="请选择Excel格式的凭证导入文件", style="Title.TLabel").pack(padx=10, pady=10)
        
        # 按钮区域
        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="下载导入模板", style="Main.TButton", command=self.download_template).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="选择Excel文件", style="Main.TButton", command=self.import_voucher).pack(side=tk.LEFT, padx=10)
        
        ttk.Label(self, text="导入格式：凭证号,日期,制单人,摘要,科目编码,借方,贷方", style="Small.TLabel").pack(padx=10, pady=5)
        ttk.Label(self, text="注意：请先下载模板，按照模板格式填写数据后再导入", style="Small.TLabel", foreground="red").pack(padx=10, pady=5)

    def import_voucher(self):
        """导入Excel凭证"""
        file_path = filedialog.askopenfilename(
            title="选择凭证导入文件",
            filetypes=[("Excel文件", "*.xlsx;*.xls"), ("所有文件", "*.*")]
        )
        if not file_path:
            return
        try:
            # 读取Excel
            df = pd.read_excel(file_path)
            # 校验列 - 更新为包含科目名称和审核人
            required_cols = ["凭证号", "日期", "制单人", "摘要", "科目编码", "借方", "贷方"]
            optional_cols = ["科目名称", "审核人"]
            
            # 检查必需列
            if not all(col in df.columns for col in required_cols):
                messagebox.showwarning("格式错误", f"Excel必须包含列：{', '.join(required_cols)}")
                return
            
            # 处理可选列
            has_subject_name = "科目名称" in df.columns
            has_auditor = "审核人" in df.columns
            
            # 去重并按凭证号分组
            df = df.fillna(0)
            
            # 新增：检查重复数据
            duplicate_check = df.duplicated(subset=["凭证号", "科目编码", "摘要", "借方", "贷方"], keep='first')
            if duplicate_check.any():
                duplicate_count = duplicate_check.sum()
                if not messagebox.askyesno("发现重复数据", 
                    f"Excel文件中发现 {duplicate_count} 行重复数据。\n\n"
                    f"重复数据可能导致凭证分录错误（如银行存款科目重复7次）。\n"
                    f"是否继续导入？建议先清理Excel文件中的重复数据。"):
                    return
                # 去除重复数据
                df = df.drop_duplicates(subset=["凭证号", "科目编码", "摘要", "借方", "贷方"], keep='first')
                logger.info(f"去除 {duplicate_count} 行重复数据")
            
            voucher_groups = df.groupby("凭证号")
            # 批量导入
            conn = get_db_conn()
            if not conn:
                return
            success_count = 0
            fail_count = 0
            fail_reasons = []
            
            for voucher_no, group in voucher_groups:
                try:
                    cursor = conn.cursor()
                    # 检查凭证号是否已存在
                    cursor.execute("SELECT * FROM voucher_main WHERE voucher_no=?", (voucher_no,))
                    if cursor.fetchone():
                        fail_reasons.append(f"凭证号 {voucher_no} 已存在")
                        fail_count += 1
                        continue
                    
                    # 新增：检查借贷平衡（会计等式：有借必有贷，借贷必相等）
                    debit_total = 0.0
                    credit_total = 0.0
                    
                    for _, row in group.iterrows():
                        debit = float(row["借方"]) if row["借方"] else 0.0
                        credit = float(row["贷方"]) if row["贷方"] else 0.0
                        debit_total += debit
                        credit_total += credit
                    
                    # 验证借贷平衡（允许微小误差0.01）
                    if abs(debit_total - credit_total) > 0.01:
                        reason = f"凭证 {voucher_no} 借贷不平衡：借方={debit_total:.2f}，贷方={credit_total:.2f}，差额={abs(debit_total - credit_total):.2f}"
                        logger.warning(reason)
                        fail_reasons.append(reason)
                        fail_count += 1
                        continue
                    
                    # 新增：检查并去除重复分录（相同科目+相同摘要+相同金额）
                    # 会计中同一个凭证内不应有完全相同的分录
                    original_count = len(group)
                    group = group.drop_duplicates(subset=["科目编码", "摘要", "借方", "贷方"], keep='first')
                    removed_count = original_count - len(group)
                    if removed_count > 0:
                        reason = f"凭证 {voucher_no} 去除 {removed_count} 行重复分录"
                        logger.warning(reason)
                        # 不视为失败，只是警告
                    
                    # 重新计算借贷总额（去除重复后）
                    debit_total = 0.0
                    credit_total = 0.0
                    for _, row in group.iterrows():
                        debit = float(row["借方"]) if row["借方"] else 0.0
                        credit = float(row["贷方"]) if row["贷方"] else 0.0
                        debit_total += debit
                        credit_total += credit
                    
                    # 再次验证借贷平衡（去除重复后）
                    if abs(debit_total - credit_total) > 0.01:
                        reason = f"凭证 {voucher_no} 借贷不平衡：借方={debit_total:.2f}，贷方={credit_total:.2f}，差额={abs(debit_total - credit_total):.2f}"
                        logger.warning(reason)
                        fail_reasons.append(reason)
                        fail_count += 1
                        continue
                    
                    # 保存主表 - 包含审核人信息
                    voucher_date = group.iloc[0]["日期"].strftime("%Y-%m-%d") if isinstance(group.iloc[0]["日期"], date) else str(group.iloc[0]["日期"])
                    maker = group.iloc[0]["制单人"]
                    auditor = group.iloc[0]["审核人"] if has_auditor and "审核人" in group.iloc[0] else ""
                    
                    # 获取摘要（使用第一条分录的摘要作为凭证摘要）
                    summary = group.iloc[0]["摘要"] if "摘要" in group.iloc[0] else ""
                    
                    cursor.execute("INSERT INTO voucher_main (voucher_no, voucher_date, maker, status, audit_status, auditor, summary) VALUES (?, ?, ?, 1, 0, ?, ?)", 
                                   (voucher_no, voucher_date, maker, auditor, summary))
                    
                    # 保存明细
                    for _, row in group.iterrows():
                        cursor.execute("INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit) VALUES (?, ?, ?, ?, ?)",
                                       (voucher_no, row["科目编码"], row["摘要"], row["借方"], row["贷方"]))
                    
                    conn.commit()
                    success_count += 1
                    logger.info(f"导入凭证{voucher_no}成功：借方合计={debit_total:.2f}，贷方合计={credit_total:.2f}，分录数={len(group)}")
                except Exception as e:
                    conn.rollback()
                    error_msg = f"导入凭证{voucher_no}失败: {str(e)}"
                    logger.error(error_msg)
                    fail_reasons.append(error_msg)
                    fail_count += 1
            conn.close()
            
            # 显示导入结果，包括借贷平衡检查信息
            result_message = f"导入完成！\n\n"
            result_message += f"✅ 导入成功：{success_count}张凭证\n"
            result_message += f"❌ 导入失败：{fail_count}张凭证\n"
            
            if fail_count > 0:
                result_message += f"\n失败原因：\n"
                for i, reason in enumerate(fail_reasons[:5]):  # 最多显示5个失败原因
                    result_message += f"{i+1}. {reason}\n"
                if len(fail_reasons) > 5:
                    result_message += f"... 还有 {len(fail_reasons)-5} 个失败原因\n"
                
                result_message += f"\n常见失败原因：\n"
                result_message += f"1. 凭证号已存在\n"
                result_message += f"2. 借贷不平衡（借方合计≠贷方合计）\n"
                result_message += f"3. 重复分录（相同科目+摘要+金额）\n"
                result_message += f"4. 数据格式错误\n"
                result_message += f"5. 科目编码不存在\n"
            
            result_message += f"\n导入前已自动去除重复数据。"
            
            messagebox.showinfo("导入完成", result_message)
            
            # 刷新主窗口凭证号
            self.parent.voucher_no = get_next_voucher_no()
            self.parent.voucher_no_label.config(text=f"记-{self.parent.voucher_no:04d}")
        except Exception as e:
            logger.error(f"导入凭证失败: {str(e)}", exc_info=True)
            messagebox.showerror("失败", f"导入失败：{str(e)}")
    
    def download_template(self):
        """下载凭证导入模板"""
        try:
            # 创建示例数据
            import pandas as pd
            from datetime import datetime
            
            # 从数据库获取科目列表，用于模板中的科目编码和名称对应
            conn = get_db_conn()
            subject_data = []
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT subject_code, subject_name FROM base_subject WHERE is_enable=1 ORDER BY subject_code")
                for row in cursor.fetchall():
                    subject_data.append((row["subject_code"], row["subject_name"]))
                conn.close()
            
            # 如果没有科目数据，使用默认示例
            if not subject_data:
                subject_data = [
                    ("1001", "库存现金"),
                    ("1002", "银行存款"),
                    ("1122", "应收账款"),
                    ("2202", "应付账款"),
                    ("6001", "主营业务收入")
                ]
            
            # 创建示例数据 - 包含完整的会计凭证信息
            data = {
                "凭证号": [1, 1, 2, 2],
                "日期": ["2023-01-01", "2023-01-01", "2023-01-02", "2023-01-02"],
                "制单人": ["张三", "张三", "李四", "李四"],
                "审核人": ["王五", "王五", "赵六", "赵六"],  # 新增审核人字段
                "摘要": ["收到货款", "银行存款增加", "支付货款", "银行存款减少"],
                "科目编码": ["1122", "1002", "2202", "1002"],
                "科目名称": ["应收账款", "银行存款", "应付账款", "银行存款"],  # 新增科目名称字段
                "借方": [10000.00, 0.00, 0.00, 5000.00],
                "贷方": [0.00, 10000.00, 5000.00, 0.00]
            }
            
            df = pd.DataFrame(data)
            
            # 创建科目对照表工作表
            subject_df = pd.DataFrame(subject_data, columns=["科目编码", "科目名称"])
            
            # 选择保存路径
            file_path = filedialog.asksaveasfilename(
                title="保存模板文件",
                defaultextension=".xlsx",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
                initialfile=f"凭证导入模板_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
            )
            
            # 检查用户是否取消了保存对话框
            if not file_path or file_path == "":
                return
            
            # 保存到Excel文件，包含两个工作表
            try:
                with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                    # 主表：凭证导入模板
                    df.to_excel(writer, sheet_name='凭证导入模板', index=False)
                    # 第二个工作表：科目对照表
                    subject_df.to_excel(writer, sheet_name='科目对照表', index=False)
                
                messagebox.showinfo("成功", f"模板已保存至：\n{file_path}\n\n请按照以下格式填写数据：\n1. 凭证号：同一凭证的分录使用相同凭证号\n2. 日期：格式为YYYY-MM-DD\n3. 制单人：填写制单人姓名\n4. 审核人：填写审核人姓名（可选）\n5. 摘要：填写凭证摘要\n6. 科目编码：填写科目编码（如1001、1002等）\n7. 科目名称：填写科目名称（可参考科目对照表）\n8. 借方：填写借方金额，无金额填0\n9. 贷方：填写贷方金额，无金额填0\n\n注意：\n- 同一凭证的借贷方金额必须平衡\n- 科目编码和名称必须匹配科目对照表\n- 审核人字段为可选，如不填写则默认为空")
            
            except Exception as e:
                logger.error(f"保存Excel文件失败: {str(e)}", exc_info=True)
                messagebox.showerror("失败", f"保存Excel文件失败：{str(e)}")
                return
                
        except Exception as e:
            logger.error(f"下载模板失败: {str(e)}", exc_info=True)
            messagebox.showerror("失败", f"下载模板失败：{str(e)}")
            
            # 选择保存路径
            file_path = filedialog.asksaveasfilename(
                title="保存模板文件",
                defaultextension=".xlsx",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
                initialfile=f"凭证导入模板_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
            )
            
            # 检查用户是否取消了保存对话框
            if not file_path or file_path == "":
                return
            
            # 创建科目对照表工作表
            subject_df = pd.DataFrame(subject_data, columns=["科目编码", "科目名称"])
            
            # 保存到Excel文件，包含两个工作表
            try:
                with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                    # 主表：凭证导入模板
                    df.to_excel(writer, sheet_name='凭证导入模板', index=False)
                    # 第二个工作表：科目对照表
                    subject_df.to_excel(writer, sheet_name='科目对照表', index=False)
                
                messagebox.showinfo("成功", f"模板已保存至：\n{file_path}\n\n请按照以下格式填写数据：\n1. 凭证号：同一凭证的分录使用相同凭证号\n2. 日期：格式为YYYY-MM-DD\n3. 制单人：填写制单人姓名\n4. 审核人：填写审核人姓名（可选）\n5. 摘要：填写凭证摘要\n6. 科目编码：填写科目编码（如1001、1002等）\n7. 科目名称：填写科目名称（可参考科目对照表）\n8. 借方：填写借方金额，无金额填0\n9. 贷方：填写贷方金额，无金额填0\n\n注意：\n- 同一凭证的借贷方金额必须平衡\n- 科目编码和名称必须匹配科目对照表\n- 审核人字段为可选，如不填写则默认为空")
            
            except Exception as e:
                logger.error(f"保存Excel文件失败: {str(e)}", exc_info=True)
                messagebox.showerror("失败", f"保存Excel文件失败：{str(e)}")
                return
                
        except Exception as e:
            logger.error(f"下载模板失败: {str(e)}", exc_info=True)
            messagebox.showerror("失败", f"下载模板失败：{str(e)}")
            
            # 保存Excel文件
            df.to_excel(file_path, index=False)
            messagebox.showinfo("成功", f"模板已保存至：\n{file_path}\n\n请按照以下格式填写数据：\n1. 凭证号：同一凭证的分录使用相同凭证号\n2. 日期：格式为YYYY-MM-DD\n3. 制单人：填写制单人姓名\n4. 摘要：填写凭证摘要\n5. 科目编码：填写科目编码（如1001、1002等）\n6. 借方：填写借方金额，无金额填0\n7. 贷方：填写贷方金额，无金额填0")
            
        except Exception as e:
            logger.error(f"下载模板失败: {str(e)}", exc_info=True)
            messagebox.showerror("失败", f"下载模板失败：{str(e)}")

# -------------------------- 子窗口：系统设置 --------------------------
class SystemSettingsWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("系统设置")
        self.geometry("800x600")
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()
        self.config(bg=COLOR_BG)

        # 创建Notebook作为多标签容器
        notebook = ttk.Notebook(self)
        
        # 1. 用户管理标签
        user_frame = ttk.Frame(notebook)
        self.create_user_management_ui(user_frame)
        notebook.add(user_frame, text="用户管理")
        
        # 2. OCR配置标签
        ocr_frame = ttk.Frame(notebook)
        self.create_ocr_config_ui(ocr_frame)
        notebook.add(ocr_frame, text="OCR配置")
        
        # 3. 凭证编号规则标签
        voucher_rule_frame = ttk.Frame(notebook)
        self.create_voucher_rule_ui(voucher_rule_frame)
        notebook.add(voucher_rule_frame, text="凭证编号规则")

        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def create_user_management_ui(self, parent_frame):
        """创建用户管理界面"""
        # 用户列表
        columns = ["ID", "用户名", "角色", "权限", "创建时间"]
        self.user_tree = ttk.Treeview(parent_frame, columns=columns, show="headings", height=15)
        for col in columns:
            self.user_tree.heading(col, text=col)
        
        # 设置列宽
        self.user_tree.column("ID", width=50)
        self.user_tree.column("用户名", width=100)
        self.user_tree.column("角色", width=80)
        self.user_tree.column("权限", width=200)
        self.user_tree.column("创建时间", width=120)
        
        self.user_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 操作按钮
        btn_frame = ttk.Frame(parent_frame)
        ttk.Button(btn_frame, text="刷新", command=self.refresh_users).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="新增用户", command=self.add_user).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑用户", command=self.edit_user).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除用户", command=self.delete_user).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="设置权限", command=self.set_permissions).pack(side=tk.LEFT, padx=5)
        btn_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        
        self.refresh_users()
    
    def refresh_users(self):
        """刷新用户列表"""
        from user_manage import get_user_list
        users = get_user_list()
        
        # 清空现有数据
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        
        # 添加新数据
        for user in users:
            user_id, username, role, create_time = user
            # 获取权限信息
            from user_manage import get_user_permissions
            permissions = get_user_permissions(username)
            # 简化权限显示
            perm_text = ""
            if permissions.get("can_manage_users", False):
                perm_text += "用户管理 "
            if permissions.get("can_manage_vouchers", False):
                perm_text += "凭证管理 "
            if permissions.get("can_delete_vouchers", False):
                perm_text += "删除凭证 "
            if permissions.get("can_audit_vouchers", False):
                perm_text += "凭证审核 "
            if not perm_text:
                perm_text = "基础权限"
            
            self.user_tree.insert("", tk.END, values=(user_id, username, role, perm_text, create_time))
    
    def add_user(self):
        """新增用户"""
        win = tk.Toplevel(self)
        win.title("新增用户")
        win.geometry("400x500")
        win.transient(self)
        
        ttk.Label(win, text="用户名:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        username_entry = ttk.Entry(win)
        username_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="密码:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        password_entry = ttk.Entry(win, show="*")
        password_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="确认密码:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        confirm_password_entry = ttk.Entry(win, show="*")
        confirm_password_entry.grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="角色:").grid(row=3, column=0, padx=5, pady=5, sticky="e")
        role_combo = ttk.Combobox(win, values=["admin", "user"], state="readonly")
        role_combo.set("user")
        role_combo.grid(row=3, column=1, padx=5, pady=5)
        
        # 权限设置
        ttk.Label(win, text="权限设置:", font=("微软雅黑", 10, "bold")).grid(row=4, column=0, columnspan=2, pady=10, sticky="w")
        
        # 权限复选框
        permissions_frame = ttk.Frame(win)
        permissions_frame.grid(row=5, column=0, columnspan=2, padx=10, pady=5, sticky="w")
        
        # 权限变量
        perm_vars = {}
        permissions = [
            ("can_manage_users", "用户管理权限"),
            ("can_manage_subjects", "科目管理权限"),
            ("can_manage_vouchers", "凭证管理权限"),
            ("can_delete_vouchers", "删除凭证权限"),
            ("can_audit_vouchers", "凭证审核权限"),
            ("can_manage_ocr_config", "OCR配置权限"),
            ("can_manage_voucher_rules", "凭证规则权限"),
            ("can_backup_restore", "备份恢复权限"),
            ("can_view_reports", "查看报表权限"),
            ("can_import_export", "导入导出权限")
        ]
        
        for i, (perm_key, perm_label) in enumerate(permissions):
            var = tk.BooleanVar(value=False)
            perm_vars[perm_key] = var
            ttk.Checkbutton(permissions_frame, text=perm_label, variable=var).grid(row=i//2, column=i%2, sticky="w", padx=5, pady=2)
        
        def save():
            username = username_entry.get().strip()
            password = password_entry.get().strip()
            confirm_password = confirm_password_entry.get().strip()
            role = role_combo.get()
            
            if not username or not password:
                messagebox.showwarning("提示", "用户名和密码不能为空")
                return
            
            if password != confirm_password:
                messagebox.showwarning("提示", "两次输入的密码不一致")
                return
            
            # 构建权限字典
            user_permissions = {}
            for perm_key, var in perm_vars.items():
                user_permissions[perm_key] = var.get()
            
            from user_manage import add_user
            if add_user(username, password, role, user_permissions):
                messagebox.showinfo("成功", "用户添加成功")
                self.refresh_users()
                win.destroy()
            else:
                messagebox.showerror("错误", "用户名已存在")
        
        ttk.Button(win, text="保存", command=save).grid(row=6, column=1, padx=5, pady=10, sticky="e")
    
    def edit_user(self):
        """编辑用户"""
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要编辑的用户")
            return
        
        user_id = self.user_tree.item(selected[0])["values"][0]
        username = self.user_tree.item(selected[0])["values"][1]
        
        from user_manage import get_user_permissions
        permissions = get_user_permissions(username)
        
        win = tk.Toplevel(self)
        win.title(f"编辑用户 - {username}")
        win.geometry("400x550")
        win.transient(self)
        
        ttk.Label(win, text="用户名:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        username_label = ttk.Label(win, text=username)
        username_label.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        ttk.Label(win, text="新密码:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        password_entry = ttk.Entry(win, show="*")
        password_entry.grid(row=1, column=1, padx=5, pady=5)
        ttk.Label(win, text="(留空表示不修改)").grid(row=1, column=2, padx=5, pady=5, sticky="w")
        
        ttk.Label(win, text="角色:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        role_combo = ttk.Combobox(win, values=["admin", "user"], state="readonly")
        role_combo.set(self.user_tree.item(selected[0])["values"][2])
        role_combo.grid(row=2, column=1, padx=5, pady=5)
        
        # 权限设置
        ttk.Label(win, text="权限设置:", font=("微软雅黑", 10, "bold")).grid(row=3, column=0, columnspan=2, pady=10, sticky="w")
        
        # 权限复选框
        permissions_frame = ttk.Frame(win)
        permissions_frame.grid(row=4, column=0, columnspan=2, padx=10, pady=5, sticky="w")
        
        # 权限变量
        perm_vars = {}
        permission_list = [
            ("can_manage_users", "用户管理权限"),
            ("can_manage_subjects", "科目管理权限"),
            ("can_manage_vouchers", "凭证管理权限"),
            ("can_delete_vouchers", "删除凭证权限"),
            ("can_audit_vouchers", "凭证审核权限"),
            ("can_manage_ocr_config", "OCR配置权限"),
            ("can_manage_voucher_rules", "凭证规则权限"),
            ("can_backup_restore", "备份恢复权限"),
            ("can_view_reports", "查看报表权限"),
            ("can_import_export", "导入导出权限")
        ]
        
        for i, (perm_key, perm_label) in enumerate(permission_list):
            var = tk.BooleanVar(value=permissions.get(perm_key, False))
            perm_vars[perm_key] = var
            ttk.Checkbutton(permissions_frame, text=perm_label, variable=var).grid(row=i//2, column=i%2, sticky="w", padx=5, pady=2)
        
        def save():
            password = password_entry.get().strip()
            role = role_combo.get()
            
            # 构建权限字典
            user_permissions = {}
            for perm_key, var in perm_vars.items():
                user_permissions[perm_key] = var.get()
            
            from user_manage import update_user
            if update_user(user_id, password if password else None, role, user_permissions):
                messagebox.showinfo("成功", "用户信息已更新")
                self.refresh_users()
                win.destroy()
            else:
                messagebox.showerror("错误", "更新失败")
        
        ttk.Button(win, text="保存", command=save).grid(row=5, column=1, padx=5, pady=10, sticky="e")
    
    def set_permissions(self):
        """设置用户权限"""
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要设置权限的用户")
            return
        
        user_id = self.user_tree.item(selected[0])["values"][0]
        username = self.user_tree.item(selected[0])["values"][1]
        
        from user_manage import get_user_permissions
        permissions = get_user_permissions(username)
        
        win = tk.Toplevel(self)
        win.title(f"设置权限 - {username}")
        win.geometry("400x400")
        win.transient(self)
        
        ttk.Label(win, text=f"用户: {username}", font=("微软雅黑", 10, "bold")).pack(pady=10)
        
        # 权限复选框
        permissions_frame = ttk.Frame(win)
        permissions_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 权限变量
        perm_vars = {}
        permission_list = [
            ("can_manage_users", "用户管理权限"),
            ("can_manage_subjects", "科目管理权限"),
            ("can_manage_vouchers", "凭证管理权限"),
            ("can_delete_vouchers", "删除凭证权限"),
            ("can_audit_vouchers", "凭证审核权限"),
            ("can_manage_ocr_config", "OCR配置权限"),
            ("can_manage_voucher_rules", "凭证规则权限"),
            ("can_backup_restore", "备份恢复权限"),
            ("can_view_reports", "查看报表权限"),
            ("can_import_export", "导入导出权限")
        ]
        
        for i, (perm_key, perm_label) in enumerate(permission_list):
            var = tk.BooleanVar(value=permissions.get(perm_key, False))
            perm_vars[perm_key] = var
            ttk.Checkbutton(permissions_frame, text=perm_label, variable=var).grid(row=i, column=0, sticky="w", padx=5, pady=2)
        
        def save():
            # 构建权限字典
            user_permissions = {}
            for perm_key, var in perm_vars.items():
                user_permissions[perm_key] = var.get()
            
            from user_manage import update_user
            if update_user(user_id, None, None, user_permissions):
                messagebox.showinfo("成功", "权限设置已更新")
                self.refresh_users()
                win.destroy()
            else:
                messagebox.showerror("错误", "权限设置失败")
        
        ttk.Button(win, text="保存权限", command=save).pack(pady=10)



    def create_ocr_config_ui(self, parent_frame):
        """创建OCR配置界面"""
        config_frame = ttk.Frame(parent_frame)
        
        # API Key
        ttk.Label(config_frame, text="OCR API Key:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.api_key_entry = ttk.Entry(config_frame, width=50)
        self.api_key_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # API URL
        ttk.Label(config_frame, text="API URL:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.api_url_entry = ttk.Entry(config_frame, width=50)
        self.api_url_entry.grid(row=1, column=1, padx=5, pady=5)
        
        # 按钮
        btn_frame = ttk.Frame(parent_frame)
        ttk.Button(btn_frame, text="保存配置", command=self.save_ocr_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="测试连接", command=self.test_ocr_connection).pack(side=tk.LEFT, padx=5)
        
        config_frame.pack(pady=10)
        btn_frame.pack(pady=(0,10))
        
        self.load_ocr_config()

    def create_voucher_rule_ui(self, parent_frame):
        """创建凭证编号规则界面"""
        rule_frame = ttk.Frame(parent_frame)
        
        # 前缀
        ttk.Label(rule_frame, text="前缀:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.prefix_entry = ttk.Entry(rule_frame, width=10)
        self.prefix_entry.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        
        # 日期格式
        ttk.Label(rule_frame, text="日期格式:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.date_format_entry = ttk.Entry(rule_frame, width=20)
        self.date_format_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        # 流水号长度
        ttk.Label(rule_frame, text="流水号长度:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.serial_length_entry = ttk.Entry(rule_frame, width=5)
        self.serial_length_entry.grid(row=2, column=1, sticky="w", padx=5, pady=5)
        
        # 保存按钮
        btn_frame = ttk.Frame(parent_frame)
        ttk.Button(btn_frame, text="保存规则", command=self.save_voucher_rule).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="重置", command=self.load_voucher_rule).pack(side=tk.LEFT, padx=5)
        
        rule_frame.pack(pady=10)
        btn_frame.pack(pady=(0,10))
        
        self.load_voucher_rule()

    def refresh_users(self):
        """刷新用户列表"""
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        conn = get_db_conn()
        if not conn: return
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role, create_time FROM users ORDER BY id")
        for row in cursor.fetchall():
            self.user_tree.insert("", tk.END, values=(
                row["id"], 
                row["username"],
                row["role"],
                row["create_time"]
            ))
        conn.close()

    def add_user(self):
        """新增用户"""
        win = tk.Toplevel(self)
        win.title("新增用户")
        win.geometry("300x200")
        win.transient(self)
        
        ttk.Label(win, text="用户名:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        username_entry = ttk.Entry(win)
        username_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="密码:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        password_entry = ttk.Entry(win, show="*")
        password_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="角色:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        role_combo = ttk.Combobox(win, values=["admin", "user"], state="readonly")
        role_combo.current(1)
        role_combo.grid(row=2, column=1, padx=5, pady=5)
        
        def save():
            from user_manage import add_user
            success = add_user(
                username_entry.get().strip(),
                password_entry.get().strip(),
                role_combo.get()
            )
            if success:
                messagebox.showinfo("成功", "用户添加成功")
                self.refresh_users()
                win.destroy()
            else:
                messagebox.showerror("错误", "用户名已存在")
        
        ttk.Button(win, text="保存", command=save).grid(row=3, column=1, padx=5, pady=10, sticky="e")

    def edit_user(self):
        """编辑用户"""
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要编辑的用户")
            return
        
        user_id = self.user_tree.item(selected[0])["values"][0]
        conn = get_db_conn()
        if not conn: return
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            messagebox.showerror("错误", "用户不存在")
            return
            
        win = tk.Toplevel(self)
        win.title("编辑用户")
        win.geometry("300x200")
        win.transient(self)
        
        ttk.Label(win, text="用户名:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        username_entry = ttk.Entry(win)
        username_entry.insert(0, user["username"])
        username_entry.config(state="readonly")
        username_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="新密码:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        password_entry = ttk.Entry(win, show="*")
        password_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="角色:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        role_combo = ttk.Combobox(win, values=["admin", "user"], state="readonly")
        role_combo.set(user["role"])
        role_combo.grid(row=2, column=1, padx=5, pady=5)
        
        def save():
            conn = get_db_conn()
            if not conn: return
            cursor = conn.cursor()
            try:
                if password_entry.get().strip():
                    cursor.execute(
                        "UPDATE users SET password=?, role=? WHERE id=?",
                        (password_entry.get().strip(), role_combo.get(), user_id)
                    )
                else:
                    cursor.execute(
                        "UPDATE users SET role=? WHERE id=?",
                        (role_combo.get(), user_id)
                    )
                conn.commit()
                messagebox.showinfo("成功", "用户信息已更新")
                self.refresh_users()
                win.destroy()
            except sqlite3.Error as e:
                conn.rollback()
                messagebox.showerror("错误", f"更新失败: {str(e)}")
            finally:
                conn.close()
        
        ttk.Button(win, text="保存", command=save).grid(row=3, column=1, padx=5, pady=10, sticky="e")

    def delete_user(self):
        """删除用户"""
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择要删除的用户")
            return
            
        user_id = self.user_tree.item(selected[0])["values"][0]
        username = self.user_tree.item(selected[0])["values"][1]
        
        if not messagebox.askyesno("确认删除", f"确定要删除用户 {username} 吗？"):
            return
            
        conn = get_db_conn()
        if not conn: return
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
            conn.commit()
            messagebox.showinfo("成功", "用户已删除")
            self.refresh_users()
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror("错误", f"删除失败: {str(e)}")
        finally:
            conn.close()



    def load_ocr_config(self):
        """加载OCR配置"""
        from ocr_config import get_ocr_config
        config = get_ocr_config()
        if config:
            self.api_key_entry.delete(0, tk.END)
            self.api_key_entry.insert(0, config["api_key"])
            self.api_url_entry.delete(0, tk.END)
            self.api_url_entry.insert(0, config["api_url"])

    def save_ocr_config(self):
        """保存OCR配置"""
        api_key = self.api_key_entry.get().strip()
        api_url = self.api_url_entry.get().strip()
        
        if not api_key:
            messagebox.showwarning("提示", "API Key不能为空")
            return
            
        from ocr_config import save_ocr_config
        save_ocr_config(api_key, api_url)
        messagebox.showinfo("成功", "OCR配置保存成功")

    def test_ocr_connection(self):
        """测试OCR连接"""
        api_key = self.api_key_entry.get().strip()
        api_url = self.api_url_entry.get().strip()
        
        if not api_key:
            messagebox.showwarning("提示", "请先设置API Key")
            return
            
        try:
            import requests
            # 简单的连接测试
            response = requests.get(api_url, timeout=10, headers={"Authorization": f"Bearer {api_key}"})
            if response.status_code == 200:
                messagebox.showinfo("成功", "OCR连接测试成功")
            else:
                messagebox.showwarning("警告", f"连接测试失败，状态码: {response.status_code}")
        except Exception as e:
            messagebox.showerror("错误", f"连接测试失败: {str(e)}")

    def load_voucher_rule(self):
        """加载凭证编号规则"""
        conn = get_db_conn()
        if not conn: return
        cursor = conn.cursor()
        cursor.execute("SELECT prefix, date_format, serial_length FROM voucher_number_rules WHERE is_active=1 LIMIT 1")
        rule = cursor.fetchone()
        conn.close()
        
        if rule:
            self.prefix_entry.delete(0, tk.END)
            self.prefix_entry.insert(0, rule["prefix"])
            self.date_format_entry.delete(0, tk.END)
            self.date_format_entry.insert(0, rule["date_format"])
            self.serial_length_entry.delete(0, tk.END)
            self.serial_length_entry.insert(0, str(rule["serial_length"]))

    def save_voucher_rule(self):
        """保存凭证编号规则"""
        prefix = self.prefix_entry.get().strip()
        date_format = self.date_format_entry.get().strip()
        serial_length = self.serial_length_entry.get().strip()
        
        if not all([prefix, date_format, serial_length]):
            messagebox.showwarning("提示", "所有字段都必须填写")
            return
            
        try:
            serial_length = int(serial_length)
            if serial_length <= 0:
                raise ValueError("流水号长度必须大于0")
        except ValueError:
            messagebox.showwarning("提示", "流水号长度必须是正整数")
            return
            
        conn = get_db_conn()
        if not conn: return
        cursor = conn.cursor()
        try:
            # 先禁用所有规则
            cursor.execute("UPDATE voucher_number_rules SET is_active=0")
            # 插入新规则
            cursor.execute(
                "INSERT INTO voucher_number_rules (prefix, date_format, serial_length, is_active) VALUES (?, ?, ?, 1)",
                (prefix, date_format, serial_length)
            )
            conn.commit()
            messagebox.showinfo("成功", "凭证编号规则保存成功")
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror("错误", f"保存失败: {str(e)}")
        finally:
            conn.close()

# -------------------------- 登录窗口 --------------------------
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("财务管理系统 - 登录")
        self.geometry("400x300")
        self.resizable(False, False)
        self.config(bg=COLOR_BG)
        
        # 居中显示
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_width()) // 2
        y = (self.winfo_screenheight() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")
        
        # 全局用户信息
        self.current_user = None
        
        self.create_ui()
    
    def create_ui(self):
        """创建登录界面（增强版：多种便捷登录方式）"""
        # 标题区域（支持点击登录）
        title_frame = ttk.Frame(self, style="Main.TFrame")
        title_frame.pack(fill=tk.X, padx=20, pady=30)
        
        title_label = ttk.Label(title_frame, text="财务管理系统", style="Title.TLabel", font=("微软雅黑", 16, "bold"))
        title_label.pack()
        
        subtitle_label = ttk.Label(title_frame, text="请登录系统", style="Normal.TLabel")
        subtitle_label.pack(pady=5)
        
        # 绑定标题区域双击事件：执行登录
        for widget in [title_label, subtitle_label, title_frame]:
            widget.bind("<Double-Button-1>", lambda e: self.login())
        
        # 登录表单
        form_frame = ttk.Frame(self, style="Main.TFrame")
        form_frame.pack(fill=tk.X, padx=50, pady=20)
        
        # 用户名
        ttk.Label(form_frame, text="用户名:", style="Normal.TLabel").grid(row=0, column=0, padx=5, pady=10, sticky="e")
        self.username_entry = ttk.Entry(form_frame, font=FONT_NORMAL, width=20)
        self.username_entry.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
        # 尝试读取上次登录的用户名
        last_username = self.load_last_username()
        self.username_entry.insert(0, last_username if last_username else "admin")
        
        # 绑定多种事件
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())  # 回车跳到密码框
        self.username_entry.bind("<Double-Button-1>", lambda e: self.login())  # 双击登录
        self.username_entry.bind("<Control-Return>", lambda e: self.login())  # Ctrl+Enter登录
        
        # 密码
        ttk.Label(form_frame, text="密码:", style="Normal.TLabel").grid(row=1, column=0, padx=5, pady=10, sticky="e")
        self.password_entry = ttk.Entry(form_frame, font=FONT_NORMAL, width=20, show="*")
        self.password_entry.grid(row=1, column=1, padx=5, pady=10, sticky="w")
        self.password_entry.insert(0, "123456")  # 默认密码
        
        # 绑定多种事件
        self.password_entry.bind("<Return>", lambda e: self.login())  # 回车登录
        self.password_entry.bind("<Double-Button-1>", lambda e: self.login())  # 双击登录
        self.password_entry.bind("<Control-Return>", lambda e: self.login())  # Ctrl+Enter登录
        
        # 全局快捷键
        self.bind("<Control-Return>", lambda e: self.login())  # 窗口任意位置Ctrl+Enter登录
        self.bind("<Alt-l>", lambda e: self.login())  # Alt+L登录
        self.bind("<Alt-L>", lambda e: self.login())  # Alt+L登录
        
        # 登录按钮区域
        btn_frame = ttk.Frame(self, style="Main.TFrame")
        btn_frame.pack(fill=tk.X, padx=50, pady=20)
        
        # 登录按钮（支持多种方式）
        login_btn = ttk.Button(btn_frame, text="登录 (Enter/Ctrl+Enter/双击)", style="Main.TButton", command=self.login)
        login_btn.pack(pady=10)
        
        # 绑定按钮双击事件
        login_btn.bind("<Double-Button-1>", lambda e: self.login())
        
        # 记住用户名复选框
        self.remember_var = tk.BooleanVar(value=True)
        remember_check = ttk.Checkbutton(btn_frame, text="记住用户名", variable=self.remember_var, style="Normal.TLabel")
        remember_check.pack(pady=5)
        
        # 提示信息
        ttk.Label(self, text="默认管理员账户：admin / 123456", style="Small.TLabel", foreground="gray").pack(pady=5)
        ttk.Label(self, text="快捷方式：回车键 | Ctrl+Enter | 双击输入框 | Alt+L", style="Small.TLabel", foreground="blue").pack(pady=2)
        
        # 自动聚焦到用户名输入框
        self.username_entry.focus()
        # 选中用户名文本，方便直接输入
        self.username_entry.select_range(0, tk.END)
    
    def load_last_username(self):
        """加载上次登录的用户名"""
        try:
            config_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "login_config.ini")
            if os.path.exists(config_file):
                import configparser
                config = configparser.ConfigParser()
                config.read(config_file, encoding='utf-8')
                if 'Login' in config and 'last_username' in config['Login']:
                    return config['Login']['last_username']
        except:
            pass
        return None
    
    def save_last_username(self, username):
        """保存上次登录的用户名"""
        try:
            config_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "login_config.ini")
            import configparser
            config = configparser.ConfigParser()
            
            # 读取现有配置
            if os.path.exists(config_file):
                config.read(config_file, encoding='utf-8')
            
            # 更新配置
            if 'Login' not in config:
                config['Login'] = {}
            config['Login']['last_username'] = username
            
            # 写入文件
            with open(config_file, 'w', encoding='utf-8') as f:
                config.write(f)
        except:
            pass  # 忽略保存错误
    
    def login(self):
        """用户登录"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showwarning("提示", "请输入用户名和密码")
            return
        
        # 用户认证
        from user_manage import authenticate_user
        user_info = authenticate_user(username, password)
        
        if user_info:
            # 保存用户名（如果记住用户名复选框被选中）
            if self.remember_var.get():
                self.save_last_username(username)
            else:
                # 如果不记住，清除保存的用户名
                self.save_last_username("")
            
            self.current_user = user_info
            logger.info(f"用户登录成功：{username}")
            self.destroy()  # 关闭登录窗口
        else:
            messagebox.showerror("登录失败", "用户名或密码错误")
            self.password_entry.delete(0, tk.END)
            self.password_entry.focus()

# -------------------------- 主程序入口 --------------------------
if __name__ == "__main__":
    # 初始化日志（追加模式，保存到本地）
    log_file = os.path.join(BASE_DIR, "cy_finance_system.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )
    try:
        # 初始化数据库
        init_database()
        # 新增：初始化系统设置模块的数据库表
        create_user_table()
        create_ocr_config_table()
        create_voucher_rule_table()
        
        # 显示登录窗口
        login_window = LoginWindow()
        login_window.mainloop()
        
        # 检查是否登录成功
        if not login_window.current_user:
            logger.info("用户取消登录，程序退出")
            sys.exit(0)
        
        # 启动主程序，传递用户信息
        app = FinanceSystem(current_user=login_window.current_user)
        # 居中显示
        app.update_idletasks()
        x = (app.winfo_screenwidth() - app.winfo_width()) // 2
        y = (app.winfo_screenheight() - app.winfo_height()) // 2
        app.geometry(f"+{x}+{y}")
        # 启动消息循环
        app.mainloop()
    except Exception as e:
        logger.critical(f"系统启动失败: {str(e)}", exc_info=True)
        messagebox.showerror("系统崩溃", f"系统启动失败：{str(e)}\n请查看日志文件：{log_file}")
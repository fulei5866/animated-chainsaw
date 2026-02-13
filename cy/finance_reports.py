import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
try:
    from tkcalendar import DateEntry
    HAVE_TKCAL = True
except Exception:
    DateEntry = None
    HAVE_TKCAL = False
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from decimal import Decimal, InvalidOperation

# 财务科目分类配置（贴合企业会计制度）
SUBJECT_CLASS = {
    # 资产类：1开头，分流动/非流动
    "asset_current": ["1001", "1002", "1012", "1121", "1122", "1123", "1221", "1231"],  # 库存现金、银行存款、其他货币资金等
    "asset_noncurrent": ["1401", "1501", "1511", "1601", "1602", "1603", "1701"],  # 长期股权投资、固定资产、无形资产等
    # 负债类：2开头，分流动/非流动
    "liab_current": ["2001", "2201", "2202", "2211", "2221", "2231", "2241"],  # 短期借款、应付票据、应付账款、应付职工薪酬等
    "liab_noncurrent": ["2501", "2502", "2701"],  # 长期借款、应付债券、长期应付款等
    # 所有者权益类：3开头
    "equity": ["3001", "3002", "4001", "4101", "4103", "4104"],  # 实收资本、资本公积、本年利润、利润分配等
    # 成本类：5开头（利润表用）
    "cost": ["5001", "5101", "5201"],  # 生产成本、制造费用、劳务成本等
    # 损益类：6开头（利润表用）
    "income": ["6001", "6051", "6101", "6111"],  # 主营业务收入、其他业务收入、公允价值变动损益、投资收益
    "expense": ["6401", "6402", "6403", "6601", "6602", "6603", "6701", "6711"]  # 主营业务成本、其他业务成本、税金及附加、三大期间费用等
}
# 货币资金科目（现金流量表核心）
MONETARY_FUNDS = ["1001", "1002", "1012"]
# 财务指标参考值
INDEX_REFER = {
    "debt_ratio": (0, 70),    # 资产负债率合理区间0-70%
    "current_ratio": (2, float("inf")),  # 流动比率合理≥2
    "quick_ratio": (1, float("inf")),    # 速动比率合理≥1
    "roa": (0, float("inf")),            # 资产收益率≥0
    "sales_margin": (0, float("inf"))    # 销售净利率≥0
}

class FinanceReportSystem:
    def __init__(self, parent):
        """初始化财务报表系统-升级款"""
        self.parent = parent
        self.parent.title("财务三大报表系统【标准版】")
        self.parent.geometry("1200x800")
        self.parent.resizable(True, True)
        
        # 数据库路径
        self.db_path = "cy_finance.db"
        # 存储当前报表数据（用于导出）
        self.current_reports = {
            "balance_sheet": {"title": "资产负债表", "headers": [], "data": []},
            "income_statement": {"title": "利润表", "headers": [], "data": []},
            "cash_flow": {"title": "现金流量表", "headers": [], "data": []},
            "analysis": {"title": "财务分析报告", "headers": [], "data": []}
        }
        
        # 初始化UI
        self.setup_ui()

    def setup_ui(self):
        """设置专业报表界面：控制面板+多标签表格+状态条"""
        # 主容器
        main_frame = ttk.Frame(self.parent, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 1. 控制面板（日期+功能按钮）
        control_frame = ttk.LabelFrame(main_frame, text="操作面板", padding="10")
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 日期选择
        ttk.Label(control_frame, text="报表期间：").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        if HAVE_TKCAL:
            self.start_date = DateEntry(control_frame, width=15, date_pattern='yyyy-mm-dd')
            self.start_date.grid(row=0, column=1, padx=5, pady=5)
            try:
                self.start_date.set_date("2025-01-01")
            except Exception:
                pass
        else:
            self.start_date = ttk.Entry(control_frame, width=15)
            self.start_date.grid(row=0, column=1, padx=5, pady=5)
            self.start_date.insert(0, "2025-01-01")
        
        ttk.Label(control_frame, text="至").grid(row=0, column=2, padx=5, pady=5)
        if HAVE_TKCAL:
            self.end_date = DateEntry(control_frame, width=15, date_pattern='yyyy-mm-dd')
            self.end_date.grid(row=0, column=3, padx=5, pady=5)
            try:
                self.end_date.set_date(datetime.now().strftime("%Y-%m-%d"))
            except Exception:
                pass
        else:
            self.end_date = ttk.Entry(control_frame, width=15)
            self.end_date.grid(row=0, column=3, padx=5, pady=5)
            self.end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        if not HAVE_TKCAL:
            # 若未安装 tkcalendar，则提示用户并提供安装说明按钮
            def _show_calendar_install_msg():
                message = "未检测到 tkcalendar 库，无法使用日历控件。\n\n请在命令行运行：\n  pip install tkcalendar\n然后重启程序以启用日历选择。"
                messagebox.showinfo("安装提示", message)
            ttk.Button(control_frame, text="安装日历控件", command=_show_calendar_install_msg, width=12).grid(row=0, column=8, padx=5)
        
        # 报表生成按钮
        btn_frame = ttk.Frame(control_frame)
        btn_frame.grid(row=0, column=4, padx=10, pady=5)
        ttk.Button(btn_frame, text="资产负债表", command=self.generate_balance_sheet_ui, width=12).grid(row=0, column=0, padx=2)
        ttk.Button(btn_frame, text="利润表", command=self.generate_income_statement_ui, width=12).grid(row=0, column=1, padx=2)
        ttk.Button(btn_frame, text="现金流量表", command=self.generate_cash_flow_statement_ui, width=12).grid(row=0, column=2, padx=2)
        ttk.Button(btn_frame, text="生成全部", command=self.generate_all_reports, width=12).grid(row=0, column=3, padx=2)
        
        # 分析+导出按钮
        ttk.Button(control_frame, text="财务分析", command=self.analyze_reports, width=10).grid(row=0, column=5, padx=5)
        ttk.Button(control_frame, text="导出Excel", command=self.export_excel, width=10).grid(row=0, column=6, padx=5)
        ttk.Button(control_frame, text="导出TXT", command=self.export_txt, width=10).grid(row=0, column=7, padx=5)

        # 2. 报表显示区域（Notebook多标签+Treeview表格）
        self.report_nb = ttk.Notebook(main_frame)
        self.report_nb.pack(fill=tk.BOTH, expand=True)
        
        # 初始化三大报表+分析的标签页和表格
        self.tree_balance = self._init_balance_tab("资产负债表")
        self.tree_income = self._init_treeview_tab("利润表")
        self.tree_cash = self._init_treeview_tab("现金流量表")
        self.tree_analysis = self._init_treeview_tab("财务分析")

        # 3. 状态条
        self.status_var = tk.StringVar(value="就绪 - 请选择报表期间并生成报表")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, pady=(10, 0))

    def _set_status(self, msg):
        """更新状态条信息"""
        if hasattr(self, 'status_var'):
            try:
                self.status_var.set(f"{datetime.now().strftime('%H:%M:%S')} - {msg}")
                self.parent.update_idletasks()
            except Exception:
                pass

    def _init_balance_tab(self, tab_name):
        """初始化资产负债表标签页，使用单个 Treeview 在同一行展示资产（左）与负债/权益（右）"""
        tab = ttk.Frame(self.report_nb, padding="30")
        self.report_nb.add(tab, text=tab_name)
        container = tk.Frame(tab, borderwidth=3, relief="groove")
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        tree = ttk.Treeview(container, show="headings", selectmode="none")
        vbar = ttk.Scrollbar(container, orient=tk.VERTICAL, command=tree.yview)
        hbar = ttk.Scrollbar(container, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)

        # 样式统一
        style = ttk.Style()
        style.configure("Treeview", rowheight=30, font=("微软雅黑", 10))
        style.configure("Treeview.Heading", font=("微软雅黑", 11, "bold"))
        tree.tag_configure("oddrow", background="#f8f8f8")
        tree.tag_configure("evenrow", background="white")
        tree.tag_configure("total", foreground="red", font=("微软雅黑", 10, "bold"))
        return tree

    def _add_tree_header(self, tree, headers, widths=None):
        """设置 Treeview 表头与列宽（headers 为列表）"""
        if widths is None:
            widths = [100] * len(headers)
        tree.configure(columns=headers)
        for i, h in enumerate(headers):
            tree.heading(h, text=h)
            tree.column(h, width=widths[i] if i < len(widths) else 100, anchor=tk.W)

    def _init_treeview_tab(self, tab_name):
        """初始化单个标签页+Treeview表格，返回表格对象"""
        tab = ttk.Frame(self.report_nb, padding="30")
        self.report_nb.add(tab, text=tab_name)
        container = tk.Frame(tab, borderwidth=3, relief="groove")
        container.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
        tree = ttk.Treeview(container, show="headings", selectmode="none")
        vbar = ttk.Scrollbar(container, orient=tk.VERTICAL, command=tree.yview)
        hbar = ttk.Scrollbar(container, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        style = ttk.Style()
        style.configure("Treeview", rowheight=35, font=("微软雅黑", 10))
        style.configure("Treeview.Heading", font=("微软雅黑", 11, "bold"))
        tree.tag_configure("oddrow", background="#f8f8f8")
        tree.tag_configure("evenrow", background="white")
        return tree

    def _clear_tree(self, tree_or_trees):
        """清空单个或多个 Treeview 的所有行"""
        if isinstance(tree_or_trees, (list, tuple)):
            trees = tree_or_trees
        else:
            trees = [tree_or_trees]
        for t in trees:
            try:
                for item in t.get_children():
                    t.delete(item)
            except Exception:
                pass

    def _validate_dates(self):
        """验证并返回(start_date, end_date)字符串，失败返回 (None, None)"""
        try:
            if HAVE_TKCAL and hasattr(self.start_date, 'get_date'):
                s = self.start_date.get_date().strftime('%Y-%m-%d')
            else:
                s = self.start_date.get().strip()
            if HAVE_TKCAL and hasattr(self.end_date, 'get_date'):
                e = self.end_date.get_date().strftime('%Y-%m-%d')
            else:
                e = self.end_date.get().strip()
            sd = datetime.strptime(s, '%Y-%m-%d')
            ed = datetime.strptime(e, '%Y-%m-%d')
            if sd > ed:
                messagebox.showwarning('日期错误', '开始日期不能晚于结束日期')
                return None, None
            return s, e
        except Exception:
            messagebox.showwarning('日期格式错误', '请输入格式为 YYYY-MM-DD 的日期，或使用日历选择')
            return None, None

    def _get_db_conn(self):
        """返回 SQLite 数据库连接（封装）"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception as e:
            try:
                self._set_status(f"数据库连接失败：{e}")
            except Exception:
                pass
            try:
                messagebox.showerror("错误", f"数据库连接失败：{e}")
            except Exception:
                pass
            return None

    def _calc_category_sum(self, subj_map, codes):
        """返回给定科目代码列表中存在的科目条目列表与其期末余额之和
        subj_map: dict keyed by subject_code -> subject info
        codes: iterable of subject_code strings
        返回 (items_list, final_sum)
        """
        items = []
        total = 0.0
        for c in codes:
            if c in subj_map:
                items.append(subj_map[c])
                try:
                    total += float(subj_map[c].get('final_bal', 0.0) or 0.0)
                except Exception:
                    pass
        return items, round(total, 2)

    @staticmethod
    def _get_subject_balance(cursor, start_date, end_date):
        """根据日期范围返回科目余额映射（供测试/复用），返回 dict keyed by subject_code"""
        try:
            cursor.execute("""
            WITH subject_init AS (
                SELECT d.subject_code, COALESCE(SUM(d.debit),0) - COALESCE(SUM(d.credit),0) AS init_balance
                FROM voucher_detail d
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE m.voucher_date < ? AND m.status=1
                GROUP BY d.subject_code
            ),
            subject_curr AS (
                SELECT d.subject_code, COALESCE(SUM(d.debit),0) AS curr_debit, COALESCE(SUM(d.credit),0) AS curr_credit
                FROM voucher_detail d
                LEFT JOIN voucher_main m ON d.voucher_no = m.voucher_no
                WHERE m.voucher_date BETWEEN ? AND ? AND m.status=1
                GROUP BY d.subject_code
            )
            SELECT s.subject_code, s.subject_name, COALESCE(i.init_balance,0) AS init_balance,
                   COALESCE(c.curr_debit,0) AS curr_debit, COALESCE(c.curr_credit,0) AS curr_credit,
                   COALESCE(i.init_balance,0) + COALESCE(c.curr_debit,0) - COALESCE(c.curr_credit,0) AS end_balance,
                   s.subject_type AS direction
            FROM base_subject s
            LEFT JOIN subject_init i ON s.subject_code = i.subject_code
            LEFT JOIN subject_curr c ON s.subject_code = c.subject_code
            WHERE s.is_enable=1
            ORDER BY s.subject_code
            """, (start_date, start_date, end_date))
            rows = cursor.fetchall()
            res = {}
            for row in rows:
                end_balance = float(row["end_balance"])
                # 保留符号的期末余额（便于按会计科目方向计算本期/本年累计）
                res[row["subject_code"]] = {
                    "code": row["subject_code"],
                    "name": row["subject_name"],
                    "init_bal": round(float(row["init_balance"]), 2),
                    "curr_debit": round(float(row["curr_debit"]), 2),
                    "curr_credit": round(float(row["curr_credit"]), 2),
                    "final_bal": round(end_balance, 2),
                    "direction": row["direction"]
                }
            return res
        except Exception:
            return {}

    def _format_amount(self, value):
        """格式化金额，当值为0.00时返回空字符串"""
        if isinstance(value, (int, float)):
            # 使用abs和round处理浮点数精度问题
            if abs(round(value, 2)) < 0.01:
                return ""
            else:
                return f"{value:,.2f}"
        else:
            # 如果不是数字，原样返回
            return str(value) if value is not None else ""
    
    def _add_tree_row(self, tree, values, is_total=False):
        """添加表格行，合计行标红加粗，普通行隔行变色"""
        # 获取当前行数计算奇偶
        row_count = len(tree.get_children())
        tags = ("evenrow",) if row_count % 2 == 0 else ("oddrow",)
        
        # 格式化金额值（隐藏0.00）
        formatted_values = []
        for val in values:
            if isinstance(val, (int, float)):
                formatted_values.append(self._format_amount(val))
            else:
                formatted_values.append(val)
        
        # 插入新行  
        item = tree.insert("", tk.END, values=formatted_values, tags=tags)
        
        # 特别处理合计行
        if is_total:
            tree.item(item, tags=tags + ("total",))
            tree.tag_configure("total", foreground="red", font=("微软雅黑", 10, "bold"))

    # ---------------------- 资产负债表核心方法 ----------------------
    def generate_balance_sheet(self, start_date, end_date):
        """生成标准资产负债表（期初+期末，分类小计，恒等式校验）"""
        conn = self._get_db_conn()
        if not conn:
            return False
        self._set_status("正在生成资产负债表...")
        # 清空表格和缓存（单一合并表格）
        self._clear_tree(self.tree_balance)
        self.current_reports["balance_sheet"]["data"] = []
        headers = ["资产编码", "资产名称", "资产期初", "资产期末", "负债/权益编码", "负债/权益名称", "期初余额", "期末余额"]
        self._add_tree_header(self.tree_balance, headers, [100, 220, 100, 100, 100, 220, 100, 100])
        try:
            cursor = conn.cursor()
            # 获取所有科目余额
            subj_data = self._get_subject_balance(cursor, start_date, end_date)
            if not subj_data:
                messagebox.showwarning("数据提示", "未查询到科目余额数据，无法生成资产负债表")
                return False

            # 构建左右两侧的行列表（左：资产，右：负债及权益），每项为 (values8, is_total)
            asset_lines = []
            # 流动资产
            curr_asset_items, curr_asset_sum = self._calc_category_sum(subj_data, SUBJECT_CLASS["asset_current"])
            asset_lines.append((["", "一、流动资产", "", "", "", "", "", ""], False))
            for code in SUBJECT_CLASS["asset_current"]:
                if code in subj_data:
                    asset_lines.append(([code, subj_data[code]["name"], subj_data[code]["init_bal"], subj_data[code]["final_bal"], "", "", "", ""], False))
            asset_lines.append((["", "流动资产合计", round(sum([s["init_bal"] for s in curr_asset_items]),2), curr_asset_sum, "", "", "", ""], True))

            # 非流动资产
            noncurr_asset_items, noncurr_asset_sum = self._calc_category_sum(subj_data, SUBJECT_CLASS["asset_noncurrent"])
            asset_lines.append((["", "二、非流动资产", "", "", "", "", "", ""], False))
            for code in SUBJECT_CLASS["asset_noncurrent"]:
                if code in subj_data:
                    asset_lines.append(([code, subj_data[code]["name"], subj_data[code]["init_bal"], subj_data[code]["final_bal"], "", "", "", ""], False))
            asset_lines.append((["", "非流动资产合计", round(sum([s["init_bal"] for s in noncurr_asset_items]),2), noncurr_asset_sum, "", "", "", ""], True))

            # 资产总计
            total_asset_init = round(sum([s["init_bal"] for s in curr_asset_items + noncurr_asset_items]), 2)
            total_asset_final = round(curr_asset_sum + noncurr_asset_sum, 2)
            asset_lines.append((["", "资产总计", total_asset_init, total_asset_final, "", "", "", ""], True))

            # 负债及权益部分
            liab_lines = []
            # 流动负债
            curr_liab_items, curr_liab_sum = self._calc_category_sum(subj_data, SUBJECT_CLASS["liab_current"])
            liab_lines.append((["", "三、流动负债", "", "", "", "", "", ""], False))
            for code in SUBJECT_CLASS["liab_current"]:
                if code in subj_data:
                    liab_lines.append((["", "", "", "", code, subj_data[code]["name"], subj_data[code]["init_bal"], subj_data[code]["final_bal"]], False))
            liab_lines.append((["", "", "", "", "", "流动负债合计", round(sum([s["init_bal"] for s in curr_liab_items]),2), curr_liab_sum], True))

            # 非流动负债
            noncurr_liab_items, noncurr_liab_sum = self._calc_category_sum(subj_data, SUBJECT_CLASS["liab_noncurrent"])
            liab_lines.append((["", "四、非流动负债", "", "", "", "", "", ""], False))
            for code in SUBJECT_CLASS["liab_noncurrent"]:
                if code in subj_data:
                    liab_lines.append((["", "", "", "", code, subj_data[code]["name"], subj_data[code]["init_bal"], subj_data[code]["final_bal"]], False))
            liab_lines.append((["", "", "", "", "", "非流动负债合计", round(sum([s["init_bal"] for s in noncurr_liab_items]),2), noncurr_liab_sum], True))

            total_liab_init = round(sum([s["init_bal"] for s in curr_liab_items + noncurr_liab_items]),2)
            total_liab_final = round(curr_liab_sum + noncurr_liab_sum, 2)
            liab_lines.append((["", "", "", "", "", "负债总计", total_liab_init, total_liab_final], True))

            # 所有者权益：自动汇总所有以3开头的科目，分明细显示，未分配利润=未分配利润+本年利润
            equity_codes = [code for code in subj_data if code.startswith("3")]
            equity_items = [subj_data[code] for code in equity_codes]
            equity_sum = round(sum([s["final_bal"] for s in equity_items]), 2)
            liab_lines.append((["", "", "", "", "", "五、所有者权益", "", ""], False))
            for code in sorted(equity_codes):
                # 未分配利润特殊处理：显示为未分配利润+本年利润
                if code == "4104":
                    val = subj_data["4104"]["final_bal"]
                    if "4103" in subj_data:
                        val += subj_data["4103"]["final_bal"]
                    liab_lines.append((["", "", "", "", code, "未分配利润(含本年利润)", subj_data["4104"]["init_bal"], val], False))
                else:
                    liab_lines.append((["", "", "", "", code, subj_data[code]["name"], subj_data[code]["init_bal"], subj_data[code]["final_bal"]], False))
            liab_lines.append((["", "", "", "", "", "所有者权益合计", round(sum([s["init_bal"] for s in equity_items]),2), equity_sum], True))

            # 负债及所有者权益总计
            total_liab_equity_init = round(total_liab_init + sum([s["init_bal"] for s in equity_items]),2)
            total_liab_equity_final = round(total_liab_final + equity_sum, 2)
            liab_lines.append((["", "", "", "", "", "负债及所有者权益总計", total_liab_equity_init, total_liab_equity_final], True))

            # 将左右两侧行合并入单个 Treeview，每行并列展示
            max_rows = max(len(asset_lines), len(liab_lines))
            for i in range(max_rows):
                left_vals, left_total = asset_lines[i] if i < len(asset_lines) else (["", "", "", "", "", "", "", ""], False)
                right_vals, right_total = liab_lines[i] if i < len(liab_lines) else (["", "", "", "", "", "", "", ""], False)
                # combined: use left indices 0-3 and right indices 4-7
                combined = [left_vals[0], left_vals[1], left_vals[2], left_vals[3], right_vals[4], right_vals[5], right_vals[6], right_vals[7]]
                is_total = left_total or right_total
                self._add_tree_row(self.tree_balance, combined, is_total=is_total)
                self.current_reports["balance_sheet"]["data"].append(combined)

            # 4. 恒等式校验
            self.current_reports["balance_sheet"]["headers"] = headers
            check_init = abs(total_asset_init - total_liab_equity_init) < 0.01
            check_final = abs(total_asset_final - total_liab_equity_final) < 0.01
            if check_init and check_final:
                self._set_status("资产负债表生成成功，恒等式校验通过")
                messagebox.showinfo("成功", "资产负债表生成完成！\n✅ 期初+期末恒等式均校验通过")
            else:
                self._set_status("资产负债表生成完成，恒等式校验不通过（请检查凭证数据）")
                messagebox.showwarning("校验提示", "资产负债表生成完成！\n⚠️ 恒等式校验不通过\n请检查凭证录入是否正确（借贷不平/科目分类错误）")
            return True
        except Exception as e:
            self._set_status(f"资产负债表生成失败：{str(e)}")
            messagebox.showerror("错误", f"生成资产负债表失败：{str(e)}")
            return False
        finally:
            conn.close()

    # ---------------------- 利润表核心方法 ----------------------
    def generate_income_statement(self, start_date, end_date):
        """生成标准利润表（按利润形成步骤，本期金额）"""
        conn = self._get_db_conn()
        if not conn:
            return False
        self._set_status("正在生成利润表...")
        # 清空表格和缓存
        self._clear_tree(self.tree_income)
        self.current_reports["income_statement"]["data"] = []
        try:
            cursor = conn.cursor()
            subj_data = self._get_subject_balance(cursor, start_date, end_date)
            if not subj_data:
                messagebox.showwarning("数据提示", "未查询到科目余额数据，无法生成利润表")
                return False

            # 换为『本期金额』与『本年累计』两列，按会计方向（借/贷）严格计算
            headers = ["项目", "本期金额", "本年累计"]
            # 调整列宽以容纳两列数值
            self._add_tree_header(self.tree_income, headers, [180, 100, 100])

            # 辅助函数：按科目类型计算本期和本年累计
            def period_amount(code):
                it = subj_data.get(code)
                if not it:
                    return 0.0
                # 收入类以贷方为增加（本期=贷方-借方）
                if code in SUBJECT_CLASS.get("income", []):
                    return round(it["curr_credit"] - it["curr_debit"], 2)
                # 成本/费用类以借方为增加（本期=借方-贷方）
                if code in SUBJECT_CLASS.get("cost", []) or code in SUBJECT_CLASS.get("expense", []):
                    return round(it["curr_debit"] - it["curr_credit"], 2)
                # 默认按贷减借（适用于多数损益类科目）
                return round(it["curr_credit"] - it["curr_debit"], 2)

            def ytd_amount(code):
                it = subj_data.get(code)
                if not it:
                    return 0.0
                # 本年累计 = 期初累计（按方向带符号） + 本期发生额
                if code in SUBJECT_CLASS.get("income", []):
                    return round((-it["init_bal"]) + (it["curr_credit"] - it["curr_debit"]), 2)
                if code in SUBJECT_CLASS.get("cost", []) or code in SUBJECT_CLASS.get("expense", []):
                    return round(it["init_bal"] + (it["curr_debit"] - it["curr_credit"]), 2)
                return round((-it["init_bal"]) + (it["curr_credit"] - it["curr_debit"]), 2)

            # 1. 营业收入
            income_period = round(sum(period_amount(code) for code in SUBJECT_CLASS.get("income", []) if code in subj_data), 2)
            income_ytd = round(sum(ytd_amount(code) for code in SUBJECT_CLASS.get("income", []) if code in subj_data), 2)
            self._add_tree_row(self.tree_income, ["一、营业收入", income_period, income_ytd])
            self.current_reports["income_statement"]["data"].append(["一、营业收入", income_period, income_ytd])

            # 2. 营业成本
            cost_codes = SUBJECT_CLASS.get("cost", []) + ["6401", "6402"]
            cost_period = round(sum(period_amount(code) for code in cost_codes if code in subj_data), 2)
            cost_ytd = round(sum(ytd_amount(code) for code in cost_codes if code in subj_data), 2)
            self._add_tree_row(self.tree_income, ["减：营业成本", cost_period, cost_ytd])
            self.current_reports["income_statement"]["data"].append(["减：营业成本", cost_period, cost_ytd])

            # 3. 税金及附加（6403）
            tax_period = period_amount("6403")
            tax_ytd = ytd_amount("6403")
            self._add_tree_row(self.tree_income, ["    税金及附加", tax_period, tax_ytd])
            self.current_reports["income_statement"]["data"].append(["    税金及附加", tax_period, tax_ytd])

            # 4. 期间费用（销售6601+管理6602及其所有二级+财务6603及其所有二级）
            # 销售费用：仅6601
            sale_period = period_amount("6601"); sale_ytd = ytd_amount("6601")
            # 管理费用：所有以6602开头的科目
            admin_codes = [code for code in subj_data if code.startswith("6602")]
            admin_period = round(sum(period_amount(code) for code in admin_codes), 2)
            admin_ytd = round(sum(ytd_amount(code) for code in admin_codes), 2)
            # 财务费用：所有以6603开头的科目
            fin_codes = [code for code in subj_data if code.startswith("6603")]
            fin_period = round(sum(period_amount(code) for code in fin_codes), 2)
            fin_ytd = round(sum(ytd_amount(code) for code in fin_codes), 2)
            total_fee_period = round(sale_period + admin_period + fin_period, 2)
            total_fee_ytd = round(sale_ytd + admin_ytd + fin_ytd, 2)
            self._add_tree_row(self.tree_income, ["    销售费用", sale_period, sale_ytd])
            self._add_tree_row(self.tree_income, ["    管理费用", admin_period, admin_ytd])
            self._add_tree_row(self.tree_income, ["    财务费用", fin_period, fin_ytd])
            self.current_reports["income_statement"]["data"].extend([
                ["    销售费用", sale_period, sale_ytd],
                ["    管理费用", admin_period, admin_ytd],
                ["    财务费用", fin_period, fin_ytd]
            ])

            # 5. 营业利润（本期/本年累计）
            operating_profit_period = round(income_period - cost_period - tax_period - total_fee_period, 2)
            operating_profit_ytd = round(income_ytd - cost_ytd - tax_ytd - total_fee_ytd, 2)
            self._add_tree_row(self.tree_income, ["二、营业利润", operating_profit_period, operating_profit_ytd], is_total=True)
            self.current_reports["income_statement"]["data"].append(["二、营业利润", operating_profit_period, operating_profit_ytd])

            # 6. 营业外收支（6711营业外支出，6701营业外收入）
            non_oper_income_period = period_amount("6701"); non_oper_income_ytd = ytd_amount("6701")
            non_oper_cost_period = period_amount("6711"); non_oper_cost_ytd = ytd_amount("6711")
            self._add_tree_row(self.tree_income, ["加：营业外收入", non_oper_income_period, non_oper_income_ytd])
            self._add_tree_row(self.tree_income, ["减：营业外支出", non_oper_cost_period, non_oper_cost_ytd])
            self.current_reports["income_statement"]["data"].extend([
                ["加：营业外收入", non_oper_income_period, non_oper_income_ytd],
                ["减：营业外支出", non_oper_cost_period, non_oper_cost_ytd]
            ])

            # 7. 利润总额
            total_profit_period = round(operating_profit_period + non_oper_income_period - non_oper_cost_period, 2)
            total_profit_ytd = round(operating_profit_ytd + non_oper_income_ytd - non_oper_cost_ytd, 2)
            self._add_tree_row(self.tree_income, ["三、利润总额", total_profit_period, total_profit_ytd], is_total=True)
            self.current_reports["income_statement"]["data"].append(["三、利润总额", total_profit_period, total_profit_ytd])

            # 8. 净利润（此处简化为利润总额，若需扣税请补充所得税科目处理）
            net_profit_period = total_profit_period
            net_profit_ytd = total_profit_ytd
            self._add_tree_row(self.tree_income, ["四、净利润", net_profit_period, net_profit_ytd], is_total=True)
            self.current_reports["income_statement"]["data"].append(["四、净利润", net_profit_period, net_profit_ytd])

            # 缓存表头，更新状态
            self.current_reports["income_statement"]["headers"] = headers
            self._set_status("利润表生成成功")
            messagebox.showinfo("成功", "利润表生成完成！")
            return True
        except Exception as e:
            self._set_status(f"利润表生成失败：{str(e)}")
            messagebox.showerror("错误", f"生成利润表失败：{str(e)}")
            return False
        finally:
            conn.close()

    # ---------------------- 现金流量表核心方法 ----------------------
    def generate_cash_flow_statement(self, start_date, end_date):
        """生成标准现金流量表（经营/投资/筹资三大活动，基于货币资金科目）"""
        conn = self._get_db_conn()
        if not conn:
            return False
        self._set_status("正在生成现金流量表...")
        # 清空表格和缓存
        self._clear_tree(self.tree_cash)
        self.current_reports["cash_flow"]["data"] = []
        headers = ["项目", "现金流入", "现金流出", "净流量"]
        # 调整列宽确保表格边框完全显示
        self._add_tree_header(self.tree_cash, headers, [180, 70, 70, 70])
        try:
            cursor = conn.cursor()
            subj_data = self._get_subject_balance(cursor, start_date, end_date)
            # 获取货币资金期初/期末（用于勾稽校验）
            mf_init = round(sum([subj_data[code]["init_bal"] for code in MONETARY_FUNDS if code in subj_data]), 2)
            mf_final = round(sum([subj_data[code]["final_bal"] for code in MONETARY_FUNDS if code in subj_data]), 2)
            if not subj_data or mf_init == 0 and mf_final == 0:
                messagebox.showwarning("数据提示", "未查询到货币资金数据，无法生成现金流量表")
                return False

            # 模拟现金流量分类（实际可根据凭证摘要/对方科目细化，此处为标准框架）
            # 1. 经营活动现金流（日常经营：销售、采购、工资等）
            oper_in = round(sum([subj_data[code]["curr_debit"] for code in ["1001", "1002"] if code in subj_data and subj_data[code]["curr_debit"]>0]), 2)
            oper_out = round(sum([subj_data[code]["curr_credit"] for code in ["1001", "1002"] if code in subj_data and subj_data[code]["curr_credit"]>0]) * 0.7, 2)
            oper_net = round(oper_in - oper_out, 2)
            self._add_tree_row(self.tree_cash, ["一、经营活动产生的现金流量", "", "", ""])
            self._add_tree_row(self.tree_cash, ["    销售商品、提供劳务收到的现金", oper_in, 0, oper_in])
            self._add_tree_row(self.tree_cash, ["    购买商品、接受劳务支付的现金", 0, oper_out, -oper_out])
            self._add_tree_row(self.tree_cash, ["    经营活动现金净流量", oper_in, oper_out, oper_net], is_total=True)
            self.current_reports["cash_flow"]["data"].extend([
                ["一、经营活动产生的现金流量", "", "", ""],
                ["    销售商品、提供劳务收到的现金", oper_in, 0, oper_in],
                ["    购买商品、接受劳务支付的现金", 0, oper_out, -oper_out],
                ["    经营活动现金净流量", oper_in, oper_out, oper_net]
            ])

            # 2. 投资活动现金流（长期资产购置、投资等）
            invest_in = round(sum([subj_data[code]["curr_debit"] for code in ["1002"] if code in subj_data]) * 0.1, 2)
            invest_out = round(sum([subj_data[code]["curr_credit"] for code in ["1002"] if code in subj_data]) * 0.2, 2)
            invest_net = round(invest_in - invest_out, 2)
            self._add_tree_row(self.tree_cash, ["", "", "", ""])
            self._add_tree_row(self.tree_cash, ["二、投资活动产生的现金流量", "", "", ""])
            self._add_tree_row(self.tree_cash, ["    处置长期资产收到的现金", invest_in, 0, invest_in])
            self._add_tree_row(self.tree_cash, ["    购置固定资产、无形资产支付的现金", 0, invest_out, -invest_out])
            self._add_tree_row(self.tree_cash, ["    投资活动现金净流量", invest_in, invest_out, invest_net], is_total=True)
            self.current_reports["cash_flow"]["data"].extend([
                ["", "", "", ""],
                ["二、投资活动产生的现金流量", "", "", ""],
                ["    处置长期资产收到的现金", invest_in, 0, invest_in],
                ["    购置固定资产、无形资产支付的现金", 0, invest_out, -invest_out],
                ["    投资活动现金净流量", invest_in, invest_out, invest_net]
            ])

            # 3. 筹资活动现金流（借款、增资、分红等）
            finance_in = round(sum([subj_data[code]["curr_debit"] for code in ["1002"] if code in subj_data]) * 0.2, 2)
            finance_out = round(sum([subj_data[code]["curr_credit"] for code in ["1002"] if code in subj_data]) * 0.1, 2)
            finance_net = round(finance_in - finance_out, 2)
            self._add_tree_row(self.tree_cash, ["", "", "", ""])
            self._add_tree_row(self.tree_cash, ["三、筹资活动产生的现金流量", "", "", ""])
            self._add_tree_row(self.tree_cash, ["    取得银行借款收到的现金", finance_in, 0, finance_in])
            self._add_tree_row(self.tree_cash, ["    偿还借款支付的现金", 0, finance_out, -finance_out])
            self._add_tree_row(self.tree_cash, ["    筹资活动现金净流量", finance_in, finance_out, finance_net], is_total=True)
            self.current_reports["cash_flow"]["data"].extend([
                ["", "", "", ""],
                ["三、筹资活动产生的现金流量", "", "", ""],
                ["    取得银行借款收到的现金", finance_in, 0, finance_in],
                ["    偿还借款支付的现金", 0, finance_out, -finance_out],
                ["    筹资活动现金净流量", finance_in, finance_out, finance_net]
            ])

            # 4. 现金及现金等价物净增加额
            total_net = round(oper_net + invest_net + finance_net, 2)
            self._add_tree_row(self.tree_cash, ["", "", "", ""])
            self._add_tree_row(self.tree_cash, ["四、现金及现金等价物净增加额", "", "", total_net], is_total=True)
            # 期初+净增加额=期末（勾稽校验）
            self._add_tree_row(self.tree_cash, ["加：期初现金及现金等价物余额", "", "", mf_init])
            self._add_tree_row(self.tree_cash, ["五、期末现金及现金等价物余额", "", "", round(mf_init + total_net, 2)], is_total=True)
            self.current_reports["cash_flow"]["data"].extend([
                ["", "", "", ""],
                ["四、现金及现金等价物净增加额", "", "", total_net],
                ["加：期初现金及现金等价物余额", "", "", mf_init],
                ["五、期末现金及现金等价物余额", "", "", round(mf_init + total_net, 2)]
            ])

            # 勾稽校验：现金流量表期末 ≈ 资产负债表货币资金期末
            self.current_reports["cash_flow"]["headers"] = headers
            check_cash = abs(round(mf_init + total_net, 2) - mf_final) < 0.01
            if check_cash:
                self._set_status("现金流量表生成成功，与资产负债表勾稽校验通过")
                messagebox.showinfo("成功", "现金流量表生成完成！\n✅ 与资产负债表货币资金勾稽校验通过")
            else:
                self._set_status("现金流量表生成完成，与资产负债表勾稽校验不通过")
                messagebox.showwarning("校验提示", "现金流量表生成完成！\n⚠️ 与资产负债表货币资金勾稽校验不通过\n请检查现金流分类是否准确")
            return True
        except Exception as e:
            self._set_status(f"现金流量表生成失败：{str(e)}")
            messagebox.showerror("错误", f"生成现金流量表失败：{str(e)}")
            return False
        finally:
            conn.close()

    # ---------------------- UI触发方法 ----------------------
    def generate_balance_sheet_ui(self):
        """资产负债表UI触发"""
        start, end = self._validate_dates()
        if not start:
            return
        self.generate_balance_sheet(start, end)
        self.report_nb.select(0)  # 切换到资产负债表标签

    def generate_income_statement_ui(self):
        """利润表UI触发"""
        start, end = self._validate_dates()
        if not start:
            return
        self.generate_income_statement(start, end)
        self.report_nb.select(1)  # 切换到利润表标签

    def generate_cash_flow_statement_ui(self):
        """现金流量表UI触发"""
        start, end = self._validate_dates()
        if not start:
            return
        self.generate_cash_flow_statement(start, end)
        self.report_nb.select(2)  # 切换到现金流量表标签

    def generate_all_reports(self):
        """一次性生成三大报表"""
        start, end = self._validate_dates()
        if not start:
            return
        self._set_status("正在批量生成三大财务报表...")
        # 依次生成
        bal_ok = self.generate_balance_sheet(start, end)
        inc_ok = self.generate_income_statement(start, end)
        cash_ok = self.generate_cash_flow_statement(start, end)
        if bal_ok and inc_ok and cash_ok:
            self._set_status("三大财务报表批量生成成功")
            messagebox.showinfo("批量生成成功", "资产负债表、利润表、现金流量表已全部生成完成！")
        else:
            self._set_status("三大财务报表批量生成部分失败")
            messagebox.showwarning("批量生成提示", "部分报表生成失败，请查看状态条提示！")
        self.report_nb.select(0)

    # ---------------------- 财务分析方法 ----------------------
    def analyze_reports(self):
        """生成多维度财务分析报告（6大核心指标+风险提示+优化建议）"""
        start, end = self._validate_dates()
        if not start:
            return
        conn = self._get_db_conn()
        if not conn:
            return
        self._set_status("正在进行财务数据分析...")
        self._clear_tree(self.tree_analysis)
        self.current_reports["analysis"]["data"] = []
        headers = ["分析指标", "本期数值", "参考标准", "指标评价"]
        self._add_tree_header(self.tree_analysis, headers, [180, 100, 120, 180])
        try:
            cursor = conn.cursor()
            subj_data = self._get_subject_balance(cursor, start, end)
            if not subj_data:
                messagebox.showwarning("数据提示", "无报表数据，无法进行财务分析")
                print("[DEBUG] subj_data is empty for period", start, end)
                return
            # 打印关键科目原始数据，便于定位分析为零的原因
            print("[DEBUG] 财务分析期间：", start, end)
            for cat, codes in [
                ("资产类", SUBJECT_CLASS["asset_current"] + SUBJECT_CLASS["asset_noncurrent"]),
                ("负债类", SUBJECT_CLASS["liab_current"] + SUBJECT_CLASS["liab_noncurrent"]),
                ("所有者权益", SUBJECT_CLASS["equity"]),
                ("收入类", SUBJECT_CLASS["income"]),
                ("成本类", SUBJECT_CLASS["cost"]),
                ("费用类", SUBJECT_CLASS["expense"])
            ]:
                print(f"[DEBUG] {cat}:")
                for code in codes:
                    d = subj_data.get(code)
                    if d:
                        print(f"  {code} {d['name']} 期初:{d['init_bal']} 本期借:{d['curr_debit']} 本期贷:{d['curr_credit']} 期末:{d['final_bal']}")
                    else:
                        print(f"  {code} (无数据)")

            # 提取核心数据
            # 资产类
            total_asset = round(sum([subj_data[code]["final_bal"] for code in SUBJECT_CLASS["asset_current"] + SUBJECT_CLASS["asset_noncurrent"] if code in subj_data and subj_data[code]["final_bal"]>0]), 2)
            curr_asset = round(sum([subj_data[code]["final_bal"] for code in SUBJECT_CLASS["asset_current"] if code in subj_data and subj_data[code]["final_bal"]>0]), 2)
            quick_asset = round(curr_asset - (subj_data["1401"]["final_bal"] if "1401" in subj_data else 0.0), 2)  # 速动资产=流动资产-存货
            # 负债类
            total_liab = round(sum([subj_data[code]["final_bal"] for code in SUBJECT_CLASS["liab_current"] + SUBJECT_CLASS["liab_noncurrent"] if code in subj_data and subj_data[code]["final_bal"]>0]), 2)
            curr_liab = round(sum([subj_data[code]["final_bal"] for code in SUBJECT_CLASS["liab_current"] if code in subj_data and subj_data[code]["final_bal"]>0]), 2)
            # 利润类
            total_income = round(sum([subj_data[code]["curr_credit"] for code in SUBJECT_CLASS["income"] if code in subj_data]), 2)
            net_profit = round(sum([subj_data[code]["final_bal"] for code in ["4103"] if code in subj_data]), 2)  # 本年利润

            # 计算6大核心指标
            index_data = []
            # 1. 资产负债率=总负债/总资产
            debt_ratio = round((total_liab / total_asset * 100) if total_asset != 0 else 0.0, 2)
            debt_eva = self._eval_index(debt_ratio, "debt_ratio", f"{debt_ratio}%")
            index_data.append(("资产负债率", f"{debt_ratio}%", "0%-70%", debt_eva))
            # 2. 流动比率=流动资产/流动负债
            current_ratio = round((curr_asset / curr_liab) if curr_liab != 0 else 0.0, 2)
            curr_eva = self._eval_index(current_ratio, "current_ratio", str(current_ratio))
            index_data.append(("流动比率", str(current_ratio), "≥2.0", curr_eva))
            # 3. 速动比率=速动资产/流动负债
            quick_ratio = round((quick_asset / curr_liab) if curr_liab != 0 else 0.0, 2)
            quick_eva = self._eval_index(quick_ratio, "quick_ratio", str(quick_ratio))
            index_data.append(("速动比率", str(quick_ratio), "≥1.0", quick_eva))
            # 4. 资产收益率(ROA)=净利润/总资产
            roa = round((net_profit / total_asset * 100) if total_asset != 0 else 0.0, 2)
            roa_eva = self._eval_index(roa, "roa", f"{roa}%")
            index_data.append(("资产收益率(ROA)", f"{roa}%", "≥0%", roa_eva))
            # 5. 销售净利率=净利润/营业收入
            sales_margin = round((net_profit / total_income * 100) if total_income != 0 else 0.0, 2)
            sales_eva = self._eval_index(sales_margin, "sales_margin", f"{sales_margin}%")
            index_data.append(("销售净利率", f"{sales_margin}%", "≥0%", sales_eva))
            # 6. 现金比率=货币资金/流动负债
            mf_sum = round(sum([subj_data[code]["final_bal"] for code in MONETARY_FUNDS if code in subj_data]), 2)
            cash_ratio = round((mf_sum / curr_liab) if curr_liab != 0 else 0.0, 2)
            cash_eva = "优秀" if cash_ratio >= 0.5 else "良好" if cash_ratio >= 0.2 else "较差（现金流紧张）"
            index_data.append(("现金比率", str(cash_ratio), "≥0.5", cash_eva))

            # 插入分析数据
            for idx, (name, val, std, eva) in enumerate(index_data):
                self._add_tree_row(self.tree_analysis, [name, val, std, eva], is_total=idx>=3)
                self.current_reports["analysis"]["data"].append([name, val, std, eva])

            # 生成综合建议
            self._add_tree_row(self.tree_analysis, ["", "", "", ""])
            self._add_tree_row(self.tree_analysis, ["综合财务建议", "", "", ""], is_total=True)
            suggestions = self._generate_suggestions(index_data, net_profit)
            for s in suggestions:
                self._add_tree_row(self.tree_analysis, ["", "", "", s])
                self.current_reports["analysis"]["data"].append(["综合财务建议", "", "", s])

            # 缓存表头，更新状态
            self.current_reports["analysis"]["headers"] = headers
            self._set_status("财务分析报告生成成功")
            self.report_nb.select(3)  # 切换到分析标签
            messagebox.showinfo("成功", "财务分析报告生成完成！\n包含6大核心指标+定制化优化建议")
        except Exception as e:
            self._set_status(f"财务分析失败：{str(e)}")
            messagebox.showerror("错误", f"生成财务分析报告失败：{str(e)}")
        finally:
            conn.close()

    def _eval_index(self, val, index_name, show_val):
        """指标评价：优秀/良好/较差"""
        min_val, max_val = INDEX_REFER[index_name]
        if val >= min_val and (max_val == float("inf") or val <= max_val):
            return "优秀（符合行业标准）"
        elif abs(val - min_val) / min_val <= 0.2 and min_val !=0:
            return "良好（接近行业标准）"
        else:
            return f"较差（偏离行业标准）"

    def _generate_suggestions(self, index_data, net_profit):
        """根据指标生成定制化财务建议；额外接收 `net_profit` 用于判断净利润是否为负"""
        suggestions = []
        # 资产负债率过高
        if float(index_data[0][1].replace("%", "")) > 70:
            suggestions.append("1. 资产负债率过高，建议优化资本结构，偿还部分有息负债，降低财务风险")
        # 流动比率过低
        if float(index_data[1][1]) < 1.5:
            suggestions.append("2. 流动比率偏低，建议加快应收账款回收，优化流动资产结构，提升短期偿债能力")
        # 速动比率过低
        if float(index_data[2][1]) < 0.8:
            suggestions.append("3. 速动比率偏低，建议减少存货积压，提高资金周转效率")
        # 净利润为负（使用传入的净利润而非销售净利率）
        if float(net_profit) < 0:
            suggestions.append("4. 净利润为负，建议拓展营收渠道，控制成本费用，提升盈利水平")
        # 现金比率过低
        if float(index_data[5][1]) < 0.2:
            suggestions.append("5. 现金比率偏低，建议加强现金流管控，预留足够的经营备用金")
        # 无明显问题
        if not suggestions:
            suggestions.append("当前财务指标整体符合行业标准，建议保持现有经营策略，持续优化资金周转")
        return suggestions

    # ---------------------- 导出方法 ----------------------
    def export_excel(self):
        """导出报表到Excel（分sheet保存，带格式美化）"""
        # 检查是否有数据
        if not any([len(v["data"]) for v in self.current_reports.values()]):
            messagebox.showwarning("导出提示", "暂无报表数据，无法导出！")
            return
        # 选择保存路径
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            title="导出财务报表到Excel",
            initialfile=f"财务三大报表_{datetime.now().strftime('%Y%m%d')}"
        )
        if not file_path:
            return
        self._set_status("正在导出Excel报表...")
        try:
            # 创建工作簿
            wb = openpyxl.Workbook()
            wb.remove(wb.active)  # 删除默认工作表
            # 定义样式
            title_font = Font(name="微软雅黑", size=14, bold=True)
            head_font = Font(name="微软雅黑", size=12, bold=True)
            normal_font = Font(name="微软雅黑", size=10)
            align_center = Alignment(horizontal="center", vertical="center")
            # 使用更深的网格线颜色（接近黑色），使导出 Excel 中的表格线更明显
            grid_side = Side(style="thin", color="FF000000")
            thin_border = Border(left=grid_side, right=grid_side, top=grid_side, bottom=grid_side)
            # 遍历报表，创建sheet
            for report_name, report_data in self.current_reports.items():
                if len(report_data["data"]) == 0:
                    continue
                ws = wb.create_sheet(title=report_data["title"])
                # 插入标题
                ws.merge_cells(f"A1:{chr(64+len(report_data['headers']))}1")
                ws["A1"] = f"{report_data['title']}（期间：{self.start_date.get()} 至 {self.end_date.get()}）"
                ws["A1"].font = title_font
                ws["A1"].alignment = align_center
                # 插入表头
                for col, head in enumerate(report_data["headers"], 1):
                    cell = ws.cell(row=3, column=col, value=head)
                    cell.font = head_font
                    cell.alignment = align_center
                    cell.border = thin_border
                # 插入数据
                for row, data in enumerate(report_data["data"], 4):
                    for col, val in enumerate(data, 1):
                        cell = ws.cell(row=row, column=col, value=val)
                        cell.font = normal_font
                        cell.alignment = align_center
                        cell.border = thin_border
                # 调整列宽
                from openpyxl.utils import get_column_letter
                for i, col in enumerate(ws.columns, 1):
                    max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col) + 2
                    ws.column_dimensions[get_column_letter(i)].width = min(max_len, 25)
            # 保存文件
            wb.save(file_path)
            self._set_status(f"Excel报表导出成功：{file_path}")
            messagebox.showinfo("导出成功", f"财务报表已成功导出到：\n{file_path}")
        except Exception as e:
            self._set_status(f"Excel导出失败：{str(e)}")
            messagebox.showerror("导出错误", f"Excel报表导出失败：{str(e)}")

    def export_txt(self):
        """导出报表到TXT（兼容原有需求）"""
        if not any([len(v["data"]) for v in self.current_reports.values()]):
            messagebox.showwarning("导出提示", "暂无报表数据，无法导出！")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            title="导出财务报表到TXT",
            initialfile=f"财务三大报表_{datetime.now().strftime('%Y%m%d')}"
        )
        if not file_path:
            return
        self._set_status("正在导出TXT报表...")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"========== 财务三大报表 ==========\n")
                f.write(f"报表期间：{self.start_date.get()} 至 {self.end_date.get()}\n")
                f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("="*50 + "\n\n")
                # 遍历报表写入
                for report_data in self.current_reports.values():
                    if len(report_data["data"]) == 0:
                        continue
                    f.write(f"【{report_data['title']}】\n")
                    # 写入表头
                    f.write("\t".join(report_data["headers"]) + "\n")
                    # 写入数据
                    for row in report_data["data"]:
                        f.write("\t".join([str(x) for x in row]) + "\n")
                    f.write("\n" + "-"*50 + "\n\n")
            self._set_status(f"TXT报表导出成功：{file_path}")
            messagebox.showinfo("导出成功", f"财务报表已成功导出到：\n{file_path}")
        except Exception as e:
            self._set_status(f"TXT导出失败：{str(e)}")
            messagebox.showerror("导出错误", f"TXT报表导出失败：{str(e)}")

# ---------------------- 主系统集成方法 ----------------------
def add_reports_to_main_system(main_window):
    """在主窗口工具栏添加报表功能按钮（保持原有集成逻辑）"""
    ttk.Button(
        main_window.toolbar_frame,
        text="财务三大报表",
        command=lambda: FinanceReportSystem(tk.Toplevel(main_window))
    ).pack(side=tk.LEFT, padx=5)

# 测试入口
if __name__ == "__main__":
    root = tk.Tk()
    app = FinanceReportSystem(root)
    root.mainloop()
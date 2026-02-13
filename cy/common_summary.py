import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import pandas as pd
import os

# 统一样式（和你的系统风格保持一致）
COLOR_MAIN = "#2E64FE"
COLOR_BG = "#F5F7FA"
FONT_NORMAL = ("微软雅黑", 10)
FONT_TITLE = ("微软雅黑", 12, "bold")

# -------------------------- 新增：预设常用财务摘要（高频实用） --------------------------
DEFAULT_SUMMARIES = [
    # 收入类
    ("收到客户货款", 1),
    ("收到投资款", 2),
    ("收到政府补助", 3),
    ("收到其他业务收入", 4),
    ("收到营业外收入", 5),
    ("收回应收账款", 6),
    ("收回其他应收款", 7),
    ("应收票据到期收款", 8),
    ("银行短期借款", 9),
    # 支出类
    ("支付供应商货款", 10),
    ("支付员工工资", 11),
    ("支付房租物业费", 12),
    ("支付水电费", 13),
    ("支付办公费", 14),
    ("支付差旅费", 15),
    ("支付业务招待费", 16),
    ("支付社保公积金", 17),
    ("支付银行手续费", 18),
    ("支付税费", 19),
    ("支付银行借款利息", 19), 
    ("支付银行承兑汇票", 19),
    ("银行账户间转账", 19),
    # 费用类
    ("报销办公费", 20),
    ("报销差旅费", 21),
    ("报销业务招待费", 22),
    ("报销交通费", 23),
    ("报销通讯费", 24),
    ("报销培训费", 25),
    ("报销广告费", 26),
    ("报销咨询费", 27),
    # 往来类
    ("员工借款", 30),
    ("员工还款", 31),
    ("预付账款", 32),
    ("预收账款", 33),
    ("关联公司借款", 34),
    ("关联公司还款", 35),
    ("股东借款", 36),
    ("股东还款", 37),
    # 其他类
    ("计提折旧", 40),
    ("结转成本", 41),
    ("结转损益", 42),
    ("提现备用金", 43),
    ("存现", 44),
    ("固定资产采购", 45),
    ("无形资产摊销", 46),
    ("长期待摊费用摊销", 47),
    ("计提坏账准备", 48),
    ("存货盘盈", 49),
    ("存货盘亏", 50),
    ("资产减值损失", 51),
    ("汇兑损益调整", 52),
    ("跨期费用调整", 53),
    ("以前年度损益调整", 54)
]

# -------------------------- 数据库初始化与核心操作 --------------------------
def init_db():
    """初始化常用摘要数据库表（自动创建，无需手动操作）"""
    conn = sqlite3.connect("cy_finance.db")  # 使用项目配置的数据库路径
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS base_common_summary
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  content TEXT NOT NULL UNIQUE,
                  sort INTEGER DEFAULT 0,
                  create_time TEXT NOT NULL)''')
    conn.commit()
    conn.close()
    # 新增：初始化预设常用摘要
    init_default_summary()

# 1. 修复 init_default_summary 批量添加（用事务提交）
def init_default_summary():
    """批量导入预设常用财务摘要（事务提交，减少连接次数）"""
    try:
        with sqlite3.connect("cy_finance.db", timeout=10) as conn:
            c = conn.cursor()
            for content, sort in DEFAULT_SUMMARIES:
                c.execute("INSERT OR IGNORE INTO base_common_summary (content, sort, create_time) VALUES (?, ?, ?)",
                          (content, sort, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()
    except Exception as e:
        print(f"初始化摘要失败：{str(e)}")

# 2. 修复 add_summary 函数（用with自动关连接）
def add_summary(content, sort=0):
    if not content.strip():
        messagebox.showwarning("提示", "摘要内容不能为空！")
        return False
    content = content.strip()
    try:
        with sqlite3.connect("cy_finance.db", timeout=10) as conn:
            c = conn.cursor()
            create_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute("INSERT OR IGNORE INTO base_common_summary (content, sort, create_time) VALUES (?, ?, ?)",
                      (content, sort, create_time))
            conn.commit()
        messagebox.showinfo("成功", "常用摘要添加成功！")
        return True
    except sqlite3.OperationalError as e:
        if "locked" in str(e):
            messagebox.showerror("错误", "数据库被占用！请按第一步清理后重试")
        else:
            messagebox.showerror("错误", f"添加失败：{str(e)}")
        return False
def delete_summary(summary_id):
    """删除常用摘要（需要确认，防止误删）"""
    if messagebox.askyesno("确认", "确定要删除该摘要吗？删除后不可恢复！"):
        try:
            conn = sqlite3.connect("cy_finance.db")
            c = conn.cursor()
            c.execute("DELETE FROM base_common_summary WHERE id=?", (summary_id,))
            conn.commit()
            conn.close()
            if c.rowcount > 0:
                messagebox.showinfo("成功", "常用摘要删除成功！")
                return True
            else:
                messagebox.showwarning("提示", "未找到该摘要！")
                return False
        except Exception as e:
            messagebox.showerror("错误", f"删除失败：{str(e)}")
            return False
# 1. 修复 get_all_summary 函数（取消注释 with 语句）
def get_all_summary(sort_by="sort ASC, create_time DESC"):
    try:
        # 用with语句自动管理连接，超时10秒等待释放
        with sqlite3.connect("cy_finance.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute(f"SELECT id, content, sort, create_time FROM base_common_summary ORDER BY {sort_by}")
            data = c.fetchall()
        return data
    except Exception as e:
        messagebox.showerror("错误", f"查询摘要失败：{str(e)}")
        return []

# 2. 修复 update_summary 函数（改用 with 语句）
def update_summary(summary_id, new_content, new_sort=0):
    if not new_content.strip():
        messagebox.showwarning("提示", "摘要内容不能为空！")
        return False
    new_content = new_content.strip()
    try:
        with sqlite3.connect("cy_finance.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT id FROM base_common_summary WHERE content=? AND id!=?", (new_content, summary_id))
            if c.fetchone():
                messagebox.showwarning("提示", "该摘要已存在！")
                return False
            c.execute("UPDATE base_common_summary SET content=?, sort=? WHERE id=?",
                      (new_content, new_sort, summary_id))
            conn.commit()
        if c.rowcount > 0:
            messagebox.showinfo("成功", "常用摘要修改成功！")
            return True
        else:
            messagebox.showwarning("提示", "未找到该摘要！")
            return False
    except Exception as e:
        messagebox.showerror("错误", f"修改失败：{str(e)}")
        return False

# -------------------------- Excel导入导出功能 --------------------------
def export_summary_to_excel(save_path="常用财务摘要列表.xlsx"):
    """导出所有摘要为Excel"""
    try:
        data = get_all_summary()
        if not data:
            messagebox.showwarning("提示", "暂无摘要数据！")
            return False
        df = pd.DataFrame(data, columns=["序号ID", "摘要内容", "排序值", "创建时间"])
        with pd.ExcelWriter(save_path, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="常用摘要", index=False)
            worksheet = writer.sheets["常用摘要"]
            worksheet.column_dimensions["B"].width = 40
        messagebox.showinfo("成功", f"已导出到：\n{os.path.abspath(save_path)}")
        return True
    except Exception as e:
        messagebox.showerror("错误", f"导出失败：{str(e)}")
        return False

def import_summary_from_excel(file_path):
    """从Excel批量导入摘要（优化容错）"""
    if not file_path.endswith((".xlsx", ".xls")):
        messagebox.showwarning("提示", "请选择正确的Excel文件（.xlsx/.xls）！")
        return False
    if not os.path.exists(file_path):
        messagebox.showwarning("提示", "选择的Excel文件不存在！")
        return False
    try:
        df = pd.read_excel(file_path)
        # 核心优化：容错处理「排序值」列
        if "摘要内容" not in df.columns:
            messagebox.showwarning("提示", "Excel文件必须包含「摘要内容」列！")
            return False
        # 如果没有「排序值」列，自动创建并填充0
        if "排序值" not in df.columns:
            df["排序值"] = 0
        # 空值填充为0，并转为整数
        df["排序值"] = df["排序值"].fillna(0).astype(int)
        # 过滤无效数据
        df = df[df["摘要内容"].notna() & (df["摘要内容"].str.strip() != "")]
        df = df.drop_duplicates(subset=["摘要内容"])
        if df.empty:
            messagebox.showwarning("提示", "Excel中无有效的摘要数据！")
            return False
        # 批量导入
        success_count = 0
        for _, row in df.iterrows():
            content = row["摘要内容"].strip()
            sort = row["排序值"]
            if add_summary(content, sort):
                success_count += 1
        messagebox.showinfo("导入完成", f"批量导入结束！\n成功添加：{success_count}条\n重复/失败：{len(df)-success_count}条")
        return True
    except Exception as e:
        messagebox.showerror("错误", f"导入Excel失败：{str(e)}")
        return False

# -------------------------- 常用摘要管理窗口（完整增删改查） --------------------------
class CommonSummaryManager:
    def __init__(self, parent):
        init_db()
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title("长缨财务系统 - 常用摘要管理")
        self.window.geometry("700x500")
        self.window.configure(bg=COLOR_BG)
        self.center_window()
        self.setup_ui()
        self.load_data()

    def center_window(self):
        """窗口居中显示"""
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - self.window.winfo_width()) // 2
        y = (self.window.winfo_screenheight() - self.window.winfo_height()) // 2
        self.window.geometry(f"+{x}+{y}")

    def setup_ui(self):
        """搭建管理窗口界面"""
        # 顶部标题与操作按钮
        top_frame = tk.Frame(self.window, bg=COLOR_BG, padx=10, pady=10)
        top_frame.pack(fill=tk.X)
        tk.Label(top_frame, text="常用财务摘要管理", font=FONT_TITLE, bg=COLOR_BG, fg=COLOR_MAIN).pack(side=tk.LEFT)
        btn_frame = tk.Frame(top_frame, bg=COLOR_BG)
        btn_frame.pack(side=tk.RIGHT)
        self.add_btn = ttk.Button(btn_frame, text="添加摘要", command=self.show_add_dialog, width=10)
        self.add_btn.grid(row=0, column=0, padx=5)
        self.edit_btn = ttk.Button(btn_frame, text="修改摘要", command=self.show_edit_dialog, width=10, state=tk.DISABLED)
        self.edit_btn.grid(row=0, column=1, padx=5)
        self.del_btn = ttk.Button(btn_frame, text="删除摘要", command=self.do_delete, width=10, state=tk.DISABLED)
        self.del_btn.grid(row=0, column=2, padx=5)
        self.export_btn = ttk.Button(btn_frame, text="导出Excel", command=self.do_export, width=10)
        self.export_btn.grid(row=0, column=3, padx=5)
        self.import_btn = ttk.Button(btn_frame, text="导入Excel", command=self.do_import, width=10)
        self.import_btn.grid(row=0, column=4, padx=5)

        # 中间摘要列表
        list_frame = tk.Frame(self.window, bg=COLOR_BG, padx=10, pady=5)
        list_frame.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(list_frame, columns=("id", "content", "sort", "create_time"), show="headings", height=15)
        self.tree.heading("id", text="序号")
        self.tree.heading("content", text="摘要内容")
        self.tree.heading("sort", text="排序值")
        self.tree.heading("create_time", text="创建时间")
        self.tree.column("id", width=60, anchor=tk.CENTER)
        self.tree.column("content", width=300, anchor=tk.W)
        self.tree.column("sort", width=80, anchor=tk.CENTER)
        self.tree.column("create_time", width=180, anchor=tk.CENTER)
        scroll_y = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # 底部提示
        bottom_frame = tk.Frame(self.window, bg=COLOR_BG, padx=10, pady=5)
        bottom_frame.pack(fill=tk.X)
        tk.Label(bottom_frame, text="提示：排序值越小越靠前，可手动调整", font=FONT_NORMAL, bg=COLOR_BG, fg="#666").pack(side=tk.LEFT)

    def load_data(self):
        """加载摘要数据到表格"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in get_all_summary():
            self.tree.insert("", tk.END, values=row)

    def on_select(self, event):
        """选中行后激活修改/删除按钮"""
        if self.tree.selection():
            self.edit_btn.config(state=tk.NORMAL)
            self.del_btn.config(state=tk.NORMAL)
        else:
            self.edit_btn.config(state=tk.DISABLED)
            self.del_btn.config(state=tk.DISABLED)

    def show_add_dialog(self):
        """添加摘要弹窗"""
        add_win = tk.Toplevel(self.window)
        add_win.title("添加常用摘要")
        add_win.geometry("400x150")
        add_win.configure(bg=COLOR_BG)
        tk.Label(add_win, text="摘要内容：", font=FONT_NORMAL, bg=COLOR_BG).place(x=30, y=30)
        content_entry = ttk.Entry(add_win, font=FONT_NORMAL, width=30)
        content_entry.place(x=100, y=30)
        tk.Label(add_win, text="排序值（默认0）：", font=FONT_NORMAL, bg=COLOR_BG).place(x=30, y=70)
        sort_entry = ttk.Entry(add_win, font=FONT_NORMAL, width=10)
        sort_entry.place(x=120, y=70)
        sort_entry.insert(0, "0")
        def confirm():
            content = content_entry.get()
            sort = int(sort_entry.get()) if sort_entry.get() else 0
            if add_summary(content, sort):
                add_win.destroy()
                self.load_data()
        ttk.Button(add_win, text="确认添加", command=confirm, width=15).place(x=150, y=100)

    def show_edit_dialog(self):
        """修改摘要弹窗"""
        selected = self.tree.selection()
        if not selected:
            return
        row = self.tree.item(selected[0])["values"]
        edit_win = tk.Toplevel(self.window)
        edit_win.title("修改常用摘要")
        edit_win.geometry("400x150")
        edit_win.configure(bg=COLOR_BG)
        tk.Label(edit_win, text="摘要内容：", font=FONT_NORMAL, bg=COLOR_BG).place(x=30, y=30)
        content_entry = ttk.Entry(edit_win, font=FONT_NORMAL, width=30)
        content_entry.place(x=100, y=30)
        content_entry.insert(0, row[1])
        tk.Label(edit_win, text="排序值：", font=FONT_NORMAL, bg=COLOR_BG).place(x=30, y=70)
        sort_entry = ttk.Entry(edit_win, font=FONT_NORMAL, width=10)
        sort_entry.place(x=120, y=70)
        sort_entry.insert(0, row[2])
        def confirm():
            new_content = content_entry.get()
            new_sort = int(sort_entry.get()) if sort_entry.get() else 0
            if update_summary(row[0], new_content, new_sort):
                edit_win.destroy()
                self.load_data()
                self.on_select(None)
        ttk.Button(edit_win, text="确认修改", command=confirm, width=15).place(x=150, y=100)

    def do_delete(self):
        """执行删除"""
        selected = self.tree.selection()
        if not selected:
            return
        row = self.tree.item(selected[0])["values"]
        if delete_summary(row[0]):
            self.load_data()
            self.on_select(None)

    def do_export(self):
        """导出Excel"""
        export_summary_to_excel()

    def do_import(self):
        """导入Excel"""
        file_path = filedialog.askopenfilename(title="选择Excel文件", filetypes=[("Excel", "*.xlsx *.xls")])
        if file_path and import_summary_from_excel(file_path):
            self.load_data()

# -------------------------- 凭证录入快速选择窗口 --------------------------
class SummarySelectWindow:
    def __init__(self, parent, callback):
        init_db()
        self.parent = parent
        self.callback = callback
        self.window = tk.Toplevel(parent)
        self.window.title("常用摘要")
        self.window.geometry("400x300")
        self.window.configure(bg=COLOR_BG)
        self.center_window()
        self.setup_ui()
        self.load_data()

    def center_window(self):
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - self.window.winfo_width()) // 2
        y = (self.window.winfo_screenheight() - self.window.winfo_height()) // 2
        self.window.geometry(f"+{x}+{y}")

    def setup_ui(self):
        # 搜索框
        search_frame = tk.Frame(self.window, bg=COLOR_BG, padx=10, pady=10)
        search_frame.pack(fill=tk.X)
        tk.Label(search_frame, text="搜索：", font=FONT_NORMAL, bg=COLOR_BG).pack(side=tk.LEFT)
        self.search_entry = ttk.Entry(search_frame, font=FONT_NORMAL, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<KeyRelease>", self.filter_data)

        # 摘要列表
        list_frame = tk.Frame(self.window, bg=COLOR_BG, padx=10)
        list_frame.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(list_frame, columns=("content"), show="headings", height=10)
        self.tree.heading("content", text="常用摘要")
        self.tree.column("content", width=350, anchor=tk.W)
        scroll_y = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", self.do_select)

        # 确认按钮
        btn_frame = tk.Frame(self.window, bg=COLOR_BG, padx=10, pady=10)
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="确认", command=self.do_select, width=15).pack(side=tk.CENTER)

    def load_data(self, filter_key=""):
        """加载并筛选摘要"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in get_all_summary():
            if filter_key.lower() in row[1].lower():
                self.tree.insert("", tk.END, values=(row[1],))

    def filter_data(self, event):
        """实时搜索筛选"""
        self.load_data(self.search_entry.get().strip())

    def do_select(self, event=None):
        """选择摘要并回填"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请选择一条摘要！")
            return
        content = self.tree.item(selected[0])["values"][0]
        self.callback(content)
        self.window.destroy()

# 测试入口（单独运行时可测试功能）
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    CommonSummaryManager(root)
    root.mainloop()
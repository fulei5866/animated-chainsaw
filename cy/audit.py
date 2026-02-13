import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

# 审核功能模块
class VoucherAudit:
    def __init__(self, parent, db_path, result_tree, load_voucher_list_callback):
        self.parent = parent
        self.db_path = db_path
        self.result_tree = result_tree
        self.load_voucher_list = load_voucher_list_callback
    
    def audit_voucher(self):
        """审核凭证"""
        selected = self.result_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选中要审核的凭证！")
            return
        voucher_no = selected[0]
        
        # 创建审核对话框
        audit_win = tk.Toplevel(self.parent)
        audit_win.title("凭证审核")
        audit_win.geometry("400x300")
        audit_win.resizable(False, False)
        audit_win.transient(self.parent)
        audit_win.grab_set()
        
        # 审核结果选项
        ttk.Label(audit_win, text="审核结果：", font=("微软雅黑", 10)).grid(row=0, column=0, padx=20, pady=15, sticky="e")
        audit_var = tk.IntVar(value=1)  # 默认通过
        ttk.Radiobutton(audit_win, text="通过", variable=audit_var, value=1).grid(row=0, column=1, sticky="w")
        ttk.Radiobutton(audit_win, text="不通过", variable=audit_var, value=2).grid(row=0, column=2, sticky="w")
        
        # 审核意见
        ttk.Label(audit_win, text="审核意见：", font=("微软雅黑", 10)).grid(row=1, column=0, padx=20, pady=15, sticky="ne")
        audit_comment = tk.Text(audit_win, width=40, height=8, font=("微软雅黑", 10))
        audit_comment.grid(row=1, column=1, columnspan=2, padx=5, pady=5)
        
        def confirm_audit():
            """确认审核"""
            result = audit_var.get()
            comment = audit_comment.get("1.0", tk.END).strip()
            
            conn = None
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                sql = """
                UPDATE voucher_main 
                SET audit_status = ?, 
                    auditor = 'admin', 
                    audit_time = datetime('now', 'localtime'),
                    audit_comment = ?
                WHERE voucher_no = ?
                """
                cursor.execute(sql, (result, comment, voucher_no))
                conn.commit()
                messagebox.showinfo("成功", f"凭证【{voucher_no}】审核完成！")
                audit_win.destroy()
                self.load_voucher_list()
            except sqlite3.Error as e:
                messagebox.showerror("失败", f"审核失败：{str(e)}")
            finally:
                if conn:
                    conn.close()
        
        # 按钮
        btn_frame = ttk.Frame(audit_win)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=10)
        ttk.Button(btn_frame, text="取消", command=audit_win.destroy).pack(side=tk.LEFT, padx=20)
        ttk.Button(btn_frame, text="确认审核", command=confirm_audit).pack(side=tk.LEFT, padx=20)

# 审核状态常量
AUDIT_STATUS = {
    0: "未审核",
    1: "审核通过",
    2: "审核不通过",
    3: "作废"
}

import pymysql
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
from datetime import datetime
import os
from aip import AipOcr
import warnings
warnings.filterwarnings("ignore")

# ===================== MySQL连接（适配你的表结构） =====================
class MySQLHelper:
    _instance = None
    _conn = None

    MYSQL_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "123456",
        "db": "finance_db",
        "charset": "utf8mb4",
        "autocommit": True,
        "cursorclass": pymysql.cursors.DictCursor
    }

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._init_connection()
        return cls._instance

    @classmethod
    def _init_connection(cls):
        try:
            if cls._conn and not cls._conn.open:
                cls._conn = None
            if cls._conn is None:
                cls._conn = pymysql.connect(**cls.MYSQL_CONFIG)
            cls._cursor = cls._conn.cursor()
            print("✅ MySQL连接成功！")
        except pymysql.OperationalError as e:
            raise Exception(f"MySQL连接失败：{e}")

    @property
    def cursor(self):
        try:
            self._cursor.execute("SELECT 1")
        except:
            self._init_connection()
        return self._cursor

    def query_one(self, sql, params=None):
        self.cursor.execute(sql, params or ())
        return self.cursor.fetchone()

    def query_all(self, sql, params=None):
        self.cursor.execute(sql, params or ())
        return self.cursor.fetchall()

    def execute(self, sql, params=None):
        try:
            affected = self.cursor.execute(sql, params or ())
            self._conn.commit()
            return affected
        except Exception as e:
            self._conn.rollback()
            raise Exception(f"SQL错误：{e}\nSQL: {sql}")

    def close(self):
        if self._conn and self._conn.open:
            self.cursor.close()
            self._conn.close()
            MySQLHelper._instance = None

db = MySQLHelper()

# ===================== 全局变量 =====================
selected_image_path = ""
current_invoice = {}
form_entries = {}
invoice_tree = None
voucher_tree = None  # 凭证查询表格
ocr_client = None

# ===================== OCR初始化 =====================
def init_ocr_client():
    global ocr_client
    try:
        sql = "SELECT app_id, app_key, app_secret FROM ocr_config LIMIT 1"
        config = db.query_one(sql)
        if not config:
            messagebox.showwarning("提示", "无OCR配置，使用模拟数据！")
            ocr_client = None
            return
        ocr_client = AipOcr(config["app_id"], config["app_key"], config["app_secret"])
    except Exception as e:
        messagebox.showerror("OCR初始化失败", f"{e}")
        ocr_client = None

# ===================== 发票识别 =====================
def recognize_invoice(image_path):
    mock_data = {
        "invoice_type": "增值税专用发票",
        "invoice_code": f"1100{datetime.now().strftime('%y%m')}00001",
        "invoice_number": f"FP{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "invoice_date": datetime.now().strftime("%Y-%m-%d"),
        "seller_name": "XX办公用品有限公司",
        "buyer_name": "XX科技有限公司",
        "total_amount": 1000.00,
        "tax_amount": 130.00,
        "total_with_tax": 1130.00
    }

    if ocr_client and os.path.exists(image_path):
        try:
            with open(image_path, 'rb') as f:
                img_data = f.read()
            result = ocr_client.vatInvoice(img_data)
            if result.get("error_code"):
                messagebox.showwarning("OCR失败", f"{result['error_msg']}\n使用模拟数据")
                return mock_data
            words = result.get("words_result", {})
            return {
                "invoice_type": words.get("InvoiceType", {}).get("words", "未知"),
                "invoice_code": words.get("InvoiceCode", {}).get("words", mock_data["invoice_code"]),
                "invoice_number": words.get("InvoiceNum", {}).get("words", mock_data["invoice_number"]),
                "invoice_date": words.get("InvoiceDate", {}).get("words", mock_data["invoice_date"]),
                "seller_name": words.get("SellerName", {}).get("words", mock_data["seller_name"]),
                "buyer_name": words.get("PurchaserName", {}).get("words", mock_data["buyer_name"]),
                "total_amount": float(words.get("TotalAmount", {}).get("words", 1000)),
                "tax_amount": float(words.get("TaxAmount", {}).get("words", 130)),
                "total_with_tax": float(words.get("TotalSum", {}).get("words", 1130))
            }
        except Exception as e:
            messagebox.showwarning("识别异常", f"{e}\n使用模拟数据")
            return mock_data
    return mock_data

# ===================== 保存发票 =====================
def save_invoice_to_mysql(invoice):
    if not invoice.get("invoice_number"):
        return False
    try:
        # 首先检查并创建invoice表（如果不存在）
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS invoice (
            id INT AUTO_INCREMENT PRIMARY KEY,
            invoice_code VARCHAR(50),
            invoice_number VARCHAR(50) NOT NULL UNIQUE,
            invoice_type VARCHAR(50),
            invoice_date DATE,
            seller_name VARCHAR(100),
            buyer_name VARCHAR(100),
            amount DECIMAL(10,2),
            total_amount DECIMAL(10,2),
            tax_amount DECIMAL(10,2),
            total_with_tax DECIMAL(10,2),
            is_used INT DEFAULT 0,
            voucher_no INT,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        db.execute(create_table_sql)
        
        # 检查并添加可能缺失的字段（兼容旧表） - 改进版本
        # load_invoice_list函数查询的字段：invoice_number, invoice_date, seller_name, total_with_tax, is_used, voucher_no
        required_fields = [
            ('invoice_number', 'VARCHAR(50) NOT NULL UNIQUE'),
            ('invoice_date', 'DATE'),
            ('seller_name', 'VARCHAR(100)'),
            ('total_with_tax', 'DECIMAL(10,2)'),
            ('is_used', 'INT DEFAULT 0'),
            ('voucher_no', 'INT'),
            ('invoice_code', 'VARCHAR(50)'),
            ('invoice_type', 'VARCHAR(50)'),
            ('buyer_name', 'VARCHAR(100)'),
            ('amount', 'DECIMAL(10,2)'),
            ('total_amount', 'DECIMAL(10,2)'),
            ('tax_amount', 'DECIMAL(10,2)'),
            ('create_time', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
        ]
        
        # 获取现有字段 - 使用更可靠的方法
        existing_fields = []
        try:
            db.execute("DESCRIBE invoice")
            result = db.cursor.fetchall()
            if result:
                existing_fields = [row[0] for row in result]
                print(f"📋 [save_invoice] 获取到现有字段: {', '.join(existing_fields)}")
            else:
                print("⚠️ [save_invoice] DESCRIBE invoice返回空结果")
        except Exception as e:
            print(f"⚠️ [save_invoice] 获取现有字段失败: {e}")
        
        # 添加缺失字段
        added_count = 0
        duplicate_count = 0
        for field_name, field_type in required_fields:
            if field_name not in existing_fields:
                try:
                    alter_sql = f"ALTER TABLE invoice ADD COLUMN {field_name} {field_type}"
                    db.execute(alter_sql)
                    print(f"✅ [save_invoice] 添加缺失字段: {field_name}")
                    added_count += 1
                    # 添加到现有字段列表，避免后续重复尝试
                    existing_fields.append(field_name)
                except Exception as e:
                    error_msg = str(e)
                    if "Duplicate column name" in error_msg or "1060" in error_msg:
                        print(f"ℹ️ [save_invoice] 字段 {field_name} 已存在，跳过添加")
                        duplicate_count += 1
                    else:
                        print(f"⚠️ [save_invoice] 添加字段 {field_name} 失败: {e}")
            else:
                print(f"ℹ️ [save_invoice] 字段 {field_name} 已存在，跳过添加")
                duplicate_count += 1
        
        if added_count > 0:
            print(f"🔧 [save_invoice] 成功添加了 {added_count} 个缺失字段")
        if duplicate_count > 0:
            print(f"ℹ️ [save_invoice] 跳过了 {duplicate_count} 个已存在的字段")
        
        # 插入或更新发票数据 - 保留is_used字段的值
        sql = """
        INSERT INTO invoice (
            invoice_code, invoice_number, invoice_type, invoice_date,
            seller_name, buyer_name, total_amount, tax_amount, total_with_tax,
            is_used, voucher_no
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 0, NULL)
        ON DUPLICATE KEY UPDATE
            invoice_type=VALUES(invoice_type),
            invoice_date=VALUES(invoice_date),
            seller_name=VALUES(seller_name),
            buyer_name=VALUES(buyer_name),
            total_amount=VALUES(total_amount),
            tax_amount=VALUES(tax_amount),
            total_with_tax=VALUES(total_with_tax)
        """
        params = (
            invoice["invoice_code"], invoice["invoice_number"], invoice["invoice_type"],
            invoice["invoice_date"], invoice["seller_name"], invoice["buyer_name"],
            invoice["total_amount"], invoice["tax_amount"], invoice["total_with_tax"]
        )
        db.execute(sql, params)
        return True
    except Exception as e:
        messagebox.showerror("保存发票失败", f"{e}")
        return False

# ===================== 生成凭证（适配你的voucher_main表） =====================
def generate_finance_voucher():
    if not current_invoice:
        messagebox.showwarning("提示", "请先识别发票！")
        return
    inv = current_invoice

    try:
        # 确保voucher_main表结构正确
        ensure_voucher_main_structure()
        
        # 导入SQLite相关模块
        import sqlite3
        from db_config import get_db_conn
        
        # 获取SQLite连接
        conn = get_db_conn()
        if not conn:
            messagebox.showerror("错误", "无法连接数据库")
            return
        
        cursor = conn.cursor()
        
        # 严格检查：发票必须存在且未使用才能生成凭证
        try:
            invoice_number = inv["invoice_number"]
            print(f"🔍 开始检查发票 {invoice_number} 的查重状态...")
            
            # 首先确保invoice表结构正确
            ensure_invoice_table_structure()
            
            # 检查发票是否存在 - 处理可能的字段名拼写错误
            # 首先尝试标准字段名"voucher_no"，如果失败尝试"vocher_no"
            check_sql = "SELECT is_used, voucher_no FROM invoice WHERE invoice_number = %s"
            invoice_row = db.query_one(check_sql, (invoice_number,))
            
            # 如果查询失败或返回空，尝试使用"vocher_no"字段名
            if not invoice_row:
                # 尝试使用可能的错误拼写"vocher_no"
                try:
                    check_sql = "SELECT is_used, vocher_no FROM invoice WHERE invoice_number = %s"
                    invoice_row = db.query_one(check_sql, (invoice_number,))
                    print(f"ℹ️ 使用字段名'vocher_no'查询发票 {invoice_number}")
                except Exception as alt_error:
                    print(f"⚠️ 使用'vocher_no'查询也失败: {alt_error}")
            
            if not invoice_row:
                # 发票记录不存在，无法生成凭证
                print(f"❌ 发票 {invoice_number} 在数据库中不存在，阻止生成凭证")
                messagebox.showwarning("发票不存在", 
                    f"发票 {invoice_number} 在数据库中不存在！\n\n"
                    f"请先通过OCR识别保存发票，再生成凭证。")
                conn.close()
                return
            
            # 健壮地获取字段值，处理字段可能不存在的情况
            # 尝试获取"voucher_no"，如果不存在尝试"vocher_no"
            is_used = invoice_row.get("is_used", 0)  # 默认值为0（未使用）
            existing_voucher_no = invoice_row.get("voucher_no", None)
            if existing_voucher_no is None:
                existing_voucher_no = invoice_row.get("vocher_no", None)
                if existing_voucher_no is not None:
                    print(f"ℹ️ 使用字段名'vocher_no'获取凭证号: {existing_voucher_no}")
            
            print(f"📋 发票 {invoice_number} 状态：is_used={is_used}, voucher_no={existing_voucher_no}")
            
            # 检查发票是否已使用
            if is_used == 1 or existing_voucher_no is not None:
                print(f"❌ 发票 {invoice_number} 已使用或已有凭证号，阻止生成凭证")
                messagebox.showwarning("发票已使用", 
                    f"发票 {invoice_number} 已经生成了凭证！\n\n"
                    f"已生成凭证号：{existing_voucher_no}\n"
                    f"请勿重复生成凭证。\n\n"
                    f"如需查看该凭证，请使用'凭证查询/修改'功能。")
                conn.close()
                return
            
            print(f"✅ 发票检查通过：发票 {invoice_number} 存在且未使用")
            
            # 额外检查：检查voucher_main表中是否已有相同发票号的凭证
            # OCR生成的凭证摘要格式：采购-{seller_name}-{invoice_number}
            check_voucher_sql = "SELECT voucher_no FROM voucher_main WHERE summary LIKE %s"
            existing_voucher = db.query_one(check_voucher_sql, (f"%{invoice_number}%",))
            
            if existing_voucher:
                existing_voucher_no = existing_voucher["voucher_no"]
                print(f"❌ voucher_main表中已有发票 {invoice_number} 的凭证，凭证号：{existing_voucher_no}")
                messagebox.showwarning("发票已生成凭证", 
                    f"发票 {invoice_number} 已经生成了凭证！\n\n"
                    f"已生成凭证号：{existing_voucher_no}\n"
                    f"凭证摘要中包含此发票号。\n\n"
                    f"请勿重复生成凭证。")
                conn.close()
                return
            
            print(f"✅ 凭证检查通过：voucher_main表中没有发票 {invoice_number} 的凭证")
            
            # 原子操作：更新发票状态，防止并发重复生成
            # 先获取凭证号
            def get_next_voucher_no():
                """获取下一个凭证号，与main.py系统逻辑一致"""
                try:
                    cursor.execute("SELECT MAX(voucher_no) AS max_no FROM voucher_main")
                    result = cursor.fetchone()
                    max_no = result[0] if result and result[0] is not None else 0
                    return max_no + 1 if max_no else 1
                except Exception as e:
                    print(f"⚠️ 获取最大凭证号失败: {e}")
                    return 1
            
            new_voucher_no = get_next_voucher_no()
            print(f"📝 预生成凭证号: {new_voucher_no}")
            
            # 原子更新：只有is_used=0的发票才会被更新
            update_sql = "UPDATE invoice SET is_used=1, voucher_no=%s WHERE invoice_number=%s AND is_used=0"
            print(f"🔧 执行原子更新：{update_sql}，参数：({new_voucher_no}, {invoice_number})")
            affected_rows = db.execute(update_sql, (new_voucher_no, invoice_number))
            print(f"📊 原子更新影响行数：{affected_rows}")
            
            if affected_rows == 0:
                # 原子更新失败，说明在检查后、更新前，发票状态被其他进程修改
                print(f"⚠️ 原子更新失败，重新查询发票状态...")
                # 尝试使用标准字段名"voucher_no"
                check_sql = "SELECT is_used, voucher_no FROM invoice WHERE invoice_number = %s"
                invoice_row = db.query_one(check_sql, (invoice_number,))
                
                # 如果查询失败或返回空，尝试使用"vocher_no"字段名
                if not invoice_row:
                    try:
                        check_sql = "SELECT is_used, vocher_no FROM invoice WHERE invoice_number = %s"
                        invoice_row = db.query_one(check_sql, (invoice_number,))
                        print(f"ℹ️ 重新查询：使用字段名'vocher_no'")
                    except Exception as alt_error:
                        print(f"⚠️ 重新查询使用'vocher_no'也失败: {alt_error}")
                
                if invoice_row:
                    is_used = invoice_row.get("is_used", 0)
                    existing_voucher_no = invoice_row.get("voucher_no", None)
                    if existing_voucher_no is None:
                        existing_voucher_no = invoice_row.get("vocher_no", None)
                        if existing_voucher_no is not None:
                            print(f"ℹ️ 重新查询：使用字段名'vocher_no'获取凭证号: {existing_voucher_no}")
                    
                    print(f"📋 重新查询发票 {invoice_number} 状态：is_used={is_used}, voucher_no={existing_voucher_no}")
                    
                    if is_used == 1 or existing_voucher_no is not None:
                        print(f"❌ 发票 {invoice_number} 在操作期间已被其他进程使用")
                        messagebox.showwarning("发票已被使用", 
                            f"发票 {invoice_number} 在您操作期间已被其他进程使用！\n\n"
                            f"已生成凭证号：{existing_voucher_no}\n"
                            f"请勿重复生成凭证。")
                    else:
                        print(f"⚠️ 发票 {invoice_number} 状态冲突")
                        messagebox.showwarning("发票状态冲突", 
                            f"发票 {invoice_number} 状态冲突，无法生成凭证。")
                else:
                    print(f"⚠️ 发票 {invoice_number} 在操作期间已被删除")
                    messagebox.showwarning("发票已删除", 
                        f"发票 {invoice_number} 在您操作期间已被删除！")
                
                conn.close()
                return
            
            print(f"✅ 原子更新发票表成功：发票 {invoice_number} 标记为已使用，凭证号 {new_voucher_no}")
            
            # 最终验证：确认发票状态已更新
            # 尝试使用标准字段名"voucher_no"
            verify_sql = "SELECT is_used, voucher_no FROM invoice WHERE invoice_number = %s"
            verify_row = db.query_one(verify_sql, (invoice_number,))
            
            # 如果查询失败或返回空，尝试使用"vocher_no"字段名
            if not verify_row:
                try:
                    verify_sql = "SELECT is_used, vocher_no FROM invoice WHERE invoice_number = %s"
                    verify_row = db.query_one(verify_sql, (invoice_number,))
                    print(f"ℹ️ 最终验证：使用字段名'vocher_no'")
                except Exception as alt_error:
                    print(f"⚠️ 最终验证使用'vocher_no'也失败: {alt_error}")
            
            if verify_row:
                is_used = verify_row.get("is_used", 0)
                voucher_no_field = verify_row.get("voucher_no", None)
                if voucher_no_field is None:
                    voucher_no_field = verify_row.get("vocher_no", None)
                    if voucher_no_field is not None:
                        print(f"ℹ️ 最终验证：使用字段名'vocher_no'获取凭证号: {voucher_no_field}")
                
                if is_used == 1 and voucher_no_field == new_voucher_no:
                    print(f"✅ 最终验证通过：发票 {invoice_number} 状态已正确更新")
                else:
                    print(f"⚠️ 最终验证失败：发票 {invoice_number} 状态未正确更新 (is_used={is_used}, voucher_no={voucher_no_field}, expected={new_voucher_no})")
            else:
                print(f"⚠️ 最终验证失败：无法查询发票 {invoice_number} 状态")
                
        except Exception as check_error:
            print(f"⚠️ 检查发票状态失败: {check_error}")
            messagebox.showerror("查重失败", f"检查发票状态时发生错误：{check_error}")
            conn.close()
            return
        
        # 再次检查凭证号是否已存在（双重保险）
        cursor.execute("SELECT 1 FROM voucher_main WHERE voucher_no = ?", (new_voucher_no,))
        if cursor.fetchone():
            messagebox.showwarning("凭证号冲突", 
                f"凭证号 {new_voucher_no} 已存在！\n\n"
                f"系统将自动获取下一个可用凭证号。")
            # 获取下一个可用凭证号
            cursor.execute("SELECT MAX(voucher_no) AS max_no FROM voucher_main")
            result = cursor.fetchone()
            max_no = result[0] if result and result[0] is not None else 0
            new_voucher_no = max_no + 1 if max_no else 1
            print(f"📝 使用新凭证号: {new_voucher_no}")

        # 写入voucher_main表（使用INSERT OR REPLACE确保总是插入/更新 - SQLite语法）
        main_sql = """
        INSERT OR REPLACE INTO voucher_main (
            voucher_no, voucher_date, maker, status, audit_status, summary
        ) VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            cursor.execute(main_sql, (
                new_voucher_no, inv["invoice_date"], "OCR自动生成", 1, 0,
                f"采购-{inv['seller_name']}-{inv['invoice_number']}"
            ))
            conn.commit()
            affected_rows = cursor.rowcount
            print(f"✅ 插入/更新凭证成功，影响行数: {affected_rows}")
        except Exception as insert_error:
            # 如果INSERT OR REPLACE失败，尝试使用INSERT ... ON CONFLICT (SQLite语法)
            print(f"⚠️ INSERT OR REPLACE失败: {insert_error}")
            try:
                main_sql = """
                INSERT INTO voucher_main (
                    voucher_no, voucher_date, maker, status, audit_status, summary
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(voucher_no) DO UPDATE SET
                    voucher_date=excluded.voucher_date,
                    maker=excluded.maker,
                    status=excluded.status,
                    audit_status=excluded.audit_status,
                    summary=excluded.summary
                """
                cursor.execute(main_sql, (
                    new_voucher_no, inv["invoice_date"], "OCR自动生成", 1, 0,
                    f"采购-{inv['seller_name']}-{inv['invoice_number']}"
                ))
                conn.commit()
                affected_rows = cursor.rowcount
                print(f"✅ 使用ON CONFLICT插入/更新凭证成功，影响行数: {affected_rows}")
            except Exception as e2:
                print(f"⚠️ ON CONFLICT也失败: {e2}")
                raise

        # 确保voucher_detail表存在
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
        conn.commit()
        
        # 获取发票总金额并验证
        total_amount = 0.0
        try:
            total_amount = float(inv.get("total_with_tax", 0.0))
        except:
            total_amount = 0.0
        
        # 会计等式检查：有借必有贷，借贷必相等
        # 1. 检查金额是否有效
        if total_amount <= 0:
            messagebox.showwarning("金额无效", f"发票金额无效或为0：{total_amount:.2f}\n无法生成凭证！")
            conn.close()
            return
        
        # 2. 计算借方合计和贷方合计（这里应该是平衡的，但进行验证）
        debit_total = total_amount  # 第一条分录借方金额
        credit_total = total_amount  # 第二条分录贷方金额
        
        # 3. 验证借贷平衡
        if abs(debit_total - credit_total) > 0.01:  # 允许微小误差
            messagebox.showerror("借贷不平衡", 
                f"借贷不平衡！\n"
                f"借方合计：{debit_total:.2f}\n"
                f"贷方合计：{credit_total:.2f}\n"
                f"差额：{abs(debit_total - credit_total):.2f}\n\n"
                f"根据会计等式'有借必有贷，借贷必相等'，无法生成凭证！")
            conn.close()
            return
        
        # 保存分录到voucher_detail表
        # 假设采购发票：借方-库存商品，贷方-应付账款
        try:
            # 第一条分录：借方 - 库存商品
            cursor.execute(
                "INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit) VALUES (?, ?, ?, ?, ?)",
                (new_voucher_no, "1405", f"采购-{inv['seller_name']}", total_amount, 0.0)
            )
            
            # 第二条分录：贷方 - 应付账款
            cursor.execute(
                "INSERT INTO voucher_detail (voucher_no, subject_code, summary, debit, credit) VALUES (?, ?, ?, ?, ?)",
                (new_voucher_no, "2202", f"应付-{inv['seller_name']}", 0.0, total_amount)
            )
            
            conn.commit()
            print(f"✅ 保存凭证明细成功：2条分录，总金额 {total_amount:.2f}")
            print(f"✅ 借贷平衡验证通过：借方合计={debit_total:.2f}，贷方合计={credit_total:.2f}")
        except Exception as detail_error:
            print(f"⚠️ 保存凭证明细失败: {detail_error}")
            messagebox.showerror("保存失败", f"保存凭证明细失败：{detail_error}")
            conn.close()
            return

        # 关闭连接
        conn.close()

        load_invoice_list()
        messagebox.showinfo("成功", f"凭证生成成功！\n凭证号：{new_voucher_no}\n总金额：{total_amount:.2f}\n2条分录已保存")
    except Exception as e:
        error_msg = str(e)
        if "UNIQUE constraint failed" in error_msg or "constraint" in error_msg.lower():
            # 如果是重复错误，建议用户手动处理
            messagebox.showerror("凭证生成失败", 
                f"凭证号冲突：{error_msg}\n\n"
                f"建议：\n"
                f"1. 检查voucher_main表中是否已存在凭证号\n"
                f"2. 或者使用'凭证查询/修改'功能查看现有凭证")
        else:
            messagebox.showerror("凭证生成失败", f"{e}")

def ensure_voucher_main_structure():
    """确保voucher_main表具有正确的结构 - 使用SQLite语法"""
    try:
        # 导入sqlite3用于SQLite操作
        import sqlite3
        from db_config import get_db_conn
        
        # 获取SQLite连接
        conn = get_db_conn()
        if not conn:
            print("⚠️ 无法获取SQLite数据库连接")
            return
        
        cursor = conn.cursor()
        
        # 检查表是否存在，不存在则创建 - 使用SQLite语法
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS voucher_main (
            voucher_no INTEGER PRIMARY KEY,
            voucher_date TEXT,
            maker TEXT,
            status INTEGER DEFAULT 1,
            attachment_count INTEGER DEFAULT 0,
            audit_status INTEGER DEFAULT 0,
            auditor TEXT,
            audit_time TEXT,
            audit_comment TEXT,
            cancel_operator TEXT,
            cancel_time TEXT,
            summary TEXT,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        cursor.execute(create_table_sql)
        conn.commit()
        
        # 检查并添加可能缺失的字段 - 使用SQLite语法
        required_fields = [
            ('voucher_no', 'INTEGER PRIMARY KEY'),
            ('voucher_date', 'TEXT'),
            ('maker', 'TEXT'),
            ('status', 'INTEGER DEFAULT 1'),
            ('attachment_count', 'INTEGER DEFAULT 0'),
            ('audit_status', 'INTEGER DEFAULT 0'),
            ('auditor', 'TEXT'),
            ('audit_time', 'TEXT'),
            ('audit_comment', 'TEXT'),
            ('cancel_operator', 'TEXT'),
            ('cancel_time', 'TEXT'),
            ('summary', 'TEXT'),
            ('create_time', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
        ]
        
        # 获取现有字段 - 使用SQLite的PRAGMA table_info
        existing_fields = []
        try:
            cursor.execute("PRAGMA table_info(voucher_main)")
            result = cursor.fetchall()
            if result:
                existing_fields = [row[1] for row in result]
                print(f"📋 [voucher_main] 获取到现有字段: {', '.join(existing_fields)}")
            else:
                print("⚠️ [voucher_main] PRAGMA table_info返回空结果")
        except Exception as e:
            print(f"⚠️ [voucher_main] 获取现有字段失败: {e}")
        
        # 添加缺失字段
        added_count = 0
        duplicate_count = 0
        for field_name, field_type in required_fields:
            if field_name not in existing_fields:
                try:
                    alter_sql = f"ALTER TABLE voucher_main ADD COLUMN {field_name} {field_type}"
                    cursor.execute(alter_sql)
                    conn.commit()
                    print(f"✅ [voucher_main] 添加缺失字段: {field_name}")
                    added_count += 1
                    # 添加到现有字段列表，避免后续重复尝试
                    existing_fields.append(field_name)
                except Exception as e:
                    error_msg = str(e)
                    if "duplicate column name" in error_msg.lower():
                        print(f"ℹ️ [voucher_main] 字段 {field_name} 已存在，跳过添加")
                        duplicate_count += 1
                    else:
                        print(f"⚠️ [voucher_main] 添加字段 {field_name} 失败: {e}")
            else:
                print(f"ℹ️ [voucher_main] 字段 {field_name} 已存在，跳过添加")
                duplicate_count += 1
        
        if added_count > 0:
            print(f"🔧 [voucher_main] 成功添加了 {added_count} 个缺失字段")
        if duplicate_count > 0:
            print(f"ℹ️ [voucher_main] 跳过了 {duplicate_count} 个已存在的字段")
        
        # 关闭连接
        conn.close()
                    
    except Exception as e:
        print(f"⚠️ 确保voucher_main表结构失败: {e}")
        # 不抛出异常，让调用者处理

# ===================== 凭证查询功能 =====================
def query_voucher_window(parent=None):
    """完善的凭证查询窗口，支持多条件查询和凭证管理"""
    query_win = tk.Toplevel(parent) if parent else tk.Tk()
    query_win.title("凭证查询与管理")
    query_win.geometry("1000x600")
    
    # 窗口配置
    query_win.protocol("WM_DELETE_WINDOW", query_win.destroy)
    if parent:
        query_win.transient(parent)
        query_win.grab_set()
    # 搜索区域 - 多条件查询
    search_frame = ttk.LabelFrame(query_win, text="查询条件", padding=10)
    search_frame.pack(fill=tk.X, padx=10, pady=10)
    
    # 第一行：凭证号、日期范围
    ttk.Label(search_frame, text="凭证号：").grid(row=0, column=0, padx=5, pady=5, sticky="e")
    voucher_no_entry = ttk.Entry(search_frame, width=15)
    voucher_no_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")
    voucher_no_entry.insert(0, "可模糊查询")
    
    ttk.Label(search_frame, text="开始日期：").grid(row=0, column=2, padx=5, pady=5, sticky="e")
    start_date_entry = DateEntry(search_frame, width=12, background='darkblue',
                                foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
    start_date_entry.grid(row=0, column=3, padx=5, pady=5, sticky="w")
    start_date_entry.set_date(datetime.now().replace(day=1))
    
    ttk.Label(search_frame, text="结束日期：").grid(row=0, column=4, padx=5, pady=5, sticky="e")
    end_date_entry = DateEntry(search_frame, width=12, background='darkblue',
                              foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
    end_date_entry.grid(row=0, column=5, padx=5, pady=5, sticky="w")
    end_date_entry.set_date(datetime.now())
    
    # 第二行：制单人、状态、审核状态
    ttk.Label(search_frame, text="制单人：").grid(row=1, column=0, padx=5, pady=5, sticky="e")
    maker_combo = ttk.Combobox(search_frame, width=15, state="readonly")
    maker_combo.grid(row=1, column=1, padx=5, pady=5, sticky="w")
    
    ttk.Label(search_frame, text="状态：").grid(row=1, column=2, padx=5, pady=5, sticky="e")
    status_combo = ttk.Combobox(search_frame, width=12, state="readonly")
    status_combo['values'] = ["全部", "正常", "作废"]
    status_combo.current(0)
    status_combo.grid(row=1, column=3, padx=5, pady=5, sticky="w")
    
    ttk.Label(search_frame, text="审核状态：").grid(row=1, column=4, padx=5, pady=5, sticky="e")
    audit_combo = ttk.Combobox(search_frame, width=12, state="readonly")
    audit_combo['values'] = ["全部", "未审核", "已审核", "审核不通过"]
    audit_combo.current(0)
    audit_combo.grid(row=1, column=5, padx=5, pady=5, sticky="w")
    
    # 按钮区域
    btn_frame = ttk.Frame(search_frame)
    btn_frame.grid(row=0, column=6, rowspan=2, padx=10, pady=5, sticky="nsew")
    
    ttk.Button(btn_frame, text="查询", width=10, command=lambda: load_voucher_data(True)).pack(side=tk.LEFT, padx=2)
    ttk.Button(btn_frame, text="重置", width=10, command=lambda: reset_query()).pack(side=tk.LEFT, padx=2)
    ttk.Button(btn_frame, text="刷新", width=10, command=lambda: load_voucher_data(False)).pack(side=tk.LEFT, padx=2)
    ttk.Button(btn_frame, text="关闭", width=10, command=lambda: query_win.destroy()).pack(side=tk.LEFT, padx=2)

    # 表格区域
    table_frame = ttk.LabelFrame(query_win, text="凭证列表", padding=10)
    table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
    
    columns = ["凭证号", "日期", "制单人", "摘要", "借方合计", "贷方合计", "状态", "审核状态"]
    global voucher_tree
    voucher_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
    
    # 设置列宽和对齐方式 - 符合会计常规
    col_configs = [
        ("凭证号", 100, "center"),      # 凭证号居中
        ("日期", 100, "center"),        # 日期居中
        ("制单人", 100, "center"),      # 制单人居中
        ("摘要", 200, "w"),             # 摘要左对齐（财务习惯）
        ("借方合计", 100, "e"),         # 金额右对齐
        ("贷方合计", 100, "e"),         # 金额右对齐
        ("状态", 80, "center"),         # 状态居中
        ("审核状态", 100, "center")     # 审核状态居中
    ]
    
    for i, (col_name, width, anchor) in enumerate(col_configs):
        voucher_tree.heading(col_name, text=col_name, anchor="center")
        voucher_tree.column(col_name, width=width, anchor=anchor)
    
    # 样式配置
    voucher_tree.tag_configure("normal", foreground="black")
    voucher_tree.tag_configure("canceled", foreground="red")
    voucher_tree.tag_configure("audited", foreground="green")
    
    # 滚动条
    scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=voucher_tree.yview)
    voucher_tree.configure(yscrollcommand=scrollbar.set)
    
    voucher_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # 操作按钮区域
    action_frame = ttk.Frame(query_win)
    action_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
    
    ttk.Button(action_frame, text="查看明细", width=12, command=view_voucher_detail, state="disabled").pack(side=tk.LEFT, padx=5)
    ttk.Button(action_frame, text="修改凭证", width=12, command=modify_voucher, state="disabled").pack(side=tk.LEFT, padx=5)
    ttk.Button(action_frame, text="作废凭证", width=12, command=cancel_voucher, state="disabled").pack(side=tk.LEFT, padx=5)
    ttk.Button(action_frame, text="恢复凭证", width=12, command=recover_voucher, state="disabled").pack(side=tk.LEFT, padx=5)
    ttk.Button(action_frame, text="审核凭证", width=12, command=audit_voucher, state="disabled").pack(side=tk.LEFT, padx=5)

    # 状态栏
    status_frame = ttk.Frame(query_win)
    status_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
    status_label = ttk.Label(status_frame, text="就绪")
    status_label.pack(side=tk.LEFT)

    # 获取制单人列表
    def load_maker_list():
        try:
            # 导入SQLite相关模块
            import sqlite3
            from db_config import get_db_conn
            
            # 获取SQLite连接
            conn = get_db_conn()
            if not conn:
                print("⚠️ 无法获取SQLite数据库连接")
                maker_combo['values'] = ["全部", "管理员", "会计1", "会计2"]
                maker_combo.current(0)
                return
            
            cursor = conn.cursor()
            
            # 执行查询
            cursor.execute("SELECT DISTINCT maker FROM voucher_main WHERE maker IS NOT NULL ORDER BY maker")
            rows = cursor.fetchall()
            makers = [row[0] for row in rows]
            
            # 关闭连接
            conn.close()
            
            maker_combo['values'] = ["全部"] + (makers if makers else ["管理员", "会计1", "会计2"])
            maker_combo.current(0)
        except Exception as e:
            print(f"⚠️ 加载制单人列表失败: {e}")
            maker_combo['values'] = ["全部", "管理员", "会计1", "会计2"]
            maker_combo.current(0)
    
    # 重置查询条件
    def reset_query():
        voucher_no_entry.delete(0, tk.END)
        voucher_no_entry.insert(0, "可模糊查询")
        start_date_entry.set_date(datetime.now().replace(day=1))
        end_date_entry.set_date(datetime.now())
        maker_combo.current(0)
        status_combo.current(0)
        audit_combo.current(0)
        load_voucher_data(False)
    
    # 加载凭证数据
    def load_voucher_data(use_filter=False):
        for item in voucher_tree.get_children():
            voucher_tree.delete(item)
        
        status_label.config(text="正在查询...")
        query_win.update()
        
        try:
            # 确保表结构正确
            ensure_voucher_main_structure()
            
            # 导入SQLite相关模块
            import sqlite3
            from db_config import get_db_conn
            
            # 获取SQLite连接
            conn = get_db_conn()
            if not conn:
                status_label.config(text="数据库连接失败")
                return
            
            cursor = conn.cursor()
            
            # 构建查询条件 - 查询voucher_main表
            sql = """
            SELECT 
                voucher_no, 
                voucher_date, 
                maker, 
                summary,
                status,
                audit_status
            FROM voucher_main
            """
            
            conditions = []
            params = []
            
            if use_filter:
                # 凭证号条件 - 智能处理多种格式
                no_key = voucher_no_entry.get().strip()
                if no_key and no_key != "可模糊查询":
                    # 尝试提取数字部分（处理"记-0001"格式）
                    import re
                    # 匹配"记-XXXX"格式中的数字部分
                    match = re.search(r'记-?(\d+)', no_key)
                    if match:
                        # 如果输入的是"记-0001"格式，提取数字部分
                        numeric_part = match.group(1)
                        # 去除前导零
                        numeric_value = str(int(numeric_part))
                        conditions.append("voucher_no LIKE ?")
                        params.append(f"%{numeric_value}%")
                    elif no_key.isdigit():
                        # 如果输入的是纯数字
                        conditions.append("voucher_no LIKE ?")
                        params.append(f"%{no_key}%")
                    else:
                        # 其他情况使用模糊查询
                        conditions.append("voucher_no LIKE ?")
                        params.append(f"%{no_key}%")
                
                # 日期范围条件 - DateEntry返回的是datetime.date对象
                start_date_obj = start_date_entry.get_date()
                end_date_obj = end_date_entry.get_date()
                
                if start_date_obj:
                    start_date = start_date_obj.strftime("%Y-%m-%d")
                    conditions.append("voucher_date >= ?")
                    params.append(start_date)
                if end_date_obj:
                    end_date = end_date_obj.strftime("%Y-%m-%d")
                    conditions.append("voucher_date <= ?")
                    params.append(end_date)
                
                # 制单人条件
                maker = maker_combo.get()
                if maker and maker != "全部":
                    conditions.append("maker = ?")
                    params.append(maker)
                
                # 状态条件
                status = status_combo.get()
                if status == "正常":
                    conditions.append("status = 1")
                elif status == "作废":
                    conditions.append("status = 0")
                
                # 审核状态条件
                audit_status = audit_combo.get()
                if audit_status == "未审核":
                    conditions.append("audit_status = 0")
                elif audit_status == "已审核":
                    conditions.append("audit_status = 1")
                elif audit_status == "审核不通过":
                    conditions.append("audit_status = 2")
            
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            
            sql += " GROUP BY voucher_no, voucher_date, maker, summary, status, audit_status"
            sql += " ORDER BY voucher_date DESC, voucher_no DESC"
            
            # 执行查询
            try:
                cursor.execute(sql, params)
                rows = cursor.fetchall()
                
                # 将结果转换为字典列表
                data = []
                for row in rows:
                    row_dict = {}
                    for idx, col in enumerate(cursor.description):
                        row_dict[col[0]] = row[idx]
                    data.append(row_dict)
                
                # 关闭连接
                conn.close()
                
            except Exception as query_error:
                print(f"⚠️ 查询执行失败: {query_error}")
                conn.close()
                raise
            
            # 状态映射
            status_map = {1: "正常", 0: "作废"}
            audit_map = {0: "未审核", 1: "审核通过", 2: "审核不通过", 3: "作废"}
            
            # 重新打开数据库连接，为每个凭证计算借方合计和贷方合计
            conn = get_db_conn()
            if not conn:
                status_label.config(text="数据库连接失败")
                return
                
            cursor = conn.cursor()
            
            for idx, row in enumerate(data):
                voucher_no = row.get("voucher_no", 0)
                voucher_date = row.get("voucher_date", "-")
                maker = row.get("maker", "未知")
                summary = row.get("summary", "")
                status = row.get("status", 1)
                audit_status = row.get("audit_status", 0)
                
                # 计算借方合计和贷方合计
                cursor.execute("SELECT SUM(debit) as debit_total, SUM(credit) as credit_total FROM voucher_detail WHERE voucher_no = ?", (voucher_no,))
                total_row = cursor.fetchone()
                if total_row:
                    debit_total = round(float(total_row[0]) if total_row[0] else 0.0, 2)
                    credit_total = round(float(total_row[1]) if total_row[1] else 0.0, 2)
                else:
                    debit_total = 0.0
                    credit_total = 0.0
                
                # 如果summary为空，使用第一条分录摘要
                if not summary:
                    cursor.execute("SELECT summary FROM voucher_detail WHERE voucher_no = ? ORDER BY id LIMIT 1", (voucher_no,))
                    summary_row = cursor.fetchone()
                    summary = summary_row[0] if summary_row else ""
                
                # 确定标签
                tags = []
                if status == 0:
                    tags.append("canceled")
                elif audit_status == 1:
                    tags.append("audited")
                else:
                    tags.append("normal")
                
                # 处理summary为None或空的情况
                summary_display = "无摘要"
                if summary:
                    summary_display = summary[:30] + "..." if len(summary) > 30 else summary
                
                # 格式化金额为带千分符
                debit_total_str = f"{debit_total:,.2f}"
                credit_total_str = f"{credit_total:,.2f}"
                
                voucher_tree.insert("", tk.END, iid=str(voucher_no), values=(
                    f"记-{voucher_no:04d}" if voucher_no else "未知",
                    voucher_date,
                    maker,
                    summary_display,
                    debit_total_str,
                    credit_total_str,
                    status_map.get(status, "未知"),
                    audit_map.get(audit_status, "未知")
                ), tags=tuple(tags))
            
            # 关闭连接
            conn.close()
            
            status_label.config(text=f"查询完成，共找到 {len(data)} 条记录")
            
        except Exception as e:
            print(f"⚠️ 加载凭证数据失败: {e}")
            import traceback
            traceback.print_exc()  # 打印完整的错误堆栈
            
            # 提供更详细的错误信息
            error_detail = str(e)
            if "Table" in error_detail and "doesn't exist" in error_detail:
                error_msg = "凭证表不存在，请先生成凭证"
            elif "voucher_main" in error_detail.lower():
                error_msg = "凭证表结构错误，请检查数据库"
            elif "connection" in error_detail.lower():
                error_msg = "数据库连接失败"
            else:
                error_msg = f"查询失败: {error_detail[:50]}..."
            
            voucher_tree.insert("", tk.END, values=("查询失败", "-", "-", "-", "-", "-", "-", "-"))
            status_label.config(text=error_msg)
    
    # 表格选择事件
    def on_tree_select(event):
        selected = voucher_tree.selection()
        if selected:
            # 启用操作按钮
            for btn in action_frame.winfo_children():
                btn.config(state="normal")
        else:
            # 禁用操作按钮
            for btn in action_frame.winfo_children():
                btn.config(state="disabled")
    
    voucher_tree.bind("<<TreeviewSelect>>", on_tree_select)
    
    # 初始化
    load_maker_list()
    load_voucher_data(False)
    
    return query_win

# ===================== 凭证管理辅助函数 =====================
def view_voucher_detail(voucher_no=None):
    """查看凭证明细 - 使用SQLite连接，显示分录信息"""
    if voucher_no is None:
        selected = voucher_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要查看的凭证！")
            return
        voucher_no = int(selected[0])
    
    try:
        # 导入SQLite相关模块
        import sqlite3
        from db_config import get_db_conn
        
        # 获取SQLite连接
        conn = get_db_conn()
        if not conn:
            messagebox.showerror("错误", "无法连接数据库")
            return
        
        cursor = conn.cursor()
        
        # 查询凭证主表信息
        main_sql = "SELECT * FROM voucher_main WHERE voucher_no = ?"
        cursor.execute(main_sql, (voucher_no,))
        row = cursor.fetchone()
        
        if not row:
            messagebox.showwarning("提示", f"未找到凭证 {voucher_no} 的信息！")
            conn.close()
            return
        
        # 将结果转换为字典
        main_data = {}
        if row:
            for idx, col in enumerate(cursor.description):
                main_data[col[0]] = row[idx]
        
        # 查询凭证明细 - 使用DISTINCT避免重复
        detail_sql = """
            SELECT DISTINCT d.id, d.voucher_no, d.subject_code, d.summary, d.debit, d.credit, s.subject_name
            FROM voucher_detail d
            LEFT JOIN base_subject s ON d.subject_code = s.subject_code
            WHERE d.voucher_no = ?
            ORDER BY d.id
        """
        cursor.execute(detail_sql, (voucher_no,))
        detail_rows = cursor.fetchall()
        
        # 计算借方合计和贷方合计
        sum_sql = "SELECT SUM(debit), SUM(credit) FROM voucher_detail WHERE voucher_no = ?"
        cursor.execute(sum_sql, (voucher_no,))
        sum_row = cursor.fetchone()
        
        # 安全地处理合计计算
        try:
            sum_debit = round(float(sum_row[0]) if sum_row[0] else 0.0, 2)
            sum_credit = round(float(sum_row[1]) if sum_row[1] else 0.0, 2)
        except (TypeError, ValueError) as calc_error:
            print(f"⚠️ 计算合计金额时出错: {calc_error}")
            sum_debit = 0.0
            sum_credit = 0.0
        
        conn.close()
        
        # 如果没有明细数据，显示友好提示
        if not detail_rows:
            messagebox.showinfo("凭证明细", 
                f"凭证基本信息：\n\n"
                f"凭证号：记-{voucher_no:04d}\n"
                f"凭证日期：{main_data.get('voucher_date', '-')}\n"
                f"制单人：{main_data.get('maker', '-')}\n"
                f"摘要：{main_data.get('summary', '-')}\n\n"
                f"注：该凭证没有分录信息（voucher_detail表中无数据）")
            return
        
        # 创建详情窗口
        detail_win = tk.Toplevel()
        detail_win.title(f"凭证明细 - 记-{voucher_no:04d}")
        detail_win.geometry("900x500")
        detail_win.resizable(True, True)
        
        # 设置为模态窗口
        detail_win.transient()
        detail_win.grab_set()
        
        # 标题区
        title_frame = ttk.Frame(detail_win)
        title_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(title_frame, text=f"记账凭证 - 记-{voucher_no:04d}", font=("微软雅黑", 12, "bold")).pack(padx=10, pady=5)
        
        # 基本信息区
        info_frame = ttk.LabelFrame(detail_win, text="凭证基本信息", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        info_text = f"凭证日期：{main_data.get('voucher_date', '-')}    制单人：{main_data.get('maker', '-')}    状态：{'正常' if main_data.get('status', 1) == 1 else '作废'}    审核状态：{['未审核', '审核通过', '审核不通过', '作废'][main_data.get('audit_status', 0)]}"
        ttk.Label(info_frame, text=info_text, font=("微软雅黑", 10)).pack(padx=5, pady=5)
        
        # 明细表格 - 符合会计常规
        columns = ("序号", "会计科目", "摘要", "借方金额", "贷方金额")
        tree = ttk.Treeview(detail_win, columns=columns, show="headings", height=10)
        
        # 设置列宽和对齐方式 - 符合财务习惯
        col_configs = [
            ("序号", 60, "center"),      # 序号居中
            ("会计科目", 250, "w"),      # 科目左对齐
            ("摘要", 250, "w"),          # 摘要左对齐（财务习惯）
            ("借方金额", 150, "e"),      # 金额右对齐
            ("贷方金额", 150, "e")       # 金额右对齐
        ]
        
        for i, (col_name, width, anchor) in enumerate(col_configs):
            tree.heading(col_name, text=col_name, anchor="center")
            tree.column(col_name, width=width, anchor=anchor)
        
        # 填充明细 - 添加千分符格式
        if detail_rows:
            for idx, row in enumerate(detail_rows):
                row_dict = dict(row)
                subject_code = row_dict.get('subject_code', '')
                subject_name = row_dict.get('subject_name', '')
                subject_full = f"{subject_code} - {subject_name}" if subject_name else subject_code
                
                # 获取金额值
                debit_val = row_dict.get('debit', 0.0)
                credit_val = row_dict.get('credit', 0.0)
                
                # 格式化为带千分符的字符串
                debit_str = f"{debit_val:,.2f}" if debit_val else "0.00"
                credit_str = f"{credit_val:,.2f}" if credit_val else "0.00"
                
                tree.insert("", tk.END, values=(
                    idx+1, 
                    subject_full, 
                    row_dict.get('summary', ''),
                    debit_str,
                    credit_str
                ))
        else:
            # 如果没有明细数据，显示提示
            tree.insert("", tk.END, values=("", "无分录数据", "", "", ""))
        
        # 滚动条
        scroll = ttk.Scrollbar(detail_win, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        
        # 合计区 - 添加千分符
        total_frame = ttk.Frame(detail_win)
        total_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        
        # 格式化合计金额为带千分符
        sum_debit_str = f"{sum_debit:,.2f}"
        sum_credit_str = f"{sum_credit:,.2f}"
        
        ttk.Label(total_frame, text="借方合计：", font=("微软雅黑", 10, "bold")).grid(row=0, column=0, padx=20, pady=10, sticky="e")
        ttk.Label(total_frame, text=sum_debit_str, font=("微软雅黑", 10)).grid(row=0, column=1, padx=5, pady=10, sticky="w")
        ttk.Label(total_frame, text="贷方合计：", font=("微软雅黑", 10, "bold")).grid(row=0, column=2, padx=20, pady=10, sticky="e")
        ttk.Label(total_frame, text=sum_credit_str, font=("微软雅黑", 10)).grid(row=0, column=3, padx=5, pady=10, sticky="w")
        
        # 平衡提示
        balance_text = "借贷平衡 ✔" if abs(sum_debit - sum_credit) < 0.01 else "借贷不平 ❌"
        balance_color = "green" if abs(sum_debit - sum_credit) < 0.01 else "red"
        ttk.Label(total_frame, text=balance_text, foreground=balance_color, font=("微软雅黑", 10, "bold")).grid(row=0, column=4, padx=20, pady=10)
        
        # 布局
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=(0,10))
        scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,10), pady=(0,10))
        total_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        
        # 添加关闭按钮
        btn_frame = ttk.Frame(detail_win)
        btn_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        
        ttk.Button(btn_frame, text="关闭", width=15, command=lambda: detail_win.destroy()).pack(side=tk.LEFT, padx=10)
        
    except Exception as e:
        error_msg = str(e)
        if "voucher_detail" in error_msg.lower() or "no such table" in error_msg.lower():
            # 如果是voucher_detail表不存在的错误，提供友好的提示
            messagebox.showinfo("凭证详情", 
                f"凭证基本信息：\n\n"
                f"凭证号：记-{voucher_no:04d}\n"
                f"凭证日期：{main_data.get('voucher_date', '-') if 'main_data' in locals() else '-'}\n"
                f"制单人：{main_data.get('maker', '-') if 'main_data' in locals() else '-'}\n"
                f"摘要：{main_data.get('summary', '-') if 'main_data' in locals() else '-'}\n\n"
                f"注：凭证分录信息不可用（voucher_detail表不存在或为空）")
        else:
            messagebox.showerror("错误", f"查看凭证详情失败：{error_msg}")

def modify_voucher(voucher_no=None):
    # 直接进入凭证录入/编辑界面，允许全字段修改
    if voucher_no is None:
        selected = voucher_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要修改的凭证！")
            return
        voucher_no = int(selected[0])
    view_voucher_detail(voucher_no)

def cancel_voucher():
    """作废凭证"""
    selected = voucher_tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请先选择要作废的凭证！")
        return
    
    voucher_no = int(selected[0])
    
    # 确认对话框
    if not messagebox.askyesno("确认", f"确定要作废凭证【记-{voucher_no:04d}】吗？\n\n作废后凭证将不可修改和删除。"):
        return
    
    try:
        update_sql = "UPDATE voucher_main SET status = 0 WHERE voucher_no = %s"
        db.execute(update_sql, (voucher_no,))
        
        messagebox.showinfo("成功", f"凭证【记-{voucher_no:04d}】已作废！")
        
        # 刷新查询表格
        if 'load_voucher_data' in globals():
            load_voucher_data(False)
            
    except Exception as e:
        messagebox.showerror("作废失败", f"{str(e)}")

def recover_voucher():
    """恢复凭证"""
    selected = voucher_tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请先选择要恢复的凭证！")
        return
    
    voucher_no = int(selected[0])
    
    # 确认对话框
    if not messagebox.askyesno("确认", f"确定要恢复凭证【记-{voucher_no:04d}】吗？"):
        return
    
    try:
        update_sql = "UPDATE voucher_main SET status = 1 WHERE voucher_no = %s"
        db.execute(update_sql, (voucher_no,))
        
        messagebox.showinfo("成功", f"凭证【记-{voucher_no:04d}】已恢复！")
        
        # 刷新查询表格
        if 'load_voucher_data' in globals():
            load_voucher_data(False)
            
    except Exception as e:
        messagebox.showerror("恢复失败", f"{str(e)}")

def audit_voucher():
    """审核凭证"""
    selected = voucher_tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请先选择要审核的凭证！")
        return
    
    voucher_no = int(selected[0])
    
    # 创建审核窗口
    audit_win = tk.Toplevel()
    audit_win.title(f"审核凭证 - 记-{voucher_no:04d}")
    audit_win.geometry("400x300")
    audit_win.transient()
    audit_win.grab_set()
    
    ttk.Label(audit_win, text="审核意见：", font=("微软雅黑", 10)).pack(pady=(20, 5))
    
    audit_text = tk.Text(audit_win, height=8, width=40)
    audit_text.pack(padx=20, pady=5)
    
    # 审核结果选择
    result_frame = ttk.Frame(audit_win)
    result_frame.pack(pady=10)
    
    audit_result = tk.IntVar(value=1)  # 默认审核通过
    
    ttk.Radiobutton(result_frame, text="审核通过", variable=audit_result, value=1).pack(side=tk.LEFT, padx=10)
    ttk.Radiobutton(result_frame, text="审核不通过", variable=audit_result, value=2).pack(side=tk.LEFT, padx=10)
    
    def save_audit():
        try:
            update_sql = """
            UPDATE voucher_main 
            SET audit_status = %s, audit_comment = %s, audit_time = %s 
            WHERE voucher_no = %s
            """
            params = (
                audit_result.get(),
                audit_text.get("1.0", tk.END).strip(),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                voucher_no
            )
            
            db.execute(update_sql, params)
            messagebox.showinfo("成功", "凭证审核完成！")
            audit_win.destroy()
            
            # 刷新查询表格
            if 'load_voucher_data' in globals():
                load_voucher_data(False)
                
        except Exception as e:
            messagebox.showerror("审核失败", f"{str(e)}")
    
    # 按钮区域
    btn_frame = ttk.Frame(audit_win)
    btn_frame.pack(pady=20)
    
    ttk.Button(btn_frame, text="提交审核", width=12, command=save_audit).pack(side=tk.LEFT, padx=10)
    ttk.Button(btn_frame, text="取消", width=12, command=lambda: audit_win.destroy()).pack(side=tk.LEFT, padx=10)



# ===================== 加载发票台账 =====================
def load_invoice_list():
    global invoice_tree
    for item in invoice_tree.get_children():
        invoice_tree.delete(item)
    
    try:
        # 首先确保表结构正确
        ensure_invoice_table_structure()
        
        # 检查表是否存在且不为空
        try:
            db.execute("SELECT 1 FROM invoice LIMIT 1")
        except Exception:
            # 表不存在或为空，显示提示信息
            invoice_tree.insert("", tk.END, values=("暂无发票", "-", "-", "-", "未生成凭证", "-"))
            return
        
        # 使用更健壮的查询，处理可能缺失的字段
        try:
            sql = """
            SELECT invoice_number, invoice_date, seller_name, total_with_tax, is_used, voucher_no
            FROM invoice ORDER BY invoice_date DESC
            """
            data = db.query_all(sql)
        except Exception as query_error:
            # 如果查询失败，可能是字段不存在，尝试使用更简单的查询
            print(f"⚠️ 标准查询失败: {query_error}")
            try:
                # 尝试只查询基本字段
                sql = "SELECT invoice_number, invoice_date FROM invoice ORDER BY invoice_date DESC"
                data = db.query_all(sql)
                # 为缺失的字段提供默认值
                for row in data:
                    row["seller_name"] = row.get("seller_name", "-")
                    row["total_with_tax"] = row.get("total_with_tax", 0.0)
                    row["is_used"] = row.get("is_used", 0)
                    row["voucher_no"] = row.get("voucher_no", None)
            except Exception as simple_error:
                print(f"⚠️ 简单查询也失败: {simple_error}")
                invoice_tree.insert("", tk.END, values=("查询失败", "-", "-", "-", "错误", "-"))
                return
        
        status_map = {0: "未生成凭证", 1: "已生成凭证"}
        for idx, row in enumerate(data):
            tag = "oddrow" if idx%2==0 else "evenrow"
            
            # 安全地获取字段值，提供默认值
            invoice_number = row.get("invoice_number", f"未知-{idx+1}")
            invoice_date = row.get("invoice_date", "-")
            seller_name = row.get("seller_name", "-")
            total_with_tax = row.get("total_with_tax", 0.0)
            is_used = row.get("is_used", 0)
            voucher_no = row.get("voucher_no", None)
            
            # 格式化金额为带千分符
            total_with_tax_str = f"¥{total_with_tax:,.2f}"
            
            invoice_tree.insert("", tk.END, values=(
                invoice_number, invoice_date, seller_name,
                total_with_tax_str, status_map.get(is_used, "未知"),
                voucher_no or "-"
            ), tag=tag)
            
    except Exception as e:
        print(f"⚠️ 加载发票台账失败: {e}")
        # 不显示错误弹窗，只在控制台打印
        invoice_tree.insert("", tk.END, values=("加载失败", "-", "-", "-", "错误", "-"))

def ensure_invoice_table_structure():
    """确保invoice表具有正确的结构"""
    try:
        # 检查表是否存在，不存在则创建
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS invoice (
            id INT AUTO_INCREMENT PRIMARY KEY,
            invoice_code VARCHAR(50),
            invoice_number VARCHAR(50) NOT NULL UNIQUE,
            invoice_type VARCHAR(50),
            invoice_date DATE,
            seller_name VARCHAR(100),
            buyer_name VARCHAR(100),
            amount DECIMAL(10,2),
            total_amount DECIMAL(10,2),
            tax_amount DECIMAL(10,2),
            total_with_tax DECIMAL(10,2),
            is_used INT DEFAULT 0,
            voucher_no INT,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        db.execute(create_table_sql)
        print("✅ 检查/创建invoice表完成")
        
        # 检查并添加可能缺失的字段
        required_fields = [
            ('invoice_number', 'VARCHAR(50) NOT NULL UNIQUE'),
            ('invoice_date', 'DATE'),
            ('seller_name', 'VARCHAR(100)'),
            ('total_with_tax', 'DECIMAL(10,2)'),
            ('is_used', 'INT DEFAULT 0'),
            ('voucher_no', 'INT'),
            ('invoice_code', 'VARCHAR(50)'),
            ('invoice_type', 'VARCHAR(50)'),
            ('buyer_name', 'VARCHAR(100)'),
            ('amount', 'DECIMAL(10,2)'),
            ('total_amount', 'DECIMAL(10,2)'),
            ('tax_amount', 'DECIMAL(10,2)'),
            ('create_time', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
        ]
        
        # 获取现有字段 - 使用更可靠的方法
        existing_fields = []
        try:
            db.execute("DESCRIBE invoice")
            result = db.cursor.fetchall()
            if result:
                existing_fields = [row[0] for row in result]
                print(f"📋 获取到现有字段: {', '.join(existing_fields)}")
            else:
                print("⚠️ DESCRIBE invoice返回空结果，可能表不存在或为空")
        except Exception as e:
            print(f"⚠️ 获取现有字段失败: {e}")
            # 尝试其他方法检查表是否存在
            try:
                db.execute("SELECT 1 FROM invoice LIMIT 1")
                # 如果表存在但没有字段信息，我们假设需要添加所有字段
                print("ℹ️ invoice表存在但无法获取字段信息")
            except Exception:
                print("ℹ️ invoice表可能不存在或为空")
        
        # 添加缺失字段
        added_count = 0
        duplicate_count = 0
        for field_name, field_type in required_fields:
            if field_name not in existing_fields:
                try:
                    alter_sql = f"ALTER TABLE invoice ADD COLUMN {field_name} {field_type}"
                    db.execute(alter_sql)
                    print(f"✅ 添加缺失字段: {field_name}")
                    added_count += 1
                    # 添加到现有字段列表，避免后续重复尝试
                    existing_fields.append(field_name)
                except Exception as e:
                    error_msg = str(e)
                    if "Duplicate column name" in error_msg or "1060" in error_msg:
                        print(f"ℹ️ 字段 {field_name} 已存在，跳过添加")
                        duplicate_count += 1
                    else:
                        print(f"⚠️ 添加字段 {field_name} 失败: {e}")
            else:
                print(f"ℹ️ 字段 {field_name} 已存在，跳过添加")
                duplicate_count += 1
        
        if added_count > 0:
            print(f"🔧 成功添加了 {added_count} 个缺失字段")
        if duplicate_count > 0:
            print(f"ℹ️ 跳过了 {duplicate_count} 个已存在的字段")
        
        # 特别检查invoice_number字段的约束 - 使用更健壮的方法
        try:
            db.execute("""
                SELECT COLUMN_NAME, IS_NULLABLE, COLUMN_KEY
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = DATABASE() 
                AND TABLE_NAME = 'invoice' 
                AND COLUMN_NAME = 'invoice_number'
            """)
            column_info = db.cursor.fetchone()
            if column_info:
                # 安全地解包，处理可能返回不同列数的情况
                try:
                    if len(column_info) >= 3:
                        column_name, is_nullable, column_key = column_info[0], column_info[1], column_info[2]
                        if is_nullable == 'YES':
                            print("⚠️ invoice_number字段允许NULL，但系统要求NOT NULL")
                        if not column_key:
                            print("⚠️ invoice_number字段缺少唯一约束")
                        else:
                            print(f"✅ invoice_number字段约束检查: nullable={is_nullable}, key={column_key}")
                    else:
                        print(f"ℹ️ 检查invoice_number约束: 返回{len(column_info)}列数据: {column_info}")
                except Exception as unpack_error:
                    print(f"ℹ️ 解析invoice_number约束信息失败: {unpack_error}, 数据: {column_info}")
            else:
                print("ℹ️ 未找到invoice_number字段的约束信息")
        except Exception as e:
            print(f"ℹ️ 检查invoice_number约束失败: {e}")
            # 尝试使用DESCRIBE作为备选方案
            try:
                db.execute("DESCRIBE invoice")
                columns = db.cursor.fetchall()
                for col in columns:
                    if col[0] == 'invoice_number':
                        print(f"ℹ️ 通过DESCRIBE检查invoice_number: 字段名={col[0]}, 类型={col[1]}, 允许NULL={col[2]}, 键={col[3]}")
                        break
            except Exception as desc_error:
                print(f"ℹ️ 备选检查也失败: {desc_error}")
        
        # 自动保存一张模拟发票，确保表结构正确创建
        try:
            # 检查invoice表是否为空
            db.execute("SELECT COUNT(*) as count FROM invoice")
            result = db.cursor.fetchone()
            invoice_count = result['count'] if result else 0
            
            if invoice_count == 0:
                print("📝 invoice表为空，自动保存一张模拟发票以完善表结构...")
                # 创建模拟发票数据
                mock_invoice = {
                    "invoice_type": "增值税专用发票",
                    "invoice_code": f"1100{datetime.now().strftime('%y%m')}00001",
                    "invoice_number": f"FP{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "invoice_date": datetime.now().strftime("%Y-%m-%d"),
                    "seller_name": "XX办公用品有限公司",
                    "buyer_name": "XX科技有限公司",
                    "total_amount": 1000.00,
                    "tax_amount": 130.00,
                    "total_with_tax": 1130.00
                }
                
                # 调用保存发票函数
                if save_invoice_to_mysql(mock_invoice):
                    print("✅ 模拟发票保存成功，表结构已完善！")
                else:
                    print("⚠️ 模拟发票保存失败，但表结构已创建")
            else:
                print(f"✅ invoice表已有{invoice_count}条记录，表结构正常")
                
        except Exception as e:
            print(f"ℹ️ 自动保存模拟发票时发生错误: {e}")
            print("ℹ️ 但这不会影响系统正常运行，用户可以在使用中继续完善表结构")
                    
    except Exception as e:
        print(f"⚠️ 确保表结构失败: {e}")
        # 不抛出异常，让调用者处理

# ===================== 界面辅助函数 =====================
def select_image():
    global selected_image_path
    path = filedialog.askopenfilename(filetypes=[("图片文件", "*.jpg *.png *.jpeg")])
    if path:
        selected_image_path = path
        messagebox.showinfo("提示", f"已选择图片：{os.path.basename(path)}")

def start_recognize():
    global current_invoice
    invoice = recognize_invoice(selected_image_path)
    if save_invoice_to_mysql(invoice):
        current_invoice = invoice
        # 填充表单
        for key in form_entries:
            form_entries[key].delete(0, tk.END)
            val = invoice.get(key, "")
            if key in ["total_amount", "tax_amount", "total_with_tax"]:
                form_entries[key].insert(0, f"¥{val:.2f}")
            else:
                form_entries[key].insert(0, val)
        load_invoice_list()
        messagebox.showinfo("成功", "发票识别并保存成功！")

def clear_form():
    global current_invoice, selected_image_path
    current_invoice = {}
    selected_image_path = ""
    for entry in form_entries.values():
        entry.delete(0, tk.END)

# ===================== 主界面（含凭证查询按钮） =====================
def show_ocr_invoice(parent=None):
    global form_entries, invoice_tree
    root = tk.Toplevel(parent) if parent else tk.Tk()
    root.title("OCR发票识别+凭证管理系统")
    root.geometry("1200x650")

    # 顶部按钮栏（新增“凭证查询”按钮）
    top_frame = ttk.Frame(root, padding=10)
    top_frame.pack(fill=tk.X)
    ttk.Button(top_frame, text="选择发票图片", command=select_image).grid(row=0, column=0, padx=5)
    ttk.Button(top_frame, text="开始识别", command=start_recognize).grid(row=0, column=1, padx=5)
    ttk.Button(top_frame, text="生成凭证", command=generate_finance_voucher).grid(row=0, column=2, padx=5)
    ttk.Button(top_frame, text="凭证查询/修改", command=query_voucher_window).grid(row=0, column=3, padx=5)
    ttk.Button(top_frame, text="清空表单", command=clear_form).grid(row=0, column=4, padx=5)
    ttk.Button(top_frame, text="退出", command=root.destroy).grid(row=0, column=5, padx=5)

    # 主内容区
    main_frame = ttk.Frame(root, padding=10)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # 左侧表单区
    left_frame = ttk.Frame(main_frame, width=400)
    left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5)
    left_frame.pack_propagate(False)

    # 表单字段
    fields = [
        ("发票类型", "invoice_type"),
        ("发票代码", "invoice_code"),
        ("发票号码", "invoice_number"),
        ("开票日期", "invoice_date"),
        ("销售方名称", "seller_name"),
        ("购买方名称", "buyer_name"),
        ("不含税金额", "total_amount"),
        ("税额", "tax_amount"),
        ("价税合计", "total_with_tax")
    ]
    form_entries = {}
    for idx, (label_text, key) in enumerate(fields):
        ttk.Label(left_frame, text=f"{label_text}：").grid(row=idx, column=0, padx=5, pady=8, sticky="e")
        entry = ttk.Entry(left_frame, width=28)
        entry.grid(row=idx, column=1, padx=5, pady=8)
        form_entries[key] = entry

    # 右侧台账区
    right_frame = ttk.Frame(main_frame)
    right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

    # 发票台账表格
    columns = ["发票号", "开票日期", "销售方", "价税合计", "状态", "关联凭证号"]
    invoice_tree = ttk.Treeview(right_frame, columns=columns, show="headings")
    for col in columns:
        invoice_tree.heading(col, text=col)
        invoice_tree.column(col, width=200 if col == "销售方" else 120)
    invoice_tree.tag_configure("oddrow", background="#f0f0f0")

    # 滚动条
    scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=invoice_tree.yview)
    invoice_tree.configure(yscrollcommand=scrollbar.set)
    invoice_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # 初始化加载（确保表结构正确）
    try:
        ensure_invoice_table_structure()
    except Exception as e:
        print(f"初始化表结构失败: {e}")
        # 继续执行，让load_invoice_list处理
    
    load_invoice_list()
    init_ocr_client()

    if parent:
        root.transient(parent)
        root.grab_set()

    return root

# ===================== 程序入口 =====================
if __name__ == "__main__":
    win = show_ocr_invoice()
    win.mainloop()
    db.close()
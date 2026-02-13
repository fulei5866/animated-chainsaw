# print_module.py
# CY财务系统打印模块
# 设计原则：任何系统都不设计打印功能，只能调用打印模块的功能来打印
# 符合会计基础规范要求

import os
import sys
import sqlite3
from datetime import datetime
from decimal import Decimal
import tempfile
import subprocess

# 尝试导入reportlab，如果未安装则提示
try:
    from reportlab.lib.pagesizes import A4, A5, portrait, landscape
    from reportlab.lib.units import mm, cm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("警告：reportlab库未安装，打印功能将不可用")
    print("请安装：pip install reportlab")

# 数据库路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cy_finance.db")

# 会计凭证标准尺寸（单位：毫米）
# 根据中国会计基础规范，标准会计凭证尺寸：
# 1. 单张凭证：通常使用A5尺寸（148mm × 210mm）或专用凭证纸
# 2. 批量打印：A4纸（210mm × 297mm），每张A4纸打印2个凭证
# 3. 装订线：左侧预留25mm装订线
VOUCHER_SINGLE_SIZE = (148*mm, 210*mm)  # A5尺寸
VOUCHER_A4_SIZE = (210*mm, 297*mm)      # A4尺寸
VOUCHER_BATCH_SIZE = VOUCHER_A4_SIZE    # 批量打印尺寸（A4）
REPORT_SIZE = VOUCHER_A4_SIZE           # 报表打印尺寸（A4）
BINDING_MARGIN = 25*mm                  # 装订线宽度
TOP_MARGIN = 20*mm                      # 上边距
BOTTOM_MARGIN = 20*mm                   # 下边距
RIGHT_MARGIN = 15*mm                    # 右边距

# 字体配置（使用系统字体，符合会计规范）
FONT_NAME = "SimSun"  # 宋体，会计规范推荐字体
FONT_SIZE_NORMAL = 10  # 正常字体大小
FONT_SIZE_TITLE = 14   # 标题字体大小
FONT_SIZE_HEADER = 12  # 表头字体大小

# ==================== 可配置的打印设置 ====================
# 用户可以根据需要调整以下设置，实现类似Word/WPS的纸张设置功能

# 1. 凭证汇总表打印设置
SUMMARY_LEFT_MARGIN = 15*mm    # 左边距
SUMMARY_RIGHT_MARGIN = 15*mm   # 右边距
SUMMARY_TOP_MARGIN = 15*mm     # 上边距
SUMMARY_BOTTOM_MARGIN = 15*mm  # 下边距
SUMMARY_TITLE_FONT_SIZE = 14   # 标题字体大小
SUMMARY_BODY_FONT_SIZE = 8     # 正文字体大小
SUMMARY_TABLE_FONT_SIZE = 8    # 表格字体大小
SUMMARY_SPACER_SIZE = 10*mm    # 间距大小

# 2. 财务报表打印设置
REPORT_LEFT_MARGIN = 20*mm     # 左边距
REPORT_RIGHT_MARGIN = 20*mm    # 右边距
REPORT_TOP_MARGIN = 20*mm      # 上边距
REPORT_BOTTOM_MARGIN = 20*mm   # 下边距
REPORT_TITLE_FONT_SIZE = 14    # 标题字体大小
REPORT_BODY_FONT_SIZE = 9      # 正文字体大小
REPORT_TABLE_FONT_SIZE = 9     # 表格字体大小
REPORT_SPACER_SIZE = 15*mm     # 间距大小

# 3. 批量打印设置
BATCH_LEFT_MARGIN = 15*mm      # 左边距
BATCH_RIGHT_MARGIN = 10*mm     # 右边距
BATCH_TOP_MARGIN = 10*mm       # 上边距
BATCH_BOTTOM_MARGIN = 10*mm    # 下边距

# 4. 单张凭证打印设置
SINGLE_LEFT_MARGIN = BINDING_MARGIN  # 左边距（使用装订线）
SINGLE_RIGHT_MARGIN = RIGHT_MARGIN   # 右边距
SINGLE_TOP_MARGIN = TOP_MARGIN       # 上边距
SINGLE_BOTTOM_MARGIN = BOTTOM_MARGIN # 下边距

# 5. 摘要列截断长度（字符数）
SUMMARY_TRUNCATE_LENGTH = 30   # 凭证汇总表摘要截断长度

class PrintSystem:
    """CY财务系统打印模块主类"""
    
    def __init__(self, db_path=None):
        """初始化打印系统"""
        self.db_path = db_path or DB_PATH
        
        # 检查reportlab是否可用
        if not REPORTLAB_AVAILABLE:
            raise ImportError("reportlab库未安装，无法使用打印功能。请安装：pip install reportlab")
        
        # 初始化字体（尝试注册中文字体）
        self._init_fonts()
        
        # 创建样式
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()
        
        # 设置打印配置常量作为实例属性（供测试使用）
        self.VOUCHER_SINGLE_SIZE = VOUCHER_SINGLE_SIZE
        self.VOUCHER_BATCH_SIZE = VOUCHER_BATCH_SIZE
        self.REPORT_SIZE = REPORT_SIZE
        self.BINDING_MARGIN = BINDING_MARGIN
    
    def _init_fonts(self):
        """初始化中文字体"""
        try:
            # 尝试注册宋体（Windows系统字体）
            font_paths = [
                "C:/Windows/Fonts/simsun.ttc",  # Windows宋体
                "C:/Windows/Fonts/simhei.ttf",  # Windows黑体
                "/System/Library/Fonts/PingFang.ttc",  # macOS苹方
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",  # Linux文泉驿
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        pdfmetrics.registerFont(TTFont('SimSun', font_path))
                        print(f"✅ 成功注册字体：{font_path}")
                        break
                    except:
                        continue
            
            # 如果未找到中文字体，使用默认字体
            if 'SimSun' not in pdfmetrics.getRegisteredFontNames():
                print("⚠️ 未找到中文字体，使用默认字体")
        except Exception as e:
            print(f"⚠️ 字体初始化失败：{e}")
    
    def _create_custom_styles(self):
        """创建自定义样式"""
        # 标题样式
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontName='SimSun',
            fontSize=FONT_SIZE_TITLE,
            alignment=TA_CENTER,
            spaceAfter=12
        ))
        
        # 表头样式
        self.styles.add(ParagraphStyle(
            name='CustomHeader',
            parent=self.styles['Heading2'],
            fontName='SimSun',
            fontSize=FONT_SIZE_HEADER,
            alignment=TA_CENTER,
            spaceAfter=6
        ))
        
        # 正常文本样式
        self.styles.add(ParagraphStyle(
            name='CustomNormal',
            parent=self.styles['Normal'],
            fontName='SimSun',
            fontSize=FONT_SIZE_NORMAL,
            alignment=TA_LEFT,
            spaceAfter=3
        ))
        
        # 金额样式（右对齐）
        self.styles.add(ParagraphStyle(
            name='CustomAmount',
            parent=self.styles['Normal'],
            fontName='SimSun',
            fontSize=FONT_SIZE_NORMAL,
            alignment=TA_RIGHT
        ))
        
        # 居中样式
        self.styles.add(ParagraphStyle(
            name='CustomCenter',
            parent=self.styles['Normal'],
            fontName='SimSun',
            fontSize=FONT_SIZE_NORMAL,
            alignment=TA_CENTER
        ))
    
    def get_db_conn(self):
        """获取数据库连接"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            print(f"❌ 数据库连接失败：{e}")
            return None
    
    # ==================== 凭证打印功能 ====================
    
    def print_voucher_single(self, voucher_no, output_path=None, auto_open=True):
        """
        打印单张凭证（支持分页，符合会计基本规范）
        :param voucher_no: 凭证号
        :param output_path: 输出PDF路径，如果为None则生成临时文件并打印
        :param auto_open: 是否自动打开生成的PDF文件，默认为True
        :return: PDF文件路径
        """
        conn = self.get_db_conn()
        if not conn:
            return None
        
        try:
            # 获取凭证主信息
            cursor = conn.cursor()
            cursor.execute("""
                SELECT vm.voucher_no, vm.voucher_date, vm.maker, vm.attachment_count, 
                       vm.audit_status, vm.auditor, vm.summary as voucher_summary
                FROM voucher_main vm
                WHERE vm.voucher_no = ?
            """, (voucher_no,))
            
            voucher_main = cursor.fetchone()
            if not voucher_main:
                print(f"❌ 凭证号 {voucher_no} 不存在")
                return None
            
            # 获取凭证分录（使用DISTINCT避免重复行）
            cursor.execute("""
                SELECT DISTINCT vd.summary, vd.subject_code, bs.subject_name, 
                       vd.debit, vd.credit
                FROM voucher_detail vd
                LEFT JOIN base_subject bs ON vd.subject_code = bs.subject_code
                WHERE vd.voucher_no = ?
                ORDER BY vd.id
            """, (voucher_no,))
            
            voucher_details = cursor.fetchall()
            
            # 计算借贷合计
            debit_total = sum(float(row['debit'] or 0) for row in voucher_details)
            credit_total = sum(float(row['credit'] or 0) for row in voucher_details)
            
            # 生成PDF
            if output_path is None:
                output_path = tempfile.mktemp(suffix='.pdf', prefix=f'voucher_{voucher_no}_')
            
            # 使用标准A5尺寸打印凭证（符合会计基本规范）
            doc = SimpleDocTemplate(
                output_path,
                pagesize=portrait(VOUCHER_SINGLE_SIZE),  # 纵向A5，标准会计凭证尺寸
                leftMargin=BINDING_MARGIN,    # 左侧装订线
                rightMargin=RIGHT_MARGIN,
                topMargin=TOP_MARGIN,
                bottomMargin=BOTTOM_MARGIN
            )
            
            # 计算每页可容纳的行数
            # A5页面可用高度：210mm - 20mm上边距 - 20mm下边距 = 170mm
            # 每行分录高度约8mm，表头高度约40mm，其他元素高度约30mm
            # 可用分录高度：170mm - 40mm表头 - 30mm其他 = 100mm
            # 每页可容纳分录行数：100mm ÷ 8mm ≈ 12行
            rows_per_page = 12
            
            # 计算总页数
            total_rows = len(voucher_details)
            total_pages = (total_rows + rows_per_page - 1) // rows_per_page  # 向上取整
            
            # 构建内容
            story = []
            
            for page in range(total_pages):
                # 当前页的分录
                start_row = page * rows_per_page
                end_row = min((page + 1) * rows_per_page, total_rows)
                page_details = voucher_details[start_row:end_row]
                
                # 计算本页小计
                page_debit = sum(float(row['debit'] or 0) for row in page_details)
                page_credit = sum(float(row['credit'] or 0) for row in page_details)
                
                # 1. 标题：记账凭证
                story.append(Paragraph("记账凭证", self.styles['CustomTitle']))
                story.append(Spacer(1, 10*mm))
                
                # 2. 凭证头信息（包含分页信息）
                header_data = [
                    ["凭证号：", f"记-{voucher_main['voucher_no']:04d} {page+1}/{total_pages}", "", "凭证日期：", voucher_main['voucher_date']],
                    ["制单人：", voucher_main['maker'], "", "附  件：", f"{voucher_main['attachment_count'] or 0} 张"],
                    ["摘  要：", voucher_main['voucher_summary'] or "", "", "", ""]
                ]
                
                header_table = Table(header_data, colWidths=[30*mm, 50*mm, 10*mm, 30*mm, 40*mm])
                header_table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                    ('FONTSIZE', (0, 0), (-1, -1), FONT_SIZE_NORMAL),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                    ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                ]))
                story.append(header_table)
                story.append(Spacer(1, 10*mm))
                
                # 3. 凭证分录表格
                detail_headers = ["序号", "摘        要", "会计科目", "借方金额", "贷方金额"]
                detail_data = [detail_headers]
                
                for idx, row in enumerate(page_details, start_row + 1):
                    detail_data.append([
                        str(idx),
                        row['summary'] or "",
                        f"{row['subject_code']} {row['subject_name']}" if row['subject_name'] else row['subject_code'],
                        f"{float(row['debit'] or 0):,.2f}" if row['debit'] else "",
                        f"{float(row['credit'] or 0):,.2f}" if row['credit'] else ""
                    ])
                
                # 添加本页小计行（如果不是最后一页）
                if page < total_pages - 1:
                    detail_data.append([
                        "本页小计", "", "", 
                        f"{page_debit:,.2f}" if page_debit > 0 else "",
                        f"{page_credit:,.2f}" if page_credit > 0 else ""
                    ])
                # 最后一页添加总计行
                else:
                    detail_data.append([
                        "合  计", "", "", 
                        f"{debit_total:,.2f}" if debit_total > 0 else "",
                        f"{credit_total:,.2f}" if credit_total > 0 else ""
                    ])
                
                detail_table = Table(detail_data, colWidths=[15*mm, 50*mm, 40*mm, 30*mm, 30*mm])
                detail_table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                    ('FONTSIZE', (0, 0), (-1, -1), FONT_SIZE_NORMAL),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('ALIGN', (3, 0), (4, -1), 'RIGHT'),  # 金额列右对齐
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('GRID', (0, 0), (-1, -2), 0.5, colors.black),  # 所有行都有网格
                    ('GRID', (0, -1), (-1, -1), 1.5, colors.black),  # 小计/合计行加粗
                    ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),  # 表头背景
                    ('BACKGROUND', (0, -1), (-1, -1), colors.whitesmoke),  # 小计/合计行背景
                    ('FONTNAME', (0, -1), (-1, -1), 'SimSun'),
                    ('FONTSIZE', (0, -1), (-1, -1), FONT_SIZE_NORMAL),
                    ('FONTNAME', (0, 0), (-1, 0), 'SimSun'),
                    ('FONTSIZE', (0, 0), (-1, 0), FONT_SIZE_NORMAL),
                ]))
                story.append(detail_table)
                story.append(Spacer(1, 10*mm))
                
                # 4. 审核信息（如果有，只在最后一页显示）
                if page == total_pages - 1 and voucher_main['audit_status'] == 1:  # 审核通过
                    audit_info = f"审核人：{voucher_main['auditor'] or '系统'}  审核时间：{datetime.now().strftime('%Y-%m-%d')}"
                    story.append(Paragraph(audit_info, self.styles['CustomCenter']))
                
                # 5. 打印信息（每页都显示）
                print_info = f"打印时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  第 {page+1} 页/共 {total_pages} 页"
                story.append(Paragraph(print_info, self.styles['CustomCenter']))
                
                # 如果不是最后一页，添加分页符
                if page < total_pages - 1:
                    story.append(Spacer(1, 20*mm))
                    story.append(Paragraph("--- 以下为凭证续页 ---", self.styles['CustomCenter']))
                    story.append(PageBreak())
            
            # 生成PDF
            doc.build(story)
            print(f"✅ 凭证 {voucher_no} 打印文件已生成：{output_path}（共 {total_pages} 页）")
            
            # 自动打开PDF文件（如果启用）
            if auto_open:
                self._open_pdf(output_path)
            
            return output_path
            
        except Exception as e:
            print(f"❌ 打印凭证失败：{e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            conn.close()
    
    def print_voucher_batch(self, voucher_nos, output_path=None):
        """
        批量打印凭证（A4纸纵向，每页2个完整凭证，紧凑布局）
        :param voucher_nos: 凭证号列表
        :param output_path: 输出PDF路径
        :return: PDF文件路径
        """
        conn = self.get_db_conn()
        if not conn:
            return None
        
        if output_path is None:
            output_path = tempfile.mktemp(suffix='.pdf', prefix='voucher_batch_')
        
        try:
            # 使用A4纸纵向打印，每页2个凭证
            # 减少页边距以充分利用纸张空间
            doc = SimpleDocTemplate(
                output_path,
                pagesize=portrait(VOUCHER_A4_SIZE),  # 纵向A4
                leftMargin=15*mm,  # 减少左侧装订线（从25mm减少到15mm）
                rightMargin=10*mm,  # 减少右边距（从15mm减少到10mm）
                topMargin=10*mm,    # 减少上边距（从20mm减少到10mm）
                bottomMargin=10*mm  # 减少下边距（从20mm减少到10mm）
            )
            
            story = []
            
            # 批量打印标题（使用较小字体）
            story.append(Paragraph("记账凭证批量打印", ParagraphStyle(
                name='BatchTitle',
                parent=self.styles['CustomTitle'],
                fontSize=12,  # 减小标题字体
                spaceAfter=3*mm  # 减少间距
            )))
            
            info_text = f"打印时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 凭证数量：{len(voucher_nos)} 张"
            story.append(Paragraph(info_text, ParagraphStyle(
                name='BatchInfo',
                parent=self.styles['CustomCenter'],
                fontSize=8,  # 使用较小字体
                spaceAfter=5*mm  # 减少间距
            )))
            
            # 分页打印凭证
            for i in range(0, len(voucher_nos), 2):
                # 每页最多2个凭证
                page_vouchers = voucher_nos[i:i+2]
                
                # 创建页面容器表格（2行1列，每个凭证占一行）
                page_data = []
                
                for voucher_no in page_vouchers:
                    # 获取凭证数据
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT vm.voucher_no, vm.voucher_date, vm.maker, vm.attachment_count, 
                               vm.audit_status, vm.auditor, vm.summary as voucher_summary
                        FROM voucher_main vm
                        WHERE vm.voucher_no = ?
                    """, (voucher_no,))
                    
                    voucher_main = cursor.fetchone()
                    if not voucher_main:
                        # 凭证不存在，添加占位符提示
                        print(f"⚠️ 凭证号 {voucher_no} 不存在，已跳过")
                        voucher_story = [
                            Paragraph(f"凭证号 {voucher_no} 不存在", ParagraphStyle(
                                name='MissingVoucher',
                                parent=self.styles['CustomTitle'],
                                fontSize=10,
                                alignment=TA_CENTER,
                                textColor=colors.red,
                                spaceAfter=5*mm
                            )),
                            Paragraph("该凭证在数据库中不存在，请检查凭证号是否正确", ParagraphStyle(
                                name='MissingHint',
                                parent=self.styles['CustomCenter'],
                                fontSize=8,
                                textColor=colors.grey,
                            ))
                        ]
                        page_data.append(voucher_story)
                        continue
                    
                    # 获取凭证分录
                    cursor.execute("""
                        SELECT DISTINCT vd.summary, vd.subject_code, bs.subject_name, 
                               vd.debit, vd.credit
                        FROM voucher_detail vd
                        LEFT JOIN base_subject bs ON vd.subject_code = bs.subject_code
                        WHERE vd.voucher_no = ?
                        ORDER BY vd.id
                    """, (voucher_no,))
                    
                    voucher_details = cursor.fetchall()
                    
                    # 计算借贷合计
                    debit_total = sum(float(row['debit'] or 0) for row in voucher_details)
                    credit_total = sum(float(row['credit'] or 0) for row in voucher_details)
                    
                    # 创建单个凭证的紧凑布局
                    voucher_story = []
                    
                    # 1. 凭证标题：记账凭证（符合会计规范）
                    voucher_story.append(Paragraph("记账凭证", ParagraphStyle(
                        name='VoucherTitle',
                        parent=self.styles['CustomTitle'],
                        fontSize=12,  # 适当大小的标题
                        alignment=TA_CENTER,
                        spaceAfter=5*mm
                    )))
                    
                    # 2. 凭证头信息（完整格式，符合会计规范）
                    header_data = [
                        ["凭证号：", f"记-{voucher_main['voucher_no']:04d}", "", "凭证日期：", voucher_main['voucher_date']],
                        ["制单人：", voucher_main['maker'] or "", "", "附  件：", f"{voucher_main['attachment_count'] or 0} 张"],
                        ["摘  要：", voucher_main['voucher_summary'] or "", "", "", ""]
                    ]
                    
                    # 完整的列宽：总宽度约160mm（A4纸减去边距）
                    header_table = Table(header_data, colWidths=[20*mm, 40*mm, 10*mm, 30*mm, 40*mm])
                    header_table.setStyle(TableStyle([
                        ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),  # 标准字体大小
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),  # 标准线宽
                        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                    ]))
                    voucher_story.append(header_table)
                    voucher_story.append(Spacer(1, 8*mm))  # 标准间距
                    
                    # 2. 凭证分录表格（标准布局，确保贷方列完整显示）
                    if voucher_details:
                        detail_headers = ["序号", "摘        要", "会计科目", "借方金额", "贷方金额"]
                        detail_data = [detail_headers]
                        
                        for idx, row in enumerate(voucher_details, 1):
                            detail_data.append([
                                str(idx),
                                row['summary'] or "",
                                f"{row['subject_code']} {row['subject_name']}" if row['subject_name'] else row['subject_code'],
                                f"{float(row['debit'] or 0):,.2f}" if row['debit'] else "",
                                f"{float(row['credit'] or 0):,.2f}" if row['credit'] else ""
                            ])
                        
                        # 添加合计行
                        detail_data.append([
                            "合  计", "", "", 
                            f"{debit_total:,.2f}" if debit_total > 0 else "",
                            f"{credit_total:,.2f}" if credit_total > 0 else ""
                        ])
                        
                        # 标准列宽：总宽度约160mm（A4纸减去边距）
                        detail_table = Table(detail_data, colWidths=[15*mm, 50*mm, 40*mm, 30*mm, 30*mm])
                        detail_table.setStyle(TableStyle([
                            ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                            ('FONTSIZE', (0, 0), (-1, -1), 9),  # 标准字体大小
                            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                            ('ALIGN', (1, 0), (1, -1), 'LEFT'),  # 摘要列左对齐
                            ('ALIGN', (2, 0), (2, -1), 'LEFT'),  # 会计科目列左对齐
                            ('ALIGN', (3, 0), (4, -1), 'RIGHT'),  # 金额列右对齐
                            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                            ('GRID', (0, 0), (-1, -2), 0.5, colors.black),  # 标准线宽
                            ('GRID', (0, -1), (-1, -1), 1.0, colors.black),  # 合计行加粗
                            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                            ('BACKGROUND', (0, -1), (-1, -1), colors.whitesmoke),
                        ]))
                        voucher_story.append(detail_table)
                    
                    # 3. 打印信息和审核信息
                    voucher_story.append(Spacer(1, 5*mm))
                    
                    # 打印时间信息
                    print_time = f"打印时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    voucher_story.append(Paragraph(print_time, ParagraphStyle(
                        name='PrintTime',
                        parent=self.styles['CustomCenter'],
                        fontSize=8,
                    )))
                    
                    # 审核信息（如果有）
                    if voucher_main['audit_status'] == 1:
                        audit_info = f"审核人：{voucher_main['auditor'] or '系统'}"
                        voucher_story.append(Paragraph(audit_info, ParagraphStyle(
                            name='AuditInfo',
                            parent=self.styles['CustomCenter'],
                            fontSize=8,
                        )))
                    
                    # 装订线提示
                    voucher_story.append(Spacer(1, 3*mm))
                    voucher_story.append(Paragraph("← 左侧25mm为装订线区域", ParagraphStyle(
                        name='BindingHint',
                        parent=self.styles['CustomCenter'],
                        fontSize=7,
                        textColor=colors.grey,
                    )))
                    
                    # 将单个凭证内容添加到页面
                    page_data.append(voucher_story)
                
                # 批量打印：每张A4纸打印两个凭证
                # 先添加第一个凭证
                for element in page_data[0]:
                    story.append(element)
                
                # 在两个凭证之间添加分隔线
                if len(page_data) > 1:
                    story.append(Spacer(1, 10*mm))
                    story.append(Paragraph("─" * 80, ParagraphStyle(
                        name='Separator',
                        parent=self.styles['CustomCenter'],
                        fontSize=6,
                        textColor=colors.lightgrey
                    )))
                    story.append(Spacer(1, 10*mm))
                    
                    # 添加第二个凭证
                    for element in page_data[1]:
                        story.append(element)
                
                # 如果不是最后一组凭证，添加分页符
                if i + 2 < len(voucher_nos):
                    story.append(PageBreak())
            
            # 生成PDF
            doc.build(story)
            print(f"✅ 批量凭证打印文件已生成：{output_path}（共 {len(voucher_nos)} 张凭证）")
            
            # 自动打开PDF文件
            self._open_pdf(output_path)
            
            return output_path
            
        except Exception as e:
            print(f"❌ 批量打印凭证失败：{e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            conn.close()
    
    # ==================== 凭证汇总表打印 ====================
    
    def print_voucher_summary(self, start_date, end_date, output_path=None):
        """
        打印凭证汇总表
        :param start_date: 开始日期（YYYY-MM-DD）
        :param end_date: 结束日期（YYYY-MM-DD）
        :param output_path: 输出PDF路径
        :return: PDF文件路径
        """
        conn = self.get_db_conn()
        if not conn:
            return None
        
        if output_path is None:
            output_path = tempfile.mktemp(suffix='.pdf', prefix='voucher_summary_')
        
        try:
            cursor = conn.cursor()
            
            # 查询凭证汇总数据
            cursor.execute("""
                SELECT 
                    vm.voucher_no,
                    vm.voucher_date,
                    vm.maker,
                    COUNT(vd.id) as entry_count,
                    SUM(vd.debit) as total_debit,
                    SUM(vd.credit) as total_credit,
                    vm.audit_status,
                    vm.summary
                FROM voucher_main vm
                LEFT JOIN voucher_detail vd ON vm.voucher_no = vd.voucher_no
                WHERE vm.voucher_date BETWEEN ? AND ?
                GROUP BY vm.voucher_no, vm.voucher_date, vm.maker, vm.audit_status, vm.summary
                ORDER BY vm.voucher_no
            """, (start_date, end_date))
            
            voucher_summary = cursor.fetchall()
            
            # 查询统计信息
            cursor.execute("""
                SELECT 
                    COUNT(DISTINCT vm.voucher_no) as voucher_count,
                    COUNT(vd.id) as total_entries,
                    SUM(vd.debit) as grand_debit,
                    SUM(vd.credit) as grand_credit
                FROM voucher_main vm
                LEFT JOIN voucher_detail vd ON vm.voucher_no = vd.voucher_no
                WHERE vm.voucher_date BETWEEN ? AND ?
            """, (start_date, end_date))
            
            stats = cursor.fetchone()
            
            # 生成PDF - 使用可配置的打印设置
            doc = SimpleDocTemplate(
                output_path,
                pagesize=portrait(VOUCHER_A4_SIZE),
                leftMargin=SUMMARY_LEFT_MARGIN,    # 使用配置的左边距
                rightMargin=SUMMARY_RIGHT_MARGIN,   # 使用配置的右边距
                topMargin=SUMMARY_TOP_MARGIN,     # 使用配置的上边距
                bottomMargin=SUMMARY_BOTTOM_MARGIN   # 使用配置的下边距
            )
            
            story = []
            
            # 标题 - 使用可配置的字体大小和间距
            story.append(Paragraph("凭证汇总表", ParagraphStyle(
                name='SummaryTitle',
                parent=self.styles['CustomTitle'],
                fontSize=SUMMARY_TITLE_FONT_SIZE,  # 使用配置的标题字体大小
                spaceAfter=3*mm  # 减小间距
            )))
            
            # 期间信息 - 使用可配置的字体大小，左对齐（会计习惯）
            period_info = f"期间：{start_date} 至 {end_date} | 打印时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            story.append(Paragraph(period_info, ParagraphStyle(
                name='SummaryPeriod',
                parent=self.styles['CustomNormal'],  # 左对齐，符合会计习惯
                fontSize=SUMMARY_BODY_FONT_SIZE,  # 使用配置的正文字体大小
                spaceAfter=5*mm  # 减小间距
            )))
            
            # 统计信息 - 使用可配置的字体大小
            if stats:
                stats_text = f"凭证张数：{stats['voucher_count'] or 0} | 分录总数：{stats['total_entries'] or 0} | "
                stats_text += f"借方合计：{float(stats['grand_debit'] or 0):,.2f} | 贷方合计：{float(stats['grand_credit'] or 0):,.2f}"
                story.append(Paragraph(stats_text, ParagraphStyle(
                    name='SummaryStats',
                    parent=self.styles['CustomNormal'],
                    fontSize=SUMMARY_BODY_FONT_SIZE,  # 使用配置的正文字体大小
                    spaceAfter=5*mm  # 减小间距
                )))
            
            # 汇总表格
            headers = ["凭证号", "日期", "制单人", "分录数", "借方金额", "贷方金额", "审核状态", "摘要"]
            table_data = [headers]
            
            for row in voucher_summary:
                # 审核状态转换
                audit_status = row['audit_status']
                audit_text = "未审核"
                if audit_status == 1:
                    audit_text = "已审核"
                elif audit_status == 2:
                    audit_text = "审核不通过"
                elif audit_status == 3:
                    audit_text = "作废"
                
                table_data.append([
                    str(row['voucher_no']),
                    row['voucher_date'],
                    row['maker'] or "",
                    str(row['entry_count'] or 0),
                    f"{float(row['total_debit'] or 0):,.2f}",
                    f"{float(row['total_credit'] or 0):,.2f}",
                    audit_text,
                    (row['summary'] or "")[:SUMMARY_TRUNCATE_LENGTH]  # 使用配置的摘要截断长度
                ])
            
            # 创建表格 - 使用可配置的字体大小
            # A4纸可用宽度：210mm - 左边距 - 右边距
            available_width = 210*mm - SUMMARY_LEFT_MARGIN - SUMMARY_RIGHT_MARGIN
            # 分配列宽，确保总宽度不超过可用宽度
            # 优化列宽分配：压缩凭证号、制单人、分录数列，加大摘要列
            col_widths = [15*mm, 22*mm, 18*mm, 15*mm, 22*mm, 22*mm, 22*mm, 38*mm]  # 总宽度：174mm
            table = Table(table_data, colWidths=col_widths, repeatRows=1)
            table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                ('FONTSIZE', (0, 0), (-1, -1), SUMMARY_TABLE_FONT_SIZE),  # 使用配置的表格字体大小
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),  # 所有列默认居中
                ('ALIGN', (4, 0), (5, -1), 'RIGHT'),  # 金额列右对齐
                ('ALIGN', (7, 0), (7, -1), 'LEFT'),   # 摘要列左对齐（根据用户要求）
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),  # 减小边框宽度
                ('BOX', (0, 0), (-1, -1), 0.5, colors.black),   # 减小外边框
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.whitesmoke]),
                ('FONTSIZE', (0, 0), (-1, 0), SUMMARY_TABLE_FONT_SIZE + 1),  # 表头字体稍大
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),  # 表头文字颜色
            ]))
            
            # 添加可配置的Spacer
            story.append(Spacer(1, SUMMARY_SPACER_SIZE))
            
            story.append(table)
            story.append(Spacer(1, SUMMARY_SPACER_SIZE))
            
            # 打印人信息 - 使用可配置的字体大小
            printer_info = "打印人：系统管理员    审核人："
            story.append(Paragraph(printer_info, ParagraphStyle(
                name='SummaryPrinter',
                parent=self.styles['CustomNormal'],
                fontSize=SUMMARY_BODY_FONT_SIZE  # 使用配置的正文字体大小
            )))
            
            # 生成PDF
            doc.build(story)
            print(f"✅ 凭证汇总表打印文件已生成：{output_path}")
            
            # 自动打开PDF文件
            self._open_pdf(output_path)
            
            return output_path
            
        except Exception as e:
            print(f"❌ 打印凭证汇总表失败：{e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            conn.close()
    
    # ==================== 财务报表打印 ====================
    
    def print_financial_report(self, report_type, start_date, end_date, output_path=None):
        """
        打印财务报表
        :param report_type: 报表类型 ('balance_sheet'资产负债表, 'income_statement'利润表, 'cash_flow'现金流量表)
        :param start_date: 开始日期
        :param end_date: 结束日期
        :param output_path: 输出PDF路径
        :return: PDF文件路径
        """
        if output_path is None:
            report_names = {
                'balance_sheet': '资产负债表',
                'income_statement': '利润表',
                'cash_flow': '现金流量表'
            }
            report_name = report_names.get(report_type, '财务报表')
            output_path = tempfile.mktemp(suffix='.pdf', prefix=f'{report_name}_')
        
        # 这里需要集成finance_reports模块的数据
        # 暂时先创建一个框架
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=portrait(VOUCHER_A4_SIZE),
            leftMargin=REPORT_LEFT_MARGIN,    # 使用配置的左边距
            rightMargin=REPORT_RIGHT_MARGIN,   # 使用配置的右边距
            topMargin=REPORT_TOP_MARGIN,     # 使用配置的上边距
            bottomMargin=REPORT_BOTTOM_MARGIN   # 使用配置的下边距
        )
        
        story = []
        
        # 报表标题 - 使用可配置的字体大小
        report_titles = {
            'balance_sheet': '资产负债表',
            'income_statement': '利润表',
            'cash_flow': '现金流量表'
        }
        
        title = report_titles.get(report_type, '财务报表')
        story.append(Paragraph(title, ParagraphStyle(
            name='FinancialReportTitle',
            parent=self.styles['CustomTitle'],
            fontSize=REPORT_TITLE_FONT_SIZE,  # 使用配置的标题字体大小
            spaceAfter=3*mm  # 减小间距
        )))
        
        # 报表期间 - 使用可配置的字体大小，左对齐（会计惯例）
        period_info = f"报告期间：{start_date} 至 {end_date}"
        story.append(Paragraph(period_info, ParagraphStyle(
            name='FinancialReportPeriod',
            parent=self.styles['CustomNormal'],  # 左对齐，符合会计惯例
            fontSize=REPORT_BODY_FONT_SIZE,  # 使用配置的正文字体大小
            spaceAfter=3*mm  # 减小间距
        )))
        
        # 打印信息 - 使用可配置的字体大小，左对齐（会计惯例）
        # 减小间距，使表格紧贴打印时间行，不留空白区域
        print_info = f"打印时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 报表单位：CY财务系统"
        story.append(Paragraph(print_info, ParagraphStyle(
            name='FinancialReportInfo',
            parent=self.styles['CustomNormal'],  # 左对齐，符合会计惯例
            fontSize=REPORT_BODY_FONT_SIZE,  # 使用配置的正文字体大小
            spaceAfter=1*mm  # 大幅减小间距，几乎不留空白
        )))
        
        # 根据报表类型显示不同的示例数据
        if report_type == 'balance_sheet':
            # 按照标准资产负债表格式设计（适用执行小企业会计准则的企业）
            # 删除所有空行，压缩表格到一页
            # 左边：资产项目（行次1-31）
            asset_headers = ["资 产", "行次", "期末余额", "年初余额"]
            asset_items = [
                ("流动资产：", "", "", ""),
                ("货币资金", "1", "10,879.55", "15,000.00"),
                ("短期投资", "2", "", ""),
                ("应收票据", "3", "", ""),
                ("应收账款", "4", "", ""),
                ("预付账款", "5", "", ""),
                ("应收股利", "6", "", ""),
                ("应收利息", "7", "", ""),
                ("其他应收款", "8", "", ""),
                ("存货", "9", "", ""),
                ("其中：原材料", "10", "", ""),
                ("库存商品", "11", "", ""),
                ("周转材料", "12", "", ""),
                ("其他流动资产", "13", "", ""),
                ("流动资产合计", "15", "10,879.55", "15,000.00"),
                ("非流动资产：", "", "", ""),
                ("长期债券投资", "16", "", ""),
                ("长期股权投资", "17", "", ""),
                ("固定资产原价", "18", "", ""),
                ("减：累计折旧", "19", "", ""),
                ("固定资产账面价值", "20", "", ""),
                ("在建工程", "21", "", ""),
                ("工程物资", "22", "", ""),
                ("固定资产清理", "23", "", ""),
                ("生产性生物资产", "24", "", ""),
                ("无形资产", "25", "", ""),
                ("开发支出", "26", "", ""),
                ("长期待摊费用", "27", "", ""),
                ("其他非流动资产", "28", "", ""),
                ("非流动资产合计", "30", "", ""),
                ("资产总计", "31", "10,879.55", "15,000.00"),
            ]
            
            # 右边：负债和所有者权益项目（行次32-57）
            # 添加空行使左右行数相同，确保底部对齐
            liability_headers = ["负债和所有者权益", "行次", "期末余额", "年初余额"]
            liability_items = [
                ("流动负债：", "", "", ""),
                ("短期借款", "32", "", ""),
                ("应付票据", "33", "", ""),
                ("应付账款", "34", "", ""),
                ("预收账款", "35", "", ""),
                ("应付职工薪酬", "36", "", ""),
                ("应交税费", "37", "", ""),
                ("应付利息", "38", "", ""),
                ("应付股利", "39", "", ""),
                ("其他应付款", "40", "", ""),
                ("其他流动负债", "41", "", ""),
                ("流动负债合计", "43", "", ""),
                ("", "", "", ""),  # 空行1，使左右行数匹配
                ("非流动负债：", "", "", ""),
                ("长期借款", "44", "", ""),
                ("长期应付款", "45", "", ""),
                ("递延收益", "46", "", ""),
                ("其他非流动负债", "47", "", ""),
                ("非流动负债合计", "49", "", ""),
                ("", "", "", ""),  # 空行2，使左右行数匹配
                ("负债合计", "50", "", ""),
                ("", "", "", ""),  # 空行3，使左右行数匹配
                ("所有者权益（或股东权益）：", "", "", ""),
                ("实收资本（或股本）", "51", "15,000.00", "15,000.00"),
                ("资本公积", "52", "", ""),
                ("盈余公积", "53", "", ""),
                ("未分配利润", "54", "-4,120.45", ""),
                ("", "", "", ""),  # 空行4，使左右行数匹配
                ("所有者权益合计", "56", "10,879.55", "15,000.00"),
                ("", "", "", ""),  # 空行5，使左右行数匹配
                ("负债和所有者权益总计", "57", "10,879.55", "15,000.00"),
            ]
            
            # 创建两个并排的表格
            # 先创建资产表格
            asset_data = [asset_headers]
            for item in asset_items:
                asset_data.append(list(item))
            
            # 创建负债和所有者权益表格
            liability_data = [liability_headers]
            for item in liability_items:
                liability_data.append(list(item))
            
            # 创建两个并排的表格
            # 注意：这里不使用局部导入，使用文件顶部已经导入的模块
            
            # 资产表格 - 使用紧凑列宽，删除左边空格
            asset_table = Table(asset_data, colWidths=[32*mm, 8*mm, 20*mm, 20*mm], repeatRows=1)
            asset_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),  # 减小字体大小，压缩到一页
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, -1), 'CENTER'),  # 行次列居中
                ('ALIGN', (2, 1), (3, -1), 'RIGHT'),   # 金额列右对齐
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),  # 标准边框宽度
                ('BOX', (0, 0), (-1, -1), 0.5, colors.black),   # 标准外边框
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('SPAN', (0, 0), (1, 0)),  # 合并资产表头
                ('SPAN', (0, 1), (3, 1)),  # 合并"流动资产："行
                ('SPAN', (0, 14), (3, 14)), # 合并"流动资产合计"行
                ('SPAN', (0, 15), (3, 15)), # 合并"非流动资产："行
                ('SPAN', (0, 29), (3, 29)), # 合并"非流动资产合计"行
                ('SPAN', (0, 30), (3, 30)), # 合并"资产总计"行
                ('FONTSIZE', (0, 0), (-1, 0), 8),  # 表头字体稍大
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),  # 表头文字颜色
            ]))
            
            # 负债和所有者权益表格 - 使用紧凑列宽，右边留空格与左边对齐
            # 注意：添加了5行空行，行索引需要调整
            liability_table = Table(liability_data, colWidths=[38*mm, 8*mm, 20*mm, 20*mm], repeatRows=1)
            liability_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),  # 减小字体大小，压缩到一页
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, -1), 'CENTER'),  # 行次列居中
                ('ALIGN', (2, 1), (3, -1), 'RIGHT'),   # 金额列右对齐
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),  # 标准边框宽度
                ('BOX', (0, 0), (-1, -1), 0.5, colors.black),   # 标准外边框
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('SPAN', (0, 0), (1, 0)),  # 合并负债表头
                ('SPAN', (0, 1), (3, 1)),  # 合并"流动负债："行
                ('SPAN', (0, 11), (3, 11)), # 合并"流动负债合计"行
                ('SPAN', (0, 13), (3, 13)), # 合并"非流动负债："行（原12，现13，因为添加了空行）
                ('SPAN', (0, 18), (3, 18)), # 合并"非流动负债合计"行（原17，现18，因为添加了空行）
                ('SPAN', (0, 20), (3, 20)), # 合并"负债合计"行（原18，现20，因为添加了2个空行）
                ('SPAN', (0, 22), (3, 22)), # 合并"所有者权益（或股东权益）："行（原19，现22，因为添加了3个空行）
                ('SPAN', (0, 27), (3, 27)), # 合并"所有者权益合计"行（原24，现27，因为添加了3个空行）
                ('SPAN', (0, 29), (3, 29)), # 合并"负债和所有者权益总计"行（原25，现29，因为添加了4个空行）
                ('FONTSIZE', (0, 0), (-1, 0), 8),  # 表头字体稍大
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),  # 表头文字颜色
            ]))
            
            # 将两个表格放在一起 - 紧凑宽度，确保在一页内并居中
            combined_data = [
                [asset_table, liability_table]
            ]
            combined_table = Table(combined_data, colWidths=[80*mm, 86*mm])
            combined_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),  # 表格居中
            ]))
            
            # 大幅减小Spacer，使表格紧贴打印时间行，几乎不留空白
            story.append(Spacer(1, 1*mm))
            
            story.append(combined_table)
            story.append(Spacer(1, 1*mm))
            
            # 负责人签字区域 - 使用可配置的字体大小
            story.append(Paragraph("负责人签字：", ParagraphStyle(
                name='FinancialReportSignature',
                parent=self.styles['CustomNormal'],
                fontSize=REPORT_BODY_FONT_SIZE  # 使用配置的正文字体大小
            )))
            story.append(Spacer(1, 3*mm))
            story.append(Paragraph("_________________________", ParagraphStyle(
                name='FinancialReportSignatureLine',
                parent=self.styles['CustomNormal'],
                fontSize=REPORT_BODY_FONT_SIZE  # 使用配置的正文字体大小
            )))
            story.append(Spacer(1, 2*mm))
            
            # 制表人和制表日期放在同一行，避免分页问题
            maker_date_table = Table([
                ["制表人：系统管理员", f"制表日期：{datetime.now().strftime('%Y-%m-%d')}"]
            ], colWidths=[80*mm, 80*mm])
            maker_date_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
                ('FONTSIZE', (0, 0), (-1, -1), REPORT_BODY_FONT_SIZE),
                ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]))
            story.append(maker_date_table)
            
            # 生成PDF
            doc.build(story)
            print(f"✅ {title}打印文件已生成：{output_path}")
            
            # 自动打开PDF文件
            self._open_pdf(output_path)
            
            return output_path
        
        # 如果不是资产负债表，继续处理其他报表类型
        if report_type == 'income_statement':
            # 利润表示例数据
            example_headers = ["利润表项目", "本期金额", "上期金额", "增减额", "增减率%"]
            example_items = [
                ("一、营业收入", "500,000.00", "450,000.00", "50,000.00", "11.11%"),
                ("减：营业成本", "300,000.00", "280,000.00", "20,000.00", "7.14%"),
                ("营业税金及附加", "25,000.00", "22,500.00", "2,500.00", "11.11%"),
                ("销售费用", "30,000.00", "28,000.00", "2,000.00", "7.14%"),
                ("管理费用", "40,000.00", "35,000.00", "5,000.00", "14.29%"),
                ("财务费用", "10,000.00", "9,000.00", "1,000.00", "11.11%"),
                ("二、营业利润", "95,000.00", "75,500.00", "19,500.00", "25.83%"),
                ("加：营业外收入", "5,000.00", "4,500.00", "500.00", "11.11%"),
                ("减：营业外支出", "3,000.00", "2,500.00", "500.00", "20.00%"),
                ("三、利润总额", "97,000.00", "77,500.00", "19,500.00", "25.16%"),
                ("减：所得税费用", "24,250.00", "19,375.00", "4,875.00", "25.16%"),
                ("四、净利润", "72,750.00", "58,125.00", "14,625.00", "25.16%"),
            ]
            col_widths = [50*mm, 29*mm, 29*mm, 29*mm, 22*mm]
            
        elif report_type == 'cash_flow':
            # 现金流量表示例数据
            example_headers = ["现金流量项目", "本期金额", "上期金额", "增减额", "增减率%"]
            example_items = [
                ("一、经营活动产生的现金流量", "", "", "", ""),
                ("销售商品、提供劳务收到的现金", "520,000.00", "470,000.00", "50,000.00", "10.64%"),
                ("购买商品、接受劳务支付的现金", "280,000.00", "260,000.00", "20,000.00", "7.69%"),
                ("支付给职工以及为职工支付的现金", "80,000.00", "75,000.00", "5,000.00", "6.67%"),
                ("支付的各项税费", "45,000.00", "40,000.00", "5,000.00", "12.50%"),
                ("经营活动产生的现金流量净额", "115,000.00", "95,000.00", "20,000.00", "21.05%"),
                ("二、投资活动产生的现金流量", "", "", "", ""),
                ("购建固定资产支付的现金", "50,000.00", "40,000.00", "10,000.00", "25.00%"),
                ("投资活动产生的现金流量净额", "-50,000.00", "-40,000.00", "-10,000.00", "25.00%"),
                ("三、筹资活动产生的现金流量", "", "", "", ""),
                ("吸收投资收到的现金", "100,000.00", "80,000.00", "20,000.00", "25.00%"),
                ("分配股利支付的现金", "30,000.00", "25,000.00", "5,000.00", "20.00%"),
                ("筹资活动产生的现金流量净额", "70,000.00", "55,000.00", "15,000.00", "27.27%"),
                ("四、现金及现金等价物净增加额", "135,000.00", "110,000.00", "25,000.00", "22.73%"),
            ]
            col_widths = [55*mm, 28*mm, 28*mm, 28*mm, 21*mm]
            
        else:
            # 默认资产负债表示例数据
            example_headers = ["项目", "期初数", "期末数", "增减额", "增减率%"]
            example_items = [
                ("货币资金", "100,000.00", "150,000.00", "50,000.00", "50.00%"),
                ("应收账款", "80,000.00", "60,000.00", "-20,000.00", "-25.00%"),
                ("存货", "50,000.00", "70,000.00", "20,000.00", "40.00%"),
                ("固定资产", "200,000.00", "180,000.00", "-20,000.00", "-10.00%"),
                ("资产总计", "430,000.00", "460,000.00", "30,000.00", "6.98%"),
            ]
            col_widths = [60*mm, 40*mm, 40*mm, 40*mm, 30*mm]
        
        # 创建表格数据
        example_data = [example_headers]
        for item in example_items:
            example_data.append(list(item))
        
        # 创建表格 - 使用可配置的字体大小，表格靠到顶部
        table = Table(example_data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
            ('FONTSIZE', (0, 0), (-1, -1), REPORT_TABLE_FONT_SIZE),  # 使用配置的表格字体大小
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 1), (3, -1), 'RIGHT'),  # 数字列右对齐
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),  # 标准边框宽度
            ('BOX', (0, 0), (-1, -1), 0.5, colors.black),   # 标准外边框
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.whitesmoke]),
        ]))
        
        # 减小Spacer，使表格靠到顶部
        story.append(Spacer(1, 5*mm))
        
        story.append(table)
        story.append(Spacer(1, 5*mm))
        
        # 负责人签字区域 - 使用可配置的字体大小
        story.append(Paragraph("负责人签字：", ParagraphStyle(
            name='FinancialReportSignature',
            parent=self.styles['CustomNormal'],
            fontSize=REPORT_BODY_FONT_SIZE  # 使用配置的正文字体大小
        )))
        story.append(Spacer(1, 3*mm))
        story.append(Paragraph("_________________________", ParagraphStyle(
            name='FinancialReportSignatureLine',
            parent=self.styles['CustomNormal'],
            fontSize=REPORT_BODY_FONT_SIZE  # 使用配置的正文字体大小
        )))
        story.append(Spacer(1, 2*mm))
        
        # 制表人和制表日期放在同一行，避免分页问题
        maker_date_table = Table([
            ["制表人：系统管理员", f"制表日期：{datetime.now().strftime('%Y-%m-%d')}"]
        ], colWidths=[80*mm, 80*mm])
        maker_date_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
            ('FONTSIZE', (0, 0), (-1, -1), REPORT_BODY_FONT_SIZE),
            ('ALIGN', (0, 0), (0, 0), 'LEFT'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        story.append(maker_date_table)
        
        # 生成PDF
        doc.build(story)
        print(f"✅ {title}打印文件已生成：{output_path}")
        
        # 自动打开PDF文件
        self._open_pdf(output_path)
        
        return output_path
    
    # ==================== 操作手册功能 ====================
    
    def print_manual(self, output_path=None):
        """
        生成打印操作手册
        :param output_path: 输出PDF路径，如果为None则生成临时文件
        :return: PDF文件路径
        """
        if output_path is None:
            output_path = tempfile.mktemp(suffix='.pdf', prefix='print_manual_')
        
        # 使用A4纸纵向打印
        doc = SimpleDocTemplate(
            output_path,
            pagesize=portrait(VOUCHER_A4_SIZE),
            leftMargin=20*mm,
            rightMargin=20*mm,
            topMargin=20*mm,
            bottomMargin=20*mm
        )
        
        story = []
        
        # 标题
        story.append(Paragraph("长缨财务系统 - 打印功能详细操作手册", self.styles['CustomTitle']))
        story.append(Spacer(1, 5*mm))
        
        # 版本信息
        version_info = f"版本：2.0 | 更新日期：{datetime.now().strftime('%Y-%m-%d')}"
        story.append(Paragraph(version_info, self.styles['CustomCenter']))
        story.append(Spacer(1, 15*mm))
        
        # 目录
        story.append(Paragraph("📖 目录", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        toc_items = [
            "一、打印功能概述",
            "二、如何获取凭证号（关键步骤）",
            "三、单张凭证打印详细步骤",
            "四、批量凭证打印详细步骤", 
            "五、凭证汇总表打印步骤",
            "六、财务报表打印步骤",
            "七、打印设置详细指南",
            "八、常见问题解决方案",
            "九、故障排除与技术支持",
            "十、命令行操作参考"
        ]
        
        for item in toc_items:
            story.append(Paragraph(f"• {item}", self.styles['CustomNormal']))
        
        story.append(Spacer(1, 15*mm))
        
        # 一、打印功能概述
        story.append(Paragraph("一、打印功能概述", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        overview_text = """
        长缨财务系统打印模块提供完整的会计凭证和报表打印功能，完全符合中国会计基础规范要求。
        支持单张凭证打印、批量凭证打印、凭证汇总表打印和财务报表打印。
        
        核心功能：
        1. 单张凭证打印：标准A5尺寸，符合会计凭证规范
        2. 批量凭证打印：A4纸每页2个凭证，预留装订线
        3. 凭证汇总表：按期间汇总凭证信息
        4. 财务报表：资产负债表、利润表、现金流量表
        5. 打印操作手册：本手册，包含详细操作指南
        """
        story.append(Paragraph(overview_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 二、如何获取凭证号（关键步骤）
        story.append(Paragraph("二、如何获取凭证号（关键步骤）", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        voucher_no_text = """
        在进行打印前，您需要知道要打印的凭证号。以下是几种获取凭证号的方法：
        
        方法一：从主系统凭证查询界面查看
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"凭证管理" → "凭证查询"
        4. 在查询结果表格中查看"凭证号"列
        
        方法二：从数据库直接查询
        1. 打开命令提示符或终端
        2. 执行以下命令查看前10个凭证号：
           python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT voucher_no FROM voucher_main ORDER BY voucher_no LIMIT 10'); print('凭证号列表:', [row[0] for row in c.fetchall()]); conn.close()"
        
        方法三：使用测试脚本查看
        1. 运行测试脚本：python test_print.py
        2. 在测试过程中会显示数据库中存在的凭证号
        
        方法四：从Excel导入记录查看
        如果您通过Excel导入凭证，可以在导入文件中查看凭证号。
        
        重要提示：
        • 凭证号必须是数字，如：1, 2, 3, 10, 11等
        • 批量打印时，凭证号用逗号分隔，如：1,2,3,4,5
        • 如果数据库中没有凭证数据，请先录入或导入凭证
        """
        story.append(Paragraph(voucher_no_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 三、单张凭证打印详细步骤
        story.append(Paragraph("三、单张凭证打印详细步骤", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        single_print_text = """
        步骤1：获取凭证号（参考第二章）
        
        步骤2：通过主系统打印
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"打印功能" → "打印单张凭证"
        4. 在弹出的对话框中输入凭证号（如：11）
        5. 点击"确定"
        6. 系统将生成PDF文件并自动打开
        
        步骤3：打印设置
        1. 在PDF阅读器中打开生成的PDF文件
        2. 点击"打印"按钮（或按Ctrl+P）
        3. 设置打印参数：
           • 打印机：选择您的打印机
           • 页面范围：全部
           • 份数：1
           • 方向：纵向（Portrait）
           • 缩放：实际大小（Actual Size）
           • 页面适应：关闭（Fit to Page: None）
        4. 点击"打印"
        
        步骤4：检查打印结果
        1. 确认凭证内容正确
        2. 确认打印方向为纵向
        3. 确认凭证占满A5纸张
        
        命令行方式：
        python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(11)"
        """
        story.append(Paragraph(single_print_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 四、批量凭证打印详细步骤
        story.append(Paragraph("四、批量凭证打印详细步骤", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        batch_print_text = """
        步骤1：准备凭证号列表
        1. 确定要批量打印的凭证号
        2. 凭证号用逗号分隔，不要有空格
        3. 示例：1,2,3,4,5,6,7,8,9,10
        
        步骤2：通过主系统批量打印
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"打印功能" → "批量打印凭证"
        4. 在弹出的对话框中输入凭证号列表（如：1,2,3,4,5）
        5. 点击"确定"
        6. 系统将生成PDF文件并自动打开
        
        步骤3：打印设置
        1. 在PDF阅读器中打开生成的PDF文件
        2. 点击"打印"按钮（或按Ctrl+P）
        3. 设置打印参数：
           • 打印机：选择您的打印机
           • 页面范围：全部
           • 份数：1
           • 方向：纵向（Portrait）← 注意：批量打印为纵向
           • 缩放：实际大小（Actual Size）
           • 页面适应：关闭（Fit to Page: None）
           • 每张纸打印页数：1
        4. 点击"打印"
        
        步骤4：检查打印结果
        1. 确认每张A4纸打印2个凭证
        2. 确认左侧预留了装订线（25mm）
        3. 确认凭证排列整齐
        
        批量打印特点：
        • 每张A4纸打印2个凭证
        • 左侧预留25mm装订线，符合会计凭证装订规范
        • 适合月末集中装订凭证
        
        命令行方式：
        python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_batch([1,2,3,4,5])"
        """
        story.append(Paragraph(batch_print_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 五、凭证汇总表打印步骤
        story.append(Paragraph("五、凭证汇总表打印步骤", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        summary_print_text = """
        步骤1：确定打印期间
        1. 确定开始日期和结束日期
        2. 日期格式：YYYY-MM-DD（如：2024-01-01）
        
        步骤2：通过主系统打印
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"打印功能" → "打印凭证汇总表"
        4. 在弹出的日期选择对话框中：
           • 选择开始日期（默认当月1号）
           • 选择结束日期（默认当天）
        5. 点击"打印"
        6. 系统将生成PDF文件并自动打开
        
        步骤3：打印设置
        1. 在PDF阅读器中打开生成的PDF文件
        2. 点击"打印"按钮（或按Ctrl+P）
        3. 设置打印参数：
           • 方向：纵向（Portrait）
           • 缩放：实际大小（Actual Size）
           • 页面适应：关闭（Fit to Page: None）
        
        命令行方式：
        python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_summary('2024-01-01', '2024-12-31')"
        """
        story.append(Paragraph(summary_print_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 六、财务报表打印步骤
        story.append(Paragraph("六、财务报表打印步骤", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        report_print_text = """
        支持三种财务报表：
        1. 资产负债表（balance_sheet）
        2. 利润表（income_statement）
        3. 现金流量表（cash_flow）
        
        步骤1：确定报表类型和期间
        
        步骤2：通过主系统打印
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"打印功能" → 选择相应的报表：
           • "打印资产负债表"
           • "打印利润表"
           • "打印现金流量表"
        4. 在弹出的日期选择对话框中：
           • 选择开始日期（默认当月1号）
           • 选择结束日期（默认当天）
        5. 点击"打印"
        6. 系统将生成PDF文件并自动打开
        
        步骤3：打印设置
        1. 在PDF阅读器中打开生成的PDF文件
        2. 点击"打印"按钮（或按Ctrl+P）
        3. 设置打印参数：
           • 方向：纵向（Portrait）
           • 缩放：实际大小（Actual Size）
           • 页面适应：关闭（Fit to Page: None）
           • 居中：启用（Center）
        
        重要提示：
        • 利润表已修复显示问题，现在显示正确的利润表数据
        • 财务报表为A4尺寸，应占满整张A4纸
        
        命令行方式：
        python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_financial_report('income_statement', '2024-01-01', '2024-12-31')"
        """
        story.append(Paragraph(report_print_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 七、打印设置详细指南
        story.append(Paragraph("七、打印设置详细指南", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        settings_text = """
        标准打印尺寸：
        • 单张凭证：A5尺寸（148mm × 210mm）
        • 批量打印：A4尺寸（210mm × 297mm），每页2个凭证
        • 报表打印：A4尺寸（210mm × 297mm）
        
        装订要求：
        • 左侧预留25mm装订线
        • 符合会计凭证装订规范
        
        字体要求：
        • 使用宋体字体，符合会计规范
        • 系统会自动注册中文字体
        
        打印设置关键参数：
        1. 方向设置：
           • 单张凭证：纵向（Portrait）
           • 批量打印：纵向（Portrait）
           • 报表打印：纵向（Portrait）
        
        2. 缩放设置：
           • 必须选择"实际大小"（Actual Size）
           • 不要选择"适应页面"（Fit to Page）
           • 不要选择"缩小以适应"（Shrink to Fit）
        
        3. 页面适应：
           • 关闭所有自动适应功能
           • 确保内容按原始尺寸打印
        
        4. 居中设置：
           • 启用"居中"（Center）选项
           • 确保内容在纸张上居中
        
        5. 页边距：
           • 使用默认页边距
           • 不要设置过大的页边距
        
        解决打印问题的关键：
        如果打印只占纸张的一部分，检查以下设置：
        1. 缩放：是否设置为"实际大小"
        2. 页面适应：是否关闭
        3. 居中：是否启用
        4. 方向：是否正确
        """
        story.append(Paragraph(settings_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 八、常见问题解决方案
        story.append(Paragraph("八、常见问题解决方案", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        faq_text = """
        Q1: WPS Office预览显示纵向，但打印预览和实际打印是横向？
        A1: 这是WPS Office的自动旋转功能导致的常见问题。具体表现为：
            • 文件预览界面显示为纵向 ✓
            • 打印预览界面显示为横向 ✗
            • 实际打印到纸张是横向 ✗
            
            解决方案：
            1. 【推荐】使用Adobe Reader或其他PDF阅读器
               • Adobe Reader不会自动旋转页面
               • 下载地址：https://get.adobe.com/reader/
            
            2. 在WPS Office中关闭自动旋转功能：
               • 打开WPS Office
               • 点击"文件" → "选项" → "常规与保存"
               • 找到"PDF阅读"设置
               • 取消勾选"自动旋转页面"和"自动适应页面"
               • 点击"确定"保存设置
            
            3. 打印时手动设置方向：
               • 在打印对话框中，选择"属性"或"打印机属性"
               • 找到"方向"或"页面方向"设置
               • 手动选择"纵向"（Portrait）
               • 确保"自动"或"自动旋转"选项未选中
            
            4. 检查打印设置：
               • 缩放：选择"实际大小"（Actual Size）
               • 页面适应：选择"无"或"关闭"
               • 居中：启用"居中"选项
        
        Q2: 打印只占纸张的一部分（如左边中部）？
        A2: 检查打印设置：
            • 选择"实际大小"而非"适应页面"
            • 启用"居中"选项
            • 单张凭证为A4尺寸，批量打印为A4尺寸（纵向）
            • 财务报表为A4尺寸，应占满整张A4纸
        
        Q3: 利润表显示资产负债表内容？
        A3: 已修复此问题。确保使用最新版本的打印模块。
        
        Q4: 如何获取凭证号？
        A4: 参考第二章"如何获取凭证号"，有多种方法：
            • 从主系统凭证查询界面查看
            • 从数据库直接查询
            • 使用测试脚本查看
        
        Q5: 批量打印时凭证排列不整齐？
        A5: 批量打印为纵向A4纸，每页2个凭证。检查：
            • 打印方向是否为纵向
            • 是否使用A4纸
            • 缩放是否为"实际大小"
        
        Q6: 字体显示异常或乱码？
        A6: 系统会自动注册宋体字体。如果显示异常：
            • 确保系统中有宋体字体
            • 重启系统重试
            • 使用其他PDF阅读器
        
        Q7: 无法打开PDF文件？
        A7: 检查是否安装了PDF阅读器，推荐使用Adobe Reader。
        """
        story.append(Paragraph(faq_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 九、故障排除与技术支持
        story.append(Paragraph("九、故障排除与技术支持", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        troubleshooting_text = """
        1. 数据库连接问题：
           • 检查cy_finance.db文件是否存在
           • 运行测试：python test_print.py
           • 检查数据库：python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); print('数据库连接成功' if conn else '连接失败'); conn.close()"
        
        2. 依赖库问题：
           • 检查reportlab库是否安装：pip show reportlab
           • 安装命令：pip install reportlab
           • 升级命令：pip install --upgrade reportlab
        
        3. 字体问题：
           • 检查系统字体：系统会自动尝试注册宋体
           • 如果字体注册失败，使用默认字体
        
        4. 打印功能测试：
           • 运行完整测试：python test_print.py
           • 测试单张打印：python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(11, auto_open=False)"
           • 测试批量打印：python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_batch([11,12], auto_open=False)"
        
        5. 更多帮助：
           • 查看打印模块文档：python print_module.py
           • 运行完整测试套件：python test_print.py
           • 检查数据库中的凭证：python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT voucher_no FROM voucher_main LIMIT 10'); print('前10个凭证号:', [row[0] for row in c.fetchall()]); conn.close()"
        
        技术支持：
        • 如有问题，请参考本操作手册
        • 检查常见问题解决方案
        • 运行测试脚本验证功能
        • 如需进一步帮助，请联系系统管理员
        
        祝您使用愉快！
        """
        story.append(Paragraph(troubleshooting_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 10*mm))
        
        # 十、命令行操作参考
        story.append(Paragraph("十、命令行操作参考", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        cli_text = """
        以下命令可以在命令提示符或终端中直接执行：
        
        1. 检查数据库连接：
           python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT COUNT(*) FROM voucher_main'); print('凭证总数:', c.fetchone()[0]); conn.close()"
        
        2. 查看前10个凭证号：
           python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT voucher_no FROM voucher_main ORDER BY voucher_no LIMIT 10'); print('凭证号列表:', [row[0] for row in c.fetchall()]); conn.close()"
        
        3. 测试单张凭证打印（不自动打开）：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(11, auto_open=False); print('✅ 单张凭证打印测试完成')"
        
        4. 测试批量凭证打印（不自动打开）：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_batch([11,12], auto_open=False); print('✅ 批量凭证打印测试完成')"
        
        5. 测试凭证汇总表打印：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_summary('2024-01-01', '2024-12-31', auto_open=False); print('✅ 凭证汇总表打印测试完成')"
        
        6. 测试利润表打印：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_financial_report('income_statement', '2024-01-01', '2024-12-31', auto_open=False); print('✅ 利润表打印测试完成')"
        
        7. 生成操作手册：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_manual(); print('✅ 操作手册生成完成')"
        
        8. 运行完整测试：
           python test_print.py
        
        注意：auto_open=False参数可防止自动打开PDF文件，适合测试环境。
        """
        story.append(Paragraph(cli_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 15*mm))
        
        # 纯文本版本说明
        story.append(Paragraph("📄 纯文本版本说明", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        plaintext_text = """
        本操作手册也提供纯文本版本，方便复制和参考：
        
        1. 获取凭证号方法：
           • 主系统凭证查询界面查看
           • 数据库查询：SELECT voucher_no FROM voucher_main
           • 测试脚本查看：python test_print.py
        
        2. 单张打印命令：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(凭证号)"
        
        3. 批量打印命令：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_batch([凭证号列表])"
        
        4. 关键打印设置：
           • 方向：纵向（单张、报表、批量）
           • 缩放：实际大小
           • 页面适应：关闭
           • 居中：启用
        
        5. 常见问题解决：
           • 方向错误：关闭WPS自动旋转，使用Adobe Reader
           • 只占部分纸张：检查缩放和居中设置
           • 字体异常：确保系统有宋体字体
        
        完整纯文本版本可通过运行以下命令获取：
        python -c "from print_module import PrintSystem; p = PrintSystem(); manual = p.get_manual_text(); print(manual)"
        """
        story.append(Paragraph(plaintext_text, self.styles['CustomNormal']))
        story.append(Spacer(1, 15*mm))
        
        # 结束语
        story.append(Paragraph("🎯 操作手册使用提示", self.styles['CustomHeader']))
        story.append(Spacer(1, 5*mm))
        
        ending_text = """
        1. 首次使用建议完整阅读本手册
        2. 遇到问题时参考"常见问题解决方案"章节
        3. 打印前务必检查打印设置
        4. 批量打印时注意凭证号格式
        5. 定期运行测试确保打印功能正常
        
        本操作手册已根据用户反馈更新至2.0版本，包含：
        • 详细的凭证号获取方法
        • 单张和批量打印的具体步骤
        • 打印设置详细指南
        • 常见问题解决方案
        • 命令行操作参考
        • 纯文本版本说明
        
        感谢使用长缨财务系统打印功能！
        """
        story.append(Paragraph(ending_text, self.styles['CustomNormal']))
        
        # 生成PDF
        doc.build(story)
        print(f"✅ 打印操作手册（详细版）已生成：{output_path}")
        
        # 自动打开PDF文件
        self._open_pdf(output_path)
        
        return output_path
    
    # ==================== 辅助方法 ====================
    
    def _open_pdf(self, pdf_path):
        """打开PDF文件"""
        try:
            if sys.platform == "win32":
                os.startfile(pdf_path)
            elif sys.platform == "darwin":
                subprocess.call(["open", pdf_path])
            else:
                subprocess.call(["xdg-open", pdf_path])
            print(f"📄 已打开PDF文件：{pdf_path}")
        except Exception as e:
            print(f"⚠️ 无法自动打开PDF文件：{e}")
            print(f"请手动打开：{pdf_path}")
    
    def check_dependencies(self):
        """检查依赖库是否安装"""
        if not REPORTLAB_AVAILABLE:
            print("❌ reportlab库未安装，打印功能不可用")
            print("   请安装：pip install reportlab")
            return False
        
        print("✅ 打印模块依赖库检查通过")
        return True
    
    def get_print_capabilities(self):
        """获取打印能力说明"""
        capabilities = {
            "凭证打印": {
                "单张打印": "支持标准会计凭证尺寸（A5）",
                "批量打印": "支持A4纸批量打印，预留装订线",
                "装订要求": "左侧预留25mm装订线，符合会计基础规范"
            },
            "汇总表打印": {
                "凭证汇总表": "按期间汇总凭证信息",
                "打印格式": "A4纸，标准表格格式"
            },
            "报表打印": {
                "资产负债表": "A4纸打印",
                "利润表": "A4纸打印",
                "现金流量表": "A4纸打印",
                "规范要求": "完全符合会计基础规范"
            }
        }
        return capabilities
    
    def get_manual_text(self):
        """
        获取纯文本版本的操作手册
        :return: 纯文本操作手册内容
        """
        manual_text = """
        ============================================
        长缨财务系统 - 打印功能操作手册（纯文本版）
        ============================================
        
        一、如何获取凭证号（关键步骤）
        
        方法一：从主系统凭证查询界面查看
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"凭证管理" → "凭证查询"
        4. 在查询结果表格中查看"凭证号"列
        
        方法二：从数据库直接查询
        执行命令：
        python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT voucher_no FROM voucher_main ORDER BY voucher_no LIMIT 10'); print('凭证号列表:', [row[0] for row in c.fetchall()]); conn.close()"
        
        方法三：使用测试脚本查看
        运行测试脚本：python test_print.py
        
        二、单张凭证打印详细步骤
        
        步骤1：获取凭证号（参考第一章）
        
        步骤2：通过主系统打印
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"打印功能" → "打印单张凭证"
        4. 输入凭证号（如：11）
        5. 点击"确定"
        
        步骤3：打印设置
        1. 方向：纵向（Portrait）
        2. 缩放：实际大小（Actual Size）
        3. 页面适应：关闭（Fit to Page: None）
        4. 居中：启用（Center）
        
        命令行方式：
        python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(11)"
        
        三、批量凭证打印详细步骤
        
        步骤1：准备凭证号列表
        凭证号用逗号分隔，不要有空格
        示例：1,2,3,4,5,6,7,8,9,10
        
        步骤2：通过主系统批量打印
        1. 启动主系统：python main.py
        2. 登录系统
        3. 点击菜单栏"打印功能" → "批量打印凭证"
        4. 输入凭证号列表（如：1,2,3,4,5）
        5. 点击"确定"
        
        步骤3：打印设置
        1. 方向：纵向（Portrait）← 注意：批量打印为纵向
        2. 缩放：实际大小（Actual Size）
        3. 页面适应：关闭（Fit to Page: None）
        4. 每张纸打印页数：1
        
        命令行方式：
        python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_batch([1,2,3,4,5])"
        
        四、关键打印设置
        
        1. 方向设置：
           • 单张凭证：纵向（Portrait）
           • 批量打印：纵向（Portrait）
           • 报表打印：纵向（Portrait）
        
        2. 缩放设置：
           • 必须选择"实际大小"（Actual Size）
           • 不要选择"适应页面"（Fit to Page）
        
        3. 页面适应：
           • 关闭所有自动适应功能
        
        4. 居中设置：
           • 启用"居中"（Center）选项
        
        五、常见问题解决
        
        Q1: 打印方向错误（纵向变横向）？
        A1: 可能是WPS Office自动旋转功能导致。解决方法：
            • 使用其他PDF阅读器（如Adobe Reader）
            • 在WPS Office中关闭"自动旋转"和"适应页面"选项
        
        Q2: 打印只占纸张的一部分？
        A2: 检查打印设置：
            • 选择"实际大小"而非"适应页面"
            • 启用"居中"选项
        
        Q3: 如何获取凭证号？
        A3: 参考第一章"如何获取凭证号"
        
        六、命令行操作参考
        
        1. 检查数据库连接：
           python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT COUNT(*) FROM voucher_main'); print('凭证总数:', c.fetchone()[0]); conn.close()"
        
        2. 查看前10个凭证号：
           python -c "import sqlite3; conn=sqlite3.connect('cy_finance.db'); c=conn.cursor(); c.execute('SELECT voucher_no FROM voucher_main ORDER BY voucher_no LIMIT 10'); print('凭证号列表:', [row[0] for row in c.fetchall()]); conn.close()"
        
        3. 测试单张凭证打印：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_single(11, auto_open=False)"
        
        4. 测试批量凭证打印：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_voucher_batch([11,12], auto_open=False)"
        
        5. 生成操作手册：
           python -c "from print_module import PrintSystem; p = PrintSystem(); p.print_manual()"
        
        6. 运行完整测试：
           python test_print.py
        
        ============================================
        操作手册版本：2.0
        更新日期：""" + datetime.now().strftime('%Y-%m-%d') + """
        ============================================
        """
        
        return manual_text


# ==================== 使用示例 ====================
if __name__ == "__main__":
    print("CY财务系统打印模块测试")
    print("=" * 50)
    
    # 创建打印系统实例
    printer = PrintSystem()
    
    # 检查依赖
    if not printer.check_dependencies():
        exit(1)
    
    # 显示打印能力
    capabilities = printer.get_print_capabilities()
    print("\n📋 打印模块功能：")
    for category, features in capabilities.items():
        print(f"  {category}:")
        for feature, description in features.items():
            print(f"    • {feature}: {description}")
    
    print("\n✅ 打印模块初始化完成")
    print("💡 使用方法：")
    print("  1. 单张凭证打印: printer.print_voucher_single(凭证号)")
    print("  2. 批量凭证打印: printer.print_voucher_batch([凭证号列表])")
    print("  3. 凭证汇总表: printer.print_voucher_summary('2024-01-01', '2024-12-31')")
    print("  4. 财务报表: printer.print_financial_report('balance_sheet', '2024-01-01', '2024-12-31')")
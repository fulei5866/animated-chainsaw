# config.py
from db_config import DB_PATH  # 复用原有配置

# ========== 新增 MySQL 连接配置 ==========
MYSQL_CONFIG = {
    "host": "localhost",       # MySQL地址
    "port": 3306,              # 默认端口
    "user": "root",            # 你的MySQL用户名
    "password": "123456",  # 替换为实际密码
    "database": "cy_finance",  # 项目专用数据库
    "charset": "utf8mb4"       # 字符集
}
# =======================================

VOUCHER_TABLE = "voucher"
TEMPLATE_SAVE_PATH = "./凭证导入模板.xlsx"
# 新增「审核人」列
TEMPLATE_COLUMNS = [
    "凭证日期", "凭证号", "附件数", "摘要", "会计科目",
    "借方金额", "贷方金额", "制单人", "审核人"
]
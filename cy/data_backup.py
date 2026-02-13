import os
import shutil
from datetime import datetime
from db_config import DB_PATH  # 从你的配置文件导入数据库路径

# 备份存储目录
BACKUP_DIR = "./backups"
os.makedirs(BACKUP_DIR, exist_ok=True)

def backup_database():
    """执行数据库备份，生成带时间戳的备份文件"""
    try:
        # 生成带时间戳的备份文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"cy_finance_backup_{timestamp}.db"
        backup_path = os.path.join(BACKUP_DIR, backup_filename)

        # 复制数据库文件
        shutil.copy2(DB_PATH, backup_path)
        print(f"✅ 数据库备份成功：{backup_path}")
        return True
    except Exception as e:
        print(f"❌ 备份失败：{str(e)}")
        return False

def clean_old_backups(keep_days=7):
    """清理过期备份，默认保留最近7天的文件"""
    now = datetime.now()
    for filename in os.listdir(BACKUP_DIR):
        file_path = os.path.join(BACKUP_DIR, filename)
        if os.path.isfile(file_path):
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            if (now - file_mtime).days > keep_days:
                os.remove(file_path)
                print(f"🗑️ 清理过期备份：{filename}")

if __name__ == "__main__":
    backup_database()
    clean_old_backups()
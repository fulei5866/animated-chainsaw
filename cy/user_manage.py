import sqlite3
from db_config import DB_PATH

def create_user_table():
    """创建用户表（首次运行自动执行）"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 创建表（如果不存在）
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user',  -- Possible values: 'admin' or 'user'
        permissions TEXT DEFAULT '{}',  -- JSON格式的权限字段
        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 检查表结构，添加缺失的列
    try:
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        # 如果缺少permissions列，则添加
        if 'permissions' not in columns:
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN permissions TEXT DEFAULT '{}'")
                print("已添加permissions列到users表")
            except Exception as e:
                print(f"添加permissions列失败: {e}")
                # 如果添加列失败，可能是表不存在，重新创建表
                cursor.execute("DROP TABLE IF EXISTS users")
                cursor.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    permissions TEXT DEFAULT '{}',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """)
                print("已重新创建users表")
    except Exception as e:
        # 如果PRAGMA失败，表可能不存在，创建表
        print(f"检查表结构失败: {e}")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            permissions TEXT DEFAULT '{}',
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
    
    # 创建默认管理员账户（如果不存在）
    cursor.execute("SELECT COUNT(*) FROM users WHERE username='admin'")
    if cursor.fetchone()[0] == 0:
        # 默认管理员权限：所有权限
        admin_permissions = {
            "can_manage_users": True,
            "can_manage_subjects": True,
            "can_manage_vouchers": True,
            "can_delete_vouchers": True,
            "can_audit_vouchers": True,
            "can_manage_ocr_config": True,
            "can_manage_voucher_rules": True,
            "can_backup_restore": True,
            "can_view_reports": True,
            "can_import_export": True
        }
        import json
        cursor.execute("INSERT INTO users (username, password, role, permissions) VALUES (?, ?, ?, ?)",
                      ("admin", "123456", "admin", json.dumps(admin_permissions)))
        print("默认管理员账户已创建：用户名=admin，密码=123456")
    else:
        # 更新现有管理员账户的权限（如果权限为空）
        cursor.execute("SELECT permissions FROM users WHERE username='admin'")
        result = cursor.fetchone()
        if result and (not result[0] or result[0] == '{}'):
            admin_permissions = {
                "can_manage_users": True,
                "can_manage_subjects": True,
                "can_manage_vouchers": True,
                "can_delete_vouchers": True,
                "can_audit_vouchers": True,
                "can_manage_ocr_config": True,
                "can_manage_voucher_rules": True,
                "can_backup_restore": True,
                "can_view_reports": True,
                "can_import_export": True
            }
            import json
            cursor.execute("UPDATE users SET permissions=? WHERE username='admin'",
                          (json.dumps(admin_permissions),))
            print("已更新管理员账户权限")
    
    conn.commit()
    conn.close()

def add_user(username, password, role="user", permissions=None):
    """新增用户"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        import json
        if permissions is None:
            # 默认用户权限
            permissions = {
                "can_manage_users": False,
                "can_manage_subjects": False,
                "can_manage_vouchers": True,
                "can_delete_vouchers": False,
                "can_audit_vouchers": False,
                "can_manage_ocr_config": False,
                "can_manage_voucher_rules": False,
                "can_backup_restore": False,
                "can_view_reports": True,
                "can_import_export": True
            }
        
        cursor.execute("INSERT INTO users (username, password, role, permissions) VALUES (?, ?, ?, ?)",
                      (username, password, role, json.dumps(permissions)))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # 用户名重复
    finally:
        conn.close()

def get_user_permissions(username):
    """获取用户权限"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT permissions FROM users WHERE username=?", (username,))
        result = cursor.fetchone()
        if result and result[0]:
            import json
            return json.loads(result[0])
        return {}
    finally:
        conn.close()

def authenticate_user(username, password):
    """用户认证"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, username, role, permissions FROM users WHERE username=? AND password=?", 
                      (username, password))
        result = cursor.fetchone()
        if result:
            import json
            return {
                "id": result[0],
                "username": result[1],
                "role": result[2],
                "permissions": json.loads(result[3]) if result[3] else {}
            }
        return None
    finally:
        conn.close()

def get_user_list():
    """获取用户列表"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, username, role, create_time FROM users ORDER BY id")
        return cursor.fetchall()
    finally:
        conn.close()

def update_user(user_id, password=None, role=None, permissions=None):
    """更新用户信息"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        import json
        if password and role and permissions:
            cursor.execute("UPDATE users SET password=?, role=?, permissions=? WHERE id=?",
                          (password, role, json.dumps(permissions), user_id))
        elif password and role:
            cursor.execute("UPDATE users SET password=?, role=? WHERE id=?",
                          (password, role, user_id))
        elif password:
            cursor.execute("UPDATE users SET password=? WHERE id=?",
                          (password, user_id))
        elif role and permissions:
            cursor.execute("UPDATE users SET role=?, permissions=? WHERE id=?",
                          (role, json.dumps(permissions), user_id))
        elif role:
            cursor.execute("UPDATE users SET role=? WHERE id=?",
                          (role, user_id))
        elif permissions:
            cursor.execute("UPDATE users SET permissions=? WHERE id=?",
                          (json.dumps(permissions), user_id))
        
        conn.commit()
        return True
    except Exception as e:
        print(f"更新用户失败: {e}")
        return False
    finally:
        conn.close()

def delete_user(user_id):
    """删除用户"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
        return True
    except Exception as e:
        print(f"删除用户失败: {e}")
        return False
    finally:
        conn.close()

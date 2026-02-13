import pymysql
from pymysql.err import OperationalError
import warnings
warnings.filterwarnings("ignore")

class MySQLHelper:
    """MySQL单例类，全项目共用一个连接"""
    _instance = None
    _conn = None

    # MySQL配置（已填你的账号密码）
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
        """初始化/重连MySQL连接"""
        try:
            if cls._conn and not cls._conn.open:
                cls._conn = None
            if cls._conn is None:
                cls._conn = pymysql.connect(**cls.MYSQL_CONFIG)
            cls._cursor = cls._conn.cursor()
            print("✅ MySQL数据库连接成功！")
        except OperationalError as e:
            raise Exception(f"❌ MySQL连接失败：{e}\n请检查：1.MySQL服务是否启动 2.账号密码是否正确 3.3306端口是否开放")

    @property
    def cursor(self):
        try:
            self._cursor.execute("SELECT 1")
        except:
            self._init_connection()
        return self._cursor

    @property
    def conn(self):
        return self._conn

    # 查单条数据
    def query_one(self, sql, params=None):
        self.cursor.execute(sql, params or ())
        return self.cursor.fetchone()

    # 查多条数据
    def query_all(self, sql, params=None):
        self.cursor.execute(sql, params or ())
        return self.cursor.fetchall()

    # 增删改操作
    def execute(self, sql, params=None):
        try:
            affected = self.cursor.execute(sql, params or ())
            self.conn.commit()
            return affected
        except Exception as e:
            self.conn.rollback()
            raise Exception(f"❌ SQL执行失败：{e}\nSQL: {sql}\nParams: {params}")

    # 关闭连接
    def close(self):
        if self._conn and self._conn.open:
            self._cursor.close()
            self._conn.close()
            MySQLHelper._instance = None
            print("✅ MySQL连接已关闭")

# 全局共用的MySQL实例（所有文件导入这个即可）
db = MySQLHelper()
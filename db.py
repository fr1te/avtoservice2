import hashlib
import pymysql

from config import DB_CONFIG


def connect():
    return pymysql.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        database=DB_CONFIG["database"],
        charset="utf8mb4",
        connect_timeout=DB_CONFIG.get("connection_timeout", 8),
    )


def query(sql, params=()):
    con = connect()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params)
            columns = [d[0] for d in cur.description]
            rows = cur.fetchall()
            return columns, rows
    finally:
        con.close()


def execute(sql, params=()):
    con = connect()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params)
        con.commit()
        return cur.rowcount
    finally:
        con.close()


def scalar(sql, params=()):
    _, rows = query(sql, params)
    return rows[0][0] if rows else None


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class Error(Exception):
    pass


class IntegrityError(Exception):
    def __init__(self, errno=0, message=""):
        super().__init__(message)
        self.errno = errno
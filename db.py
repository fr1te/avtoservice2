import hashlib
import os
import sqlite3

# --- Попытка подключиться к MySQL, если доступен ---
import pymysql

from config import DB_CONFIG


def _sqlite_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "avtoservis.db")


def _init_sqlite():
    con = sqlite3.connect(_sqlite_path())
    cur = con.cursor()

    # Проверяем, есть ли уже таблица users
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if cur.fetchone():
        con.close()
        return

    cur.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );

        CREATE TABLE body_types (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL);
        CREATE TABLE engine_types (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL);
        CREATE TABLE specializations (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL);
        CREATE TABLE work_types (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL);
        CREATE TABLE order_statuses (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL);

        CREATE TABLE cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            model TEXT NOT NULL,
            body_type_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            engine_type_id INTEGER NOT NULL,
            plate TEXT UNIQUE NOT NULL,
            mileage INTEGER NOT NULL,
            owner TEXT NOT NULL,
            phone TEXT
        );

        CREATE TABLE masters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            experience INTEGER NOT NULL,
            specialization_id INTEGER NOT NULL,
            phone TEXT
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            car_id INTEGER NOT NULL,
            master_id INTEGER NOT NULL,
            work_type_id INTEGER NOT NULL,
            description TEXT,
            received_date TEXT NOT NULL,
            issued_date TEXT,
            cost REAL NOT NULL,
            status_id INTEGER NOT NULL
        );
    """)

    # Демо-данные
    cur.executemany("INSERT INTO body_types (name) VALUES (?)",
                    [("Седан",), ("Хэтчбек",), ("Универсал",), ("Кроссовер",),
                     ("Внедорожник",), ("Минивэн",), ("Купе",)])
    cur.executemany("INSERT INTO engine_types (name) VALUES (?)",
                    [("Бензиновый",), ("Дизельный",), ("Гибридный",),
                     ("Электрический",), ("Газ/бензин",)])
    cur.executemany("INSERT INTO specializations (name) VALUES (?)",
                    [("Моторист",), ("Автоэлектрик",), ("Кузовной ремонт",),
                     ("Диагност",), ("Ходовая часть и тормоза",), ("Шиномонтаж",)])
    cur.executemany("INSERT INTO work_types (name) VALUES (?)",
                    [("Плановое ТО",), ("Диагностика",), ("Замена масла и фильтров",),
                     ("Ремонт двигателя",), ("Ремонт ходовой части",),
                     ("Замена тормозных колодок",), ("Кузовной ремонт",),
                     ("Шиномонтаж",), ("Автоэлектрика",)])
    cur.executemany("INSERT INTO order_statuses (name) VALUES (?)",
                    [("Принят",), ("Диагностика",), ("Ожидает запчасти",),
                     ("В работе",), ("Готов к выдаче",), ("Выдан",), ("Отменён",)])

    # Админ по умолчанию: login=admin, password=admin
    cur.execute("INSERT INTO users (login, password_hash) VALUES (?, ?)",
                ("admin", hashlib.sha256("admin".encode()).hexdigest()))

    cur.executemany(
        "INSERT INTO cars (brand, model, body_type_id, year, engine_type_id, plate, mileage, owner, phone) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [("Toyota", "Camry", 1, 2018, 1, "А123ВС77", 86500, "Иванов Сергей Петрович", "+7 900 111-22-33"),
         ("Volkswagen", "Polo", 1, 2016, 1, "В456ЕК77", 124300, "Соколова Анна Викторовна", "+7 900 222-33-44"),
         ("Kia", "Sportage", 4, 2020, 2, "Е789КХ97", 58200, "Морозов Денис Алексеевич", "+7 900 333-44-55"),
         ("Hyundai", "Solaris", 1, 2019, 1, "К321МН99", 71000, "Лебедева Ольга Игоревна", "+7 900 444-55-66"),
         ("Ford", "Focus", 2, 2014, 1, "М654ОР50", 168900, "Васильев Павел Николаевич", "+7 900 555-66-77"),
         ("Toyota", "RAV4", 4, 2021, 3, "Н987СТ77", 34700, "Зайцева Марина Андреевна", "+7 900 666-77-88")])

    cur.executemany(
        "INSERT INTO masters (full_name, experience, specialization_id, phone) VALUES (?, ?, ?, ?)",
        [("Петров Алексей Николаевич", 12, 1, "+7 911 100-10-10"),
         ("Смирнов Дмитрий Олегович", 8, 2, "+7 911 200-20-20"),
         ("Кузнецов Игорь Васильевич", 15, 3, "+7 911 300-30-30"),
         ("Орлов Максим Андреевич", 5, 4, "+7 911 400-40-40"),
         ("Фёдоров Артём Сергеевич", 7, 5, "+7 911 500-50-50")])

    cur.executemany(
        "INSERT INTO orders (car_id, master_id, work_type_id, description, received_date, issued_date, cost, status_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(1, 1, 3, "Замена масла и масляного фильтра", "2026-11-20", "2026-11-20", 4500.00, 6),
         (2, 5, 6, "Замена передних колодок и дисков", "2026-11-25", "2026-11-26", 7800.00, 6),
         (3, 4, 2, "Компьютерная диагностика, горит Check Engine", "2026-12-03", None, 1500.00, 2),
         (4, 2, 9, "Не работает стартер", "2026-12-10", None, 6200.00, 3),
         (5, 1, 4, "Замена ремня ГРМ и ролика", "2026-12-14", None, 18500.00, 4),
         (6, 3, 7, "Покраска переднего бампера после царапины", "2026-12-16", None, 25000.00, 4),
         (1, 1, 1, "Плановое ТО-60", "2026-12-19", None, 9800.00, 1),
         (2, 5, 5, "Люфт в подвеске, замена стоек", "2026-12-20", None, 12400.00, 5)])

    con.commit()
    con.close()


def _mysql_available():
    try:
        con = pymysql.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            connect_timeout=3,
        )
        con.close()
        return True
    except Exception:
        return False


# Решаем один раз при старте: MySQL или SQLite
USE_MYSQL = _mysql_available()
if not USE_MYSQL:
    _init_sqlite()


def query(sql, params=()):
    if USE_MYSQL:
        con = pymysql.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            charset="utf8mb4",
            connect_timeout=8,
        )
        try:
            with con.cursor() as cur:
                cur.execute(sql, params)
                columns = [d[0] for d in cur.description]
                rows = cur.fetchall()
                return columns, rows
        finally:
            con.close()
    else:
        con = sqlite3.connect(_sqlite_path())
        try:
            cur = con.cursor()
            cur.execute(sql.replace("%s", "?"), params)
            columns = [d[0] for d in cur.description]
            rows = cur.fetchall()
            return columns, rows
        finally:
            con.close()


def execute(sql, params=()):
    if USE_MYSQL:
        con = pymysql.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            charset="utf8mb4",
            connect_timeout=8,
        )
        try:
            with con.cursor() as cur:
                cur.execute(sql, params)
            con.commit()
            return cur.rowcount
        finally:
            con.close()
    else:
        con = sqlite3.connect(_sqlite_path())
        try:
            cur = con.cursor()
            cur.execute(sql.replace("%s", "?"), params)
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

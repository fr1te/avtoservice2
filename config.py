import os

DB_CONFIG = {
    "host": os.getenv("AS_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("AS_DB_PORT", "3306")),
    "user": os.getenv("AS_DB_USER", "autoservice"),
    "password": os.getenv("AS_DB_PASSWORD", "MyPass123"),
    "database": os.getenv("AS_DB_NAME", "avtoservis"),
    "charset": "utf8mb4",
    "connection_timeout": 8,
}
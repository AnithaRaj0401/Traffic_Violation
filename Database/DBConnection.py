import os
import mysql.connector

# Defaults match MySQL Workbench "Local instance MySQL80"
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3307"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "admin")
DB_NAME = os.getenv("DB_NAME", "traffic_db")

def get_server_connection(database=DB_NAME):
    """Establish and return a MySQL database connection."""
    config = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if database:
        config["database"] = database
    return mysql.connector.connect(**config)
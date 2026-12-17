from config.config import DB_CONFIG
import pymysql

conn = pymysql.connect(**DB_CONFIG)
print("Connected successfully to:", DB_CONFIG["database"])
conn.close()

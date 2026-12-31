import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

def connect():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"), port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"), password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "sentinelpay"), autocommit=True)

def query(sql, params=None):
    con = connect()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall() if cur.with_rows else cur.lastrowid
    finally:
        con.close()

def process_transaction(kind, src, dst, amount, note, admin):
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("CALL sp_process_transaction(%s,%s,%s,%s,%s,%s,@id,@st,@msg)",
                    (kind, src, dst, amount, note, admin))
        cur.execute("SELECT @id,@st,@msg")
        return cur.fetchone()
    finally:
        con.close()

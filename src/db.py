import os
import sqlite3
from contextlib import closing

from cryptography.fernet import Fernet
from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv()

class Database:
  def __init__(self):
    self.db_file = "shellys.db"
    self.fernet = Fernet(os.environ["FERNET_KEY"])
    self.create()

  def create(self):
    with closing(sqlite3.connect(self.db_file)) as con, con:
      con.execute("""
        CREATE TABLE IF NOT EXISTS devices (
          id       INTEGER PRIMARY KEY AUTOINCREMENT,
          name     TEXT NOT NULL,
          host     TEXT NOT NULL,
          password BLOB NOT NULL
        )
      """)
      con.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_devices_name ON devices (name)"
      )

  def add_device(self, name: str, host: str, password: str):
    token = self.fernet.encrypt(password.encode())
    try:
      with closing(sqlite3.connect(self.db_file)) as con, con:
        con.execute(
          "INSERT INTO devices (name, host, password) VALUES (?, ?, ?)",
          (name, host, token),
        )
    except sqlite3.IntegrityError:
      raise HTTPException(409, "Ya existe un dispositivo con ese nombre")

  def get_device(self, name: str):
    with closing(sqlite3.connect(self.db_file)) as con:
      row = con.execute(
        "SELECT name, host, password FROM devices WHERE name = ?",
        (name,),
      ).fetchone()

    if row is None:
      raise HTTPException(404, "Dispositivo no encontrado")

    return {
      "name": row[0],
      "host": row[1],
      "password": self.fernet.decrypt(row[2]).decode(),
    }

  def list_devices(self):
    with closing(sqlite3.connect(self.db_file)) as con:
      rows = con.execute("SELECT name, host, password FROM devices").fetchall()

    return [
      {"name": n, "host": h, "password": self.fernet.decrypt(p).decode()}
      for n, h, p in rows
    ]

db = Database()

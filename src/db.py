import os
import sqlite3
from contextlib import closing

from cryptography.fernet  import Fernet
from dotenv               import load_dotenv
from fastapi              import HTTPException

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
      con.execute("""
        CREATE TABLE IF NOT EXISTS cameras (
          name     TEXT PRIMARY KEY,
          host     TEXT NOT NULL,
          password BLOB NOT NULL
        )
      """)
      con.execute("""
        CREATE TABLE IF NOT EXISTS alarms (
          name      TEXT PRIMARY KEY,
          host      TEXT NOT NULL,
          device_id TEXT NOT NULL,
          local_key BLOB NOT NULL,
          version   REAL NOT NULL
        )
      """)

  # === HELPERS === #

  def _add(self, table: str, name: str, host: str, password: str):
    token = self.fernet.encrypt(password.encode())
    try:
      with closing(sqlite3.connect(self.db_file)) as con, con:
        con.execute(
          f"INSERT INTO {table} (name, host, password) VALUES (?, ?, ?)",
          (name, host, token),
        )
    except sqlite3.IntegrityError:
      raise HTTPException(409, "Ya existe un dispositivo con ese nombre")

  def _list(self, table: str):
    with closing(sqlite3.connect(self.db_file)) as con:
      rows = con.execute(f"SELECT name, host, password FROM {table}").fetchall()
    return [
      {"name": n, "host": h, "password": self.fernet.decrypt(p).decode()}
      for n, h, p in rows
    ]

  def _delete(self, table: str, name: str):
    with closing(sqlite3.connect(self.db_file)) as con, con:
      cur = con.execute(f"DELETE FROM {table} WHERE name = ?", (name,))
    if cur.rowcount == 0:
      raise HTTPException(404, "Dispositivo no encontrado")

  # === LIGHTS === #

  def add_device(self, name: str, host: str, password: str):
    self._add("devices", name, host, password)

  def list_devices(self):
    return self._list("devices")

  def get_device(self, name: str):
    for device in self.list_devices():
      if device["name"] == name:
        return device
    raise HTTPException(404, "Dispositivo no encontrado")

  def delete_device(self, name: str):
    self._delete("devices", name)

  # === CAMERAS === #

  def add_camera(self, name: str, host: str, password: str):
    self._add("cameras", name, host, password)

  def list_cameras(self):
    return self._list("cameras")

  def get_camera(self, name: str):
    for camera in self.list_cameras():
      if camera["name"] == name:
        return camera
    raise HTTPException(404, "Cámara no encontrada")

  def delete_camera(self, name: str):
    self._delete("cameras", name)

  # === ALARMS === #

  def add_alarm(self, name: str, host: str, device_id: str, local_key: str, version: float):
    token = self.fernet.encrypt(local_key.encode())
    try:
      with closing(sqlite3.connect(self.db_file)) as con, con:
        con.execute(
          "INSERT INTO alarms (name, host, device_id, local_key, version) VALUES (?, ?, ?, ?, ?)",
          (name, host, device_id, token, version),
        )
    except sqlite3.IntegrityError:
      raise HTTPException(409, "Ya existe una alarma con ese nombre")

  def list_alarms(self):
    with closing(sqlite3.connect(self.db_file)) as con:
      rows = con.execute(
        "SELECT name, host, device_id, local_key, version FROM alarms"
      ).fetchall()
    return [
      {
        "name": n,
        "host": h,
        "device_id": d,
        "local_key": self.fernet.decrypt(k).decode(),
        "version": v,
      }
      for n, h, d, k, v in rows
    ]

  def get_alarm(self, name: str):
    for alarm in self.list_alarms():
      if alarm["name"] == name:
        return alarm
    raise HTTPException(404, "Alarma no encontrada")

  def delete_alarm(self, name: str):
    self._delete("alarms", name)

db = Database()

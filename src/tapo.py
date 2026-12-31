from typing import Literal, get_args

from fastapi  import APIRouter, HTTPException
from pydantic import BaseModel

from src.cameras  import Tapo_Camera
from src.db       import db

router = APIRouter(prefix="/api/v1/tapo", tags=["cameras"])

Function = Literal["privacy", "person", "motion", "alarm"]
connected: dict[str, Tapo_Camera] = {}

class Camera(BaseModel):
  name: str
  host: str
  password: str

class Value(BaseModel):
  value: bool

def get_connection(data: dict) -> Tapo_Camera:
  name = data["name"]
  if name not in connected:
    camera = Tapo_Camera(data["host"], data["password"])
    camera.connect()
    connected[name] = camera
  return connected[name]

@router.get("/cameras")
def list_cameras():
  result = []
  for data in db.list_cameras():
    item = {"name": data["name"], "host": data["host"], "online": False, "functions": {}}
    result.append(item)
    try:
      camera = get_connection(data)
    except ConnectionError:
      continue

    for function in get_args(Function):
      try:
        item["functions"][function] = camera.check_f_status(function)
        item["online"] = True
      except Exception:
        item["functions"][function] = None  # no disponible

    if not item["online"]:
      connected.pop(data["name"], None)  # reconectar la proxima vez
  return result

@router.post("/add-camera", status_code=201)
def add_camera(camera: Camera):
  try:
    Tapo_Camera(camera.host, camera.password).connect()
  except ConnectionError as e:
    raise HTTPException(502, str(e))
  db.add_camera(camera.name, camera.host, camera.password)
  return {"name": camera.name, "host": camera.host}

@router.put("/{name}/{function}")
def set_function(name: str, function: Function, body: Value):
  data = db.get_camera(name)
  try:
    get_connection(data).set_f_value(function, body.value)
  except Exception as e:
    connected.pop(name, None)
    raise HTTPException(502, f"Error de la camara: {e}")
  return {"function": function, "value": body.value}

@router.delete("/{name}", status_code=204)
def delete_camera(name: str):
  db.delete_camera(name)
  connected.pop(name, None)

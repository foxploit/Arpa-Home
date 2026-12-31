from threading  import Lock
from typing     import Literal, get_args

from fastapi  import APIRouter, HTTPException
from pydantic import BaseModel

from src.alarm  import Alarm
from src.db     import db

router = APIRouter(prefix="/api/v1/tuya", tags=["alarms"])

Function = Literal["arm_state", "horn"]
connected: dict[str, Alarm] = {}
lock = Lock()  # la conexion persistente no se puede usar a la vez desde dos peticiones

class NewAlarm(BaseModel):
  name: str
  host: str
  device_id: str
  local_key: str
  version: Literal[3.3, 3.4, 3.5] = 3.5

class Value(BaseModel):
  value: bool

def create_alarm(data: dict) -> Alarm:
  alarm = Alarm(data["host"], data["device_id"], data["local_key"], data["version"])
  alarm.connect()
  return alarm

def get_connection(data: dict) -> Alarm:
  name = data["name"]
  if name not in connected:
    connected[name] = create_alarm(data)
  return connected[name]

@router.get("/alarms")
def list_alarms():
  result = []
  with lock:
    for data in db.list_alarms():
      item = {"name": data["name"], "host": data["host"], "online": False, "functions": {}}
      result.append(item)
      try:
        alarm = get_connection(data)
        for function in get_args(Function):
          item["functions"][function] = alarm.check_f_status(function)
        item["online"] = True
      except Exception as e:
        print(f"[-] Alarm {data['name']}: {e!r}")
        connected.pop(data["name"], None)  # reconectar la proxima vez
  return result

@router.post("/add-alarm", status_code=201)
def add_alarm(alarm: NewAlarm):
  data = alarm.model_dump()
  try:
    create_alarm(data).check_f_status("arm_state")  # comprueba host, ID, clave y version
  except Exception as e:
    raise HTTPException(502, f"No se pudo conectar con la alarma: {e}")
  db.add_alarm(**data)
  return {"name": alarm.name, "host": alarm.host}

@router.put("/{name}/{function}")
def set_function(name: str, function: Function, body: Value):
  data = db.get_alarm(name)
  with lock:
    try:
      get_connection(data).set_f_value(function, body.value)
    except Exception as e:
      connected.pop(name, None)
      raise HTTPException(502, f"Error de la alarma: {e}")
  return {"function": function, "value": body.value}

@router.delete("/{name}", status_code=204)
def delete_alarm(name: str):
  db.delete_alarm(name)
  with lock:
    connected.pop(name, None)

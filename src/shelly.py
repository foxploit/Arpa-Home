import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.db import db

router = APIRouter(prefix="/api/v1/shelly", tags=["devices"])

class Light(BaseModel):
  name: str
  host: str
  password: str

  def run(self, method: str, **params):
    r = httpx.post(
      f"http://{self.host}/rpc",
      json={"id": 1, "method": method, "params": params},
      auth=httpx.DigestAuth("admin", self.password),
      timeout=5,
    )
    r.raise_for_status()
    data = r.json()
    if "error" in data:
      raise httpx.HTTPError(data["error"]["message"])
    return data["result"]

  def get_status(self):
    return self.run("Switch.GetStatus", id=0)

  def toggle(self):
    return self.run("Switch.Toggle", id=0)

@router.post("/add-light", status_code=201)
def add_light_device(light: Light):
  db.add_device(light.name, light.host, light.password)
  return {"name": light.name, "host": light.host}

@router.post("/{name}/toggle")
def toggle_light(name: str):
  light = Light(**db.get_device(name))
  try:
    light.toggle()
    return light.get_status()
  except httpx.HTTPError as e:
    raise HTTPException(502, f"Error del Shelly: {e}")

@router.get("/lights")
def list_lights():
  result = []
  for data in db.list_devices():
    light = Light(**data)
    try:
      on = light.get_status()["output"]
    except httpx.HTTPError:
      on = None  # sin conexión
    result.append({"name": light.name, "host": light.host, "on": on})
  return result

# === FULL LIBRARIES IMPORTS === #

import uvicorn

# === FUNCTION IMPORTS === #
from dotenv               import load_dotenv
from fastapi.staticfiles  import StaticFiles
from fastapi.responses    import FileResponse
from fastapi              import FastAPI, HTTPException
from src.shelly           import router as lights_router


# Load env variables

load_dotenv()

# === FASTAPI APP === #

app = FastAPI()
app.include_router(lights_router)
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")

# === APP GET'S === #

@app.get("/")
def main_page():
  return "This is the main page of ARPA, still on development"

@app.get("/lights")
def lights_page():
  return FileResponse("frontend/static/shelly-light.html")

# === APP POST'S === #



if __name__ == "__main__":
  uvicorn.run(app, host="127.0.0.1", port=8000)

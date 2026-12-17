import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles 
from pydantic import BaseModel

TICKET_SERVICE_URL = os.getenv("TICKET_SERVICE_URL", "http://localhost:8000")

app = FastAPI(title="Validation Service")
STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")



class ScanIn(BaseModel):
    code: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "validation-service",
            "version": os.getenv("APP_VERSION", "dev")}


@app.post("/validate")
def validate(scan: ScanIn):
    """The gate scans a QR code; we ask ticket-service to mark the ticket as used."""
    try:
        r = httpx.post(f"{TICKET_SERVICE_URL}/tickets/{scan.code}/use", timeout=5)
    except httpx.HTTPError:
        raise HTTPException(503, "ticket-service is not reachable")
    if r.status_code == 200:
        return {"result": "VALID"}
    if r.status_code == 409:
        return {"result": "ALREADY_USED"}
    if r.status_code == 404:
        return {"result": "NOT_FOUND"}
    raise HTTPException(502, "unexpected answer from ticket-service")

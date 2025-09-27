from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
import json
import joblib
import random
import datetime
import numpy as np

ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "model.joblib"
SCHEMA_PATH = ROOT / "schema.json"

# Create FastAPI app (only once!)
app = FastAPI(title="MedAid Prototype")

# Serve static files (index.html + client)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


# In-memory mock DB (prototype only)
DOCTORS = [
    {"id": 1, "name": "Dr. Asha", "specialty": "General",
        "verified": True, "fees": 0, "available": True},
    {"id": 2, "name": "Dr. Raj", "specialty": "Cardiology",
        "verified": True, "fees": 10, "available": True},
    {"id": 3, "name": "Dr. Neel", "specialty": "General",
        "verified": False, "fees": 0, "available": False}
]
BOOKINGS = []

# Try load model if exists
model = None
schema = None
if MODEL_PATH.exists():
    try:
        model = joblib.load(MODEL_PATH)
        print("Model loaded successfully.")
    except Exception as e:
        print("Could not load model.joblib:", e)
if SCHEMA_PATH.exists():
    try:
        schema = json.loads(SCHEMA_PATH.read_text())
        print("Schema loaded successfully.")
    except Exception as e:
        print("Could not load schema.json:", e)


# Pydantic payload for prediction
class TriagePayload(BaseModel):
    data: dict


def safe_rule_based_triage(data: dict):
    """Simple fallback triage logic."""
    score = 0.0
    try:
        age = float(data.get("age") or 0)
        trestbps = float(data.get("trestbps") or 0)
        chol = float(data.get("chol") or 0)
        oldpeak = float(data.get("oldpeak") or 0)
    except Exception:
        age = trestbps = chol = oldpeak = 0

    cp = data.get("cp")
    exang = data.get("exang")
    dizzy = data.get("dizzy")

    if age >= 60:
        score += 0.15
    if trestbps >= 140:
        score += 0.15
    if chol >= 240:
        score += 0.12
    if oldpeak >= 2.0:
        score += 0.15
    if cp in ("3", "4", 3, 4, "severe", "severe pain"):
        score += 0.3
    if str(exang).lower() in ("1", "true", "yes", "y"):
        score += 0.2
    if str(dizzy).lower() in ("1", "true", "yes", "y", "severe"):
        score += 0.15

    p = min(max(score, 0.0), 0.99)
    band = "Low"
    if p >= 0.6:
        band = "High"
    elif p >= 0.25:
        band = "Medium"
    return {"probability_positive": round(p, 3), "risk_band": band, "message": "Assistive triage (fallback)"}


@app.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/doctors")
async def list_doctors():
    return {"doctors": DOCTORS}


@app.post("/doctor/apply")
async def apply_doctor(name: str = Form(...), specialty: str = Form(...)):
    new = {"id": len(DOCTORS) + 1, "name": name, "specialty": specialty,
           "verified": False, "fees": 0, "available": False}
    DOCTORS.append(new)
    return {"status": "ok", "doctor": new, "message": "Applied — admin review required (prototype)."}


@app.post("/predict")
async def predict(payload: TriagePayload):
    data = payload.data or {}
    if model is not None:
        try:
            if schema:
                cols = schema.get("numeric", []) + \
                    schema.get("categorical", [])
                X = [{k: data.get(k, None) for k in cols}]
            else:
                X = [data]
            proba = float(model.predict_proba(X)[0, 1])
            if schema and "risk_bands" in schema:
                rb = schema["risk_bands"]
                low = rb.get("low", 0.33)
                med = rb.get("medium", 0.66)
            else:
                low, med = 0.33, 0.66
            band = "Low" if proba < low else (
                "Medium" if proba < med else "High")
            return {"probability_positive": round(proba, 3), "risk_band": band, "message": "Assistive triage (model)"}
        except Exception as e:
            print("Model prediction failed:", e)
    return safe_rule_based_triage(data)


@app.post("/book")
async def book_consult(patient_name: str = Form(...), doctor_id: int = Form(...), preferred_time: str = Form(None)):
    doc = next((d for d in DOCTORS if d["id"] == doctor_id), None)
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor not found")
    bk = {"id": len(BOOKINGS) + 1, "patient_name": patient_name, "doctor_id": doctor_id,
          "doctor_name": doc["name"], "time": preferred_time or datetime.datetime.utcnow().isoformat(),
          "status": "booked"}
    BOOKINGS.append(bk)
    return {"status": "ok", "booking": bk, "message": f"Booked with {doc['name']}. In prototype, please contact doctor externally."}


@app.get("/bookings")
async def get_bookings():
    return {"bookings": BOOKINGS}

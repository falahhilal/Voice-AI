from datetime import datetime, timedelta
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Appointment
from app.routers.api import router

Base.metadata.create_all(bind=engine)
app = FastAPI(title=settings.app_name, version="0.1.0",
              description="Urdu-English AI appointment scheduling agent.")
app.include_router(router)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.on_event("startup")
def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(Appointment).count() == 0:
            now = datetime.now().replace(second=0, microsecond=0)
            db.add_all([
                Appointment(customer_name="Ali Khan", phone="0300-0000001", service="General consultation",
                            appointment_at=now + timedelta(days=1), status="confirmed"),
                Appointment(customer_name="Sara Ahmed", phone="0300-0000002", service="Follow-up visit",
                            appointment_at=now + timedelta(days=2), status="pending"),
                Appointment(customer_name="Usman Raza", phone="0300-0000003", service="Dental check-up",
                            appointment_at=now + timedelta(days=3), status="confirmed"),
            ])
            db.commit()
    finally:
        db.close()

@app.get("/")
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "service": settings.app_name}

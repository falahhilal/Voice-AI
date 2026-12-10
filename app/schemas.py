from datetime import datetime
from pydantic import BaseModel, Field

class AppointmentCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(default="Not provided", max_length=40)
    service: str = Field(min_length=2, max_length=120)
    appointment_at: datetime
    duration_minutes: int = Field(default=30, ge=10, le=180)
    notes: str = ""

class RescheduleRequest(BaseModel):
    appointment_at: datetime

class TurnRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)

class AppointmentOut(BaseModel):
    id: int
    customer_name: str
    phone: str
    service: str
    appointment_at: datetime
    duration_minutes: int
    status: str
    notes: str
    class Config:
        from_attributes = True

from datetime import datetime, timedelta

def future_time(days=5, hour=10):
    return datetime.now().replace(hour=hour, minute=0, second=0, microsecond=0) + timedelta(days=days)

def test_create_appointment(client):
    response = client.post("/api/appointments", json={
        "customer_name": "Test Customer", "service": "Consultation",
        "appointment_at": future_time().isoformat(), "duration_minutes": 30
    })
    assert response.status_code == 201
    assert response.json()["status"] == "confirmed"

def test_prevent_double_booking(client):
    slot = future_time().isoformat()
    payload = {"customer_name": "First Person", "service": "Consultation", "appointment_at": slot}
    assert client.post("/api/appointments", json=payload).status_code == 201
    payload["customer_name"] = "Second Person"
    assert client.post("/api/appointments", json=payload).status_code == 409

def test_reschedule_conflict(client):
    slot1 = future_time().isoformat()
    slot2 = (future_time() + timedelta(hours=1)).isoformat()
    first = client.post("/api/appointments", json={"customer_name":"A Person","service":"Check-up","appointment_at":slot1}).json()
    second = client.post("/api/appointments", json={"customer_name":"B Person","service":"Check-up","appointment_at":slot2}).json()
    response = client.patch(f"/api/appointments/{first['id']}/reschedule",
                            json={"appointment_at": slot2})
    assert response.status_code == 409

def test_cancel_appointment(client):
    created = client.post("/api/appointments", json={
        "customer_name": "Cancel Person", "service": "Consultation",
        "appointment_at": future_time().isoformat()
    }).json()
    response = client.post(f"/api/appointments/{created['id']}/cancel?reason=Requested")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"

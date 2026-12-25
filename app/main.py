import uuid
import os
import hmac
import csv
import io
import random
from datetime import date, datetime
from typing import Optional
from fastapi import FastAPI, APIRouter, Depends, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel, ConfigDict
from dotenv import load_dotenv

from .database import engine, Base, get_db
from .models import Booking, SystemSetting, Trip, Shipment

load_dotenv()
app = FastAPI(title="Mario's Logistics Enterprise API")

# Admin credentials are supplied at runtime; never commit real credentials.
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "").strip()

# Use an explicit allowlist instead of permitting every origin.
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080,http://127.0.0.1:8080",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Admin-Token"],
)

# CREATE TABLES
Base.metadata.create_all(bind=engine)

# WEBSOCKET MANAGER
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        # The endpoint authenticates the socket before registering it here.
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

manager = ConnectionManager()

# --- SCHEMAS ---
class BookingCreate(BaseModel):
    first_name: str
    last_name: str
    phone: str
    email: str
    origin: str
    destination: str
    bus_type: Optional[str] = None
    travel_date: date
    total_fare: Optional[float] = None

class TripCreate(BaseModel):
    origin: str
    destination: str
    travel_date: date
    bus_type: str
    total_seats: int
    price: float

class BankUpdate(BaseModel):
    bank_name: str
    account_number: str
    account_name: str

# --- SHIPMENT SCHEMAS ---
class ShipmentCreate(BaseModel):
    sender_name: str
    sender_phone: str
    sender_email: Optional[str] = None
    receiver_name: str
    receiver_phone: str
    receiver_email: Optional[str] = None
    origin: str
    destination: str
    description: Optional[str] = None
    weight_kg: Optional[float] = None
    declared_value: Optional[float] = None
    notes: Optional[str] = None

class ShipmentUpdate(BaseModel):
    sender_name: Optional[str] = None
    sender_phone: Optional[str] = None
    sender_email: Optional[str] = None
    receiver_name: Optional[str] = None
    receiver_phone: Optional[str] = None
    receiver_email: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    description: Optional[str] = None
    weight_kg: Optional[float] = None
    declared_value: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None

class ShipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_number: str
    sender_name: str
    sender_phone: str
    sender_email: Optional[str]
    receiver_name: str
    receiver_phone: str
    receiver_email: Optional[str]
    origin: str
    destination: str
    description: Optional[str]
    weight_kg: Optional[float]
    declared_value: Optional[float]
    status: str
    notes: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

# --- HELPER FUNCTIONS ---
def fetch_bank_settings(db: Session):
    """Fetch bank settings from database or return defaults"""
    bank_name = db.query(SystemSetting).filter(SystemSetting.setting_key == "bank_name").first()
    acc_num = db.query(SystemSetting).filter(SystemSetting.setting_key == "acc_number").first()
    acc_name = db.query(SystemSetting).filter(SystemSetting.setting_key == "acc_name").first()
    
    return {
        "bank_name": bank_name.setting_value if bank_name else "Zenith Bank PLC",
        "account_number": acc_num.setting_value if acc_num else "0123456789",
        "account_name": acc_name.setting_value if acc_name else "Marios Logistics Ltd."
    }

def verify_admin(token: Optional[str] = None) -> str:
    """Verify an admin token supplied through the X-Admin-Token header."""
    if not ADMIN_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="Admin authentication is not configured on this server.",
        )
    if not token or not hmac.compare_digest(token, ADMIN_TOKEN):
        raise HTTPException(status_code=401, detail="Unauthorized: Invalid Admin Token")
    return token

# ============================================
# PUBLIC ROUTES (No Authentication)
# ============================================

@app.websocket("/ws/admin")
async def websocket_admin_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        # Browser WebSocket APIs cannot set arbitrary authorization headers.
        # Authenticate using the first message, before registering the socket.
        token = await websocket.receive_text()
        try:
            verify_admin(token)
        except HTTPException:
            await websocket.close(code=1008, reason="Unauthorized")
            return

        await manager.connect(websocket)
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.get("/bank-info")
def get_bank_info(db: Session = Depends(get_db)):
    """Get current bank information for payments"""
    return fetch_bank_settings(db)

@app.get("/trips")
def get_public_trips(db: Session = Depends(get_db)):
    """Get all available trips with seats available"""
    return db.query(Trip).filter(Trip.seats_left > 0).all()

@app.post("/book")
async def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    """Create a new booking - customer initiates payment"""
    # Find trip matching origin, destination, and travel_date
    trip = db.query(Trip).filter(
        Trip.origin == payload.origin, 
        Trip.destination == payload.destination, 
        Trip.travel_date == payload.travel_date
    ).first()
    
    if not trip: 
        raise HTTPException(status_code=400, detail="No bus scheduled for this date.")
    
    # Check if seats available
    if trip.seats_left <= 0:
        raise HTTPException(status_code=400, detail="This bus is fully booked! Please choose another date.")
    
    # Generate reference code and seat assignment
    ref = f"ML-{uuid.uuid4().hex[:5].upper()}-TX"
    seat_assigned = f"{random.choice(['A', 'B', 'C'])}{random.randint(1, 15)}"
    
    # Create booking with pending status
    new_booking = Booking(
        first_name=payload.first_name,
        last_name=payload.last_name,
        phone=payload.phone,
        email=payload.email,
        origin=payload.origin,
        destination=payload.destination,
        bus_type=payload.bus_type or trip.bus_type,
        travel_date=payload.travel_date,
        total_fare=payload.total_fare if payload.total_fare else trip.price, 
        ref_code=ref, 
        status="pending"
    )
    
    # Deduct seat
    trip.seats_left -= 1 
    
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    
    # Broadcast to admin WebSocket
    await manager.broadcast({
        "type": "new_booking",
        "ref_code": ref,
        "name": f"{payload.first_name} {payload.last_name}",
        "route": f"{payload.origin} to {payload.destination}",
        "status": "pending"
    })
    
    bank_info = fetch_bank_settings(db)
    return {
        "ref_code": ref, 
        "seat_number": seat_assigned,
        "amount": trip.price, 
        "payment_instructions": bank_info
    }

@app.get("/status/{identifier}")
def get_status(identifier: str, db: Session = Depends(get_db)):
    """Check booking status by reference code or ticket number"""
    booking = db.query(Booking).filter(
        or_(
            Booking.ref_code == identifier, 
            Booking.ticket_number == identifier
        )
    ).first()
    
    if not booking: 
        raise HTTPException(status_code=404, detail="Booking not found")
    
    return {
        "name": f"{booking.first_name} {booking.last_name}",
        "status": booking.status,
        "ticket_number": booking.ticket_number or "PENDING",
        "route": f"{booking.origin} to {booking.destination}",
        "date": booking.travel_date.strftime("%Y-%m-%d"),
        "admin_message": booking.admin_message or "Awaiting payment verification."
    }

@app.get("/verify-status/{ref_code}")
def verify_status_polling(ref_code: str, db: Session = Depends(get_db)):
    """Poll booking status for payment confirmation"""
    booking = db.query(Booking).filter(Booking.ref_code == ref_code).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return {"status": booking.status}

# ============================================
# ADMIN ROUTES (Authentication Required)
# ============================================

@app.get("/admin/all-bookings")
def list_bookings(token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """List all bookings - admin only"""
    verify_admin(token)
    return db.query(Booking).order_by(Booking.id.desc()).all()

@app.post("/admin/approve/{ref_code}")
def approve_booking(ref_code: str, token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Approve a booking after payment verified - admin only"""
    verify_admin(token)
    
    booking = db.query(Booking).filter(Booking.ref_code == ref_code).first()
    if not booking: 
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Generate ticket number from ref code
    # ref_code format: ML-XXXXX-TX
    ticket_ref = booking.ref_code.split('-')[1]  # Get the middle part
    booking.ticket_number = f"TIC-{ticket_ref}"
    booking.status = "confirmed"
    booking.admin_message = f"Verified! Present Ticket {booking.ticket_number} at the park."
    
    db.commit()
    return {
        "status": "success", 
        "ticket_number": booking.ticket_number,
        "message": "Booking approved successfully"
    }

@app.post("/admin/create-trip")
def create_trip(payload: TripCreate, token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Create a new trip - admin only"""
    verify_admin(token)
    
    new_trip = Trip(**payload.model_dump(), seats_left=payload.total_seats)
    db.add(new_trip)
    db.commit()
    db.refresh(new_trip)
    
    return {
        "message": "Trip created successfully", 
        "trip_id": new_trip.id,
        "origin": new_trip.origin,
        "destination": new_trip.destination,
        "date": new_trip.travel_date.strftime("%Y-%m-%d")
    }

@app.delete("/admin/delete-trip/{trip_id}")
def delete_trip(trip_id: int, token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Delete a trip - admin only"""
    verify_admin(token)
    
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    db.delete(trip)
    db.commit()
    
    return {"message": "Trip deleted successfully"}

@app.post("/admin/update-bank")
def update_bank(payload: BankUpdate, token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Update bank account settings - admin only"""
    verify_admin(token)
    
    settings = [
        ("bank_name", payload.bank_name), 
        ("acc_number", payload.account_number), 
        ("acc_name", payload.account_name)
    ]
    
    for key, val in settings:
        setting = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
        if not setting:
            db.add(SystemSetting(setting_key=key, setting_value=val))
        else:
            setting.setting_value = val
    
    db.commit()
    return {"message": "Bank information updated successfully"}

@app.delete("/admin/delete/{ref_code}")
def delete_booking(ref_code: str, token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Delete a booking - admin only"""
    verify_admin(token)
    
    booking = db.query(Booking).filter(Booking.ref_code == ref_code).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    db.delete(booking)
    db.commit()
    
    return {"message": "Booking deleted successfully"}

@app.get("/admin/export-bookings")
def export_bookings(token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Export all bookings as CSV - admin only"""
    verify_admin(token)
    
    bookings = db.query(Booking).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["REF_CODE", "NAME", "PHONE", "ROUTE", "BUS_TYPE", "STATUS", "TICKET", "FARE"])
    
    for b in bookings:
        writer.writerow([
            b.ref_code, 
            f"{b.first_name} {b.last_name}",
            b.phone,
            f"{b.origin}-{b.destination}", 
            b.bus_type,
            b.status,
            b.ticket_number or "PENDING",
            b.total_fare
        ])
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()), 
        media_type="text/csv", 
        headers={"Content-Disposition": "attachment; filename=bookings.csv"}
    )

@app.get("/admin/finance-report")
def get_finance_report(token: Optional[str] = Header(default=None, alias="X-Admin-Token"), db: Session = Depends(get_db)):
    """Get finance summary (daily, monthly, and total) - admin only"""
    verify_admin(token)
    
    all_confirmed = db.query(Booking).filter(Booking.status == "confirmed").all()
    
    today = datetime.now().date()
    current_month = today.month
    current_year = today.year
    daily_total = sum((b.total_fare or 0) for b in all_confirmed if b.created_at and b.created_at.date() == today)
    monthly_total = sum((b.total_fare or 0) for b in all_confirmed if b.created_at and b.created_at.date().month == current_month and b.created_at.date().year == current_year)
    grand_total = sum((b.total_fare or 0) for b in all_confirmed)
    
    return {
        "daily": daily_total,
        "monthly": monthly_total,
        "total": grand_total,
        "confirmed_bookings": len(all_confirmed)
    }

# ============================================
# SHIPMENT ROUTES (Full CRUD)
# ============================================

shipments_router = APIRouter(prefix="/shipments", tags=["Shipments"])


@shipments_router.post("/", response_model=ShipmentResponse, status_code=201)
def create_shipment(payload: ShipmentCreate, db: Session = Depends(get_db)):
    """Create a new shipment and generate a unique tracking number."""
    tracking_number = f"SHP-{uuid.uuid4().hex[:8].upper()}"
    new_shipment = Shipment(
        tracking_number=tracking_number,
        **payload.model_dump()
    )
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)
    return new_shipment


@shipments_router.get("/", response_model=list[ShipmentResponse])
def list_shipments(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all shipments, optionally filtered by status."""
    query = db.query(Shipment)
    if status:
        query = query.filter(Shipment.status == status)
    return query.order_by(Shipment.id.desc()).all()


@shipments_router.get("/{shipment_id}", response_model=ShipmentResponse)
def get_shipment(shipment_id: int, db: Session = Depends(get_db)):
    """Get a single shipment by its ID."""
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@shipments_router.get("/track/{tracking_number}", response_model=ShipmentResponse)
def track_shipment(tracking_number: str, db: Session = Depends(get_db)):
    """Track a shipment by its tracking number."""
    shipment = db.query(Shipment).filter(Shipment.tracking_number == tracking_number).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@shipments_router.patch("/{shipment_id}", response_model=ShipmentResponse)
def update_shipment(
    shipment_id: int,
    payload: ShipmentUpdate,
    db: Session = Depends(get_db)
):
    """Partially update a shipment (any subset of fields)."""
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    valid_statuses = {"pending", "in_transit", "delivered", "cancelled"}
    update_data = payload.model_dump(exclude_unset=True)

    if "status" in update_data and update_data["status"] not in valid_statuses:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )

    for field, value in update_data.items():
        setattr(shipment, field, value)

    db.commit()
    db.refresh(shipment)
    return shipment


@shipments_router.delete("/{shipment_id}", status_code=200)
def delete_shipment(shipment_id: int, db: Session = Depends(get_db)):
    """Delete a shipment by its ID."""
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    db.delete(shipment)
    db.commit()
    return {"message": "Shipment deleted successfully", "id": shipment_id}


app.include_router(shipments_router)
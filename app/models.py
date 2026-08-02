from datetime import date, datetime
from typing import Optional
from sqlalchemy import String, Float, Date, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20), default="0000000000")
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    origin: Mapped[str] = mapped_column(String(100))
    destination: Mapped[str] = mapped_column(String(100))
    bus_type: Mapped[str] = mapped_column(String(50))
    travel_date: Mapped[date] = mapped_column(Date)
    
    # Financials and Reference
    total_fare: Mapped[float] = mapped_column(Float, default=0.0) 
    ref_code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(50), default="pending") # 'pending', 'confirmed', or 'rejected'
    
    # NEW: Admin Approval Fields
    ticket_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    admin_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True) 

    # Time Tracking
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), onupdate=func.now())

class Trip(Base):
    __tablename__ = "trips"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    origin: Mapped[str] = mapped_column(String(100))
    destination: Mapped[str] = mapped_column(String(100))
    travel_date: Mapped[date] = mapped_column(Date)
    bus_type: Mapped[str] = mapped_column(String(50))
    total_seats: Mapped[int]
    seats_left: Mapped[int]
    price: Mapped[float] = mapped_column(Float, default=10000.0)

class SystemSetting(Base):
    __tablename__ = "system_settings"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True) 
    setting_key: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    setting_value: Mapped[str] = mapped_column(String(500))

class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    tracking_number: Mapped[str] = mapped_column(String(50), unique=True, index=True)

    # Sender
    sender_name: Mapped[str] = mapped_column(String(100))
    sender_phone: Mapped[str] = mapped_column(String(20))
    sender_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Receiver
    receiver_name: Mapped[str] = mapped_column(String(100))
    receiver_phone: Mapped[str] = mapped_column(String(20))
    receiver_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Route & Package
    origin: Mapped[str] = mapped_column(String(100))
    destination: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    declared_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Lifecycle
    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending, in_transit, delivered, cancelled
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Time Tracking
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), onupdate=func.now())
# pyrefly: ignore [missing-import]
from sqlalchemy import Column, Integer, String
from database import Base

class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    tracking_number = Column(String(50), unique=True, index=True)
    origin = Column(String(100))
    destination = Column(String(100))
    status = Column(String(50), default="Pending")

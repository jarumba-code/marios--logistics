
import urllib.parse
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base

password = urllib.parse.quote_plus("Collins3691@")
URL = f"mysql+pymysql://root:{password}@localhost/marios_db"
engine = create_engine(URL)
Base = declarative_base()

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True)
    first_name = Column(String(100))
    ref_code = Column(String(100))

try:
    Base.metadata.create_all(bind=engine)
    print("? SUCCESS: Table created in MySQL!")
except Exception as e:
    print(f"? FAILED: {e}")


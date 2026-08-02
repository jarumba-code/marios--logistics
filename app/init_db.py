import urllib.parse
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import Column, Integer, String, Float

# 1. Setup Connection (Using your password)
password = urllib.parse.quote_plus("Collins3691@")
URL = f"mysql+pymysql://root:{password}@localhost/marios_db"
engine = create_engine(URL)
Base = declarative_base()

# 2. Define the Table right here for the test
class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    ref_code = Column(String(100), unique=True)
    status = Column(String(50), default="pending")

# 3. Try to Create
try:
    print("Attempting to connect to MySQL...")
    Base.metadata.create_all(bind=engine)
    print("✅ SUCCESS! The 'bookings' table has been created.")
except Exception as e:
    print("❌ FAILED!")
    print(f"The error is: {e}")
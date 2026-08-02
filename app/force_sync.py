import sys
import os

# This ensures Python can find your 'app' folder
sys.path.append(os.getcwd())

from app.database import engine
from app.models import Base

def reset_database():
    print("Connecting to MySQL...")
    try:
        # 1. Wipe the old 'trips' and 'bookings' tables
        print("Dropping old tables...")
        Base.metadata.drop_all(bind=engine)
        
        # 2. Re-create them with the new 'price' column
        print("Re-creating tables with 'price' column...")
        Base.metadata.create_all(bind=engine)
        
        print("✅ SUCCESS: Database is now in sync with your code!")
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    reset_database()
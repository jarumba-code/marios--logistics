from app.database import engine
from app.models import Base
import sys

try:
    print("Connecting to database and dropping old tables...")
    Base.metadata.drop_all(bind=engine)
    print("Creating new tables with 'price' column...")
    Base.metadata.create_all(bind=engine)
    print("✅ Mario Logistics Database Synced successfully!")
except Exception as e:
    print(f"❌ Error: {e}")
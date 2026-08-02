from sqlalchemy.orm import Session
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from app.database import SessionLocal, engine, Base
from app.models import SystemSetting, Trip
from datetime import date, timedelta

# 1. Initialize Database
Base.metadata.create_all(bind=engine)

def seed_data():
    db = SessionLocal()
    try:
        print("🚀 Starting Mario Logistics System Setup...")

        # 2. Set Global Prices & Bank Details
        settings = {
            "bank_name": "OPAY MICROFINANCE BANK",
            "acc_number": "7067435404",
            "price_executive": "15000",
            "price_standard": "10000"
        }

        for key, value in settings.items():
            existing = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
            if not existing:
                db.add(SystemSetting(setting_key=key, setting_value=value))
        
        # 3. Pre-load Trips for the next 7 days (Lagos <-> Uyo)
        today = date.today()
        routes = [
            ("Lagos", "Uyo"),
            ("Uyo", "Lagos"),
            ("Lagos", "Abuja"),
            ("Abuja", "Lagos")
        ]

        for i in range(7):
            travel_date = today + timedelta(days=i)
            for origin, dest in routes:
                # Check if trip already exists to avoid duplicates
                exists = db.query(Trip).filter(
                    Trip.origin == origin, 
                    Trip.destination == dest, 
                    Trip.travel_date == travel_date
                ).first()

                if not exists:
                    price = 15000 if origin in ["Lagos", "Abuja"] else 10000
                    new_trip = Trip(
                        origin=origin,
                        destination=dest,
                        travel_date=travel_date,
                        bus_type="Executive",
                        total_seats=14,
                        seats_left=14,
                        price=price
                    )
                    db.add(new_trip)

        db.commit()
        print("✅ Success! Prices set, Bank Node active, and 1 week of Trips scheduled.")

    except Exception as e:
        print(f"❌ Error during setup: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
import sys
import os
from sqlalchemy import text

# Ensure Python sees the 'app' folder
sys.path.append(os.getcwd())

from app.database import engine

def add_price_column():
    print("Attempting to add 'price' column to MySQL 'trips' table...")
    try:
        with engine.connect() as connection:
            # This SQL command adds the missing column
            connection.execute(text("ALTER TABLE trips ADD COLUMN price FLOAT DEFAULT 0.0"))
            connection.commit()
            print("✅ Success! The 'price' column has been added.")
    except Exception as e:
        if "Duplicate column name" in str(e):
            print("💡 The column already exists, something else might be wrong.")
        else:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    add_price_column()
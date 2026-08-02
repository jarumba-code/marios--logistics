from sqlalchemy import text
import sys
import os

# Ensure it finds your app folder
sys.path.append(os.getcwd())

from app.database import engine

def add_missing_column():
    print("Connecting to MySQL to fix the 'price' column...")
    try:
        with engine.connect() as conn:
            # This is the SQL command that forces the column into the table
            conn.execute(text("ALTER TABLE trips ADD COLUMN price FLOAT DEFAULT 0.0"))
            conn.commit()
            print("✅ SUCCESS: The 'price' column has been added to the 'trips' table!")
    except Exception as e:
        if "Duplicate column name" in str(e):
            print("💡 Note: The column already exists. Restarting the server should work.")
        else:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    add_missing_column()
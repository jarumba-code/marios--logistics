# pyrefly: ignore [missing-import]
from sqlalchemy import create_engine
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import sessionmaker, declarative_base
import urllib.parse

# URL encode the password to handle special characters like '@' safely
password = urllib.parse.quote_plus("Collins3691@")
# Assuming the username is root and host is localhost based on standard setups
SQLALCHEMY_DATABASE_URL = f"mysql+pymysql://root:{password}@localhost/marios_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# pyrefly: ignore [missing-import]
from fastapi import FastAPI, Depends
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session
# pyrefly: ignore [missing-import]
from sqlalchemy import text

import models
from database import engine, get_db

# Create all tables in the database (this includes the Shipment model)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Mario's Logistics API - Root Entry")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "API is healthy!"}

@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    try:
        # A simple query to check the database connection
        db.execute(text("SELECT 1"))
        return {"status": "ok", "message": "Successfully connected to marios_db!"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

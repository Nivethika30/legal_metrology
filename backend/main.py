from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.routes import router

from app.database.database import Base
from app.database.database import engine

import app.models.product

Base.metadata.create_all(bind=engine)

# `create_all` creates new tables but does not add new columns to an existing
# development database. Keep the stored extraction payload available after an
# application upgrade as well.
with engine.begin() as connection:
    columns = {column["name"] for column in inspect(connection).get_columns("products")}
    if "extracted_data" not in columns:
        connection.execute(text("ALTER TABLE products ADD COLUMN extracted_data JSON NULL"))
    if "report_data" not in columns:
        connection.execute(text("ALTER TABLE products ADD COLUMN report_data JSON NULL"))
    if "submitted_url" not in columns:
        connection.execute(text("ALTER TABLE products ADD COLUMN submitted_url TEXT NULL"))

app = FastAPI(
    title="Legal Metrology Compliance Checker",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def home():
    return {
        "status": "Running",
        "project": "Legal Metrology Compliance Checker",
    }

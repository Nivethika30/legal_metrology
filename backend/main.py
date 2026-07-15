from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router

from app.database.database import Base
from app.database.database import engine

import app.models.product

Base.metadata.create_all(bind=engine)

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
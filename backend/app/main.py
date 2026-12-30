"""ResolveHub API entry point.

Run locally:  uvicorn app.main:app --reload --port 8000
Interactive docs (Swagger/OpenAPI): http://localhost:8000/docs
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, dashboard, tickets, users

# Create tables on startup. For a larger production app this would be handled
# by Alembic migrations; create_all keeps this portfolio project simple.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ResolveHub API",
    description="IT Helpdesk & Ticket Management System — role-based tickets, "
    "assignment, comments, SLA tracking and dashboard analytics.",
    version="1.0.0",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(tickets.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Health"])
def root():
    return {"service": "ResolveHub API", "status": "ok", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}

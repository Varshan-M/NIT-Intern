from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import audit, inventory, masters, production, reports, sales

settings = get_settings()

app = FastAPI(
    title="Order-to-Audit Manufacturing ERP API",
    description="South Indian Snacks Manufacturing ERP: Sales Orders, BOM Production, Immutable Stock Ledger, GST Billing, and Audit Reports.",
    version="1.0.0",
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(audit.router)
app.include_router(masters.router)
app.include_router(inventory.router)
app.include_router(production.router)
app.include_router(sales.router)
app.include_router(reports.router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "useMockDb": settings.USE_MOCK_DB,
        "authMode": settings.AUTH_MODE,
    }

"""Aggregate router for all API endpoints."""
from fastapi import APIRouter

from app.api.v1.endpoints import agronomy, alerts, auth, health, parcels

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(parcels.router)
api_router.include_router(agronomy.router)
api_router.include_router(alerts.router)

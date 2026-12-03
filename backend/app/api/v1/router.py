from fastapi import APIRouter, Depends

from app.api.csrf import require_trusted_origin
from app.api.v1 import admin, auth, bookings, services

api_router = APIRouter(dependencies=[Depends(require_trusted_origin)])
api_router.include_router(auth.router)
api_router.include_router(services.router)
api_router.include_router(bookings.router)
api_router.include_router(admin.router)

from fastapi import APIRouter
from app.modules.auth.router import router as auth_router

api_router = APIRouter()


@api_router.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok", "message": "Backend is running"}


api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])

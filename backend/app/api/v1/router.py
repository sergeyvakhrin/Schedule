from fastapi import APIRouter
from app.modules.auth.router import router as auth_router
from app.modules.organizations.router import router as org_router

api_router = APIRouter()


@api_router.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok", "message": "Backend is running"}


api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(org_router, prefix="/organizations", tags=["Organizations"])

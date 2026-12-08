from fastapi import APIRouter

api_router = APIRouter()


@api_router.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok", "message": "Backend is running"}

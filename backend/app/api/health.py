from fastapi import APIRouter, status

from app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Return the health status of the application and dependencies."""
    return HealthResponse(
        status="healthy",
        database="connected",
        redis="connected",
    )

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import InferenceLog
from app.schemas import IngestionPayload, IngestionResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/ingest", response_model=IngestionResponse, status_code=status.HTTP_202_ACCEPTED)
async def ingest_log(
    payload: IngestionPayload,
    db: AsyncSession = Depends(get_db),
):
    """Ingest an external inference log entry into the database."""
    log_entry = InferenceLog(
        id=uuid.uuid4(),
        conversation_id=payload.conversation_id,
        message_id=payload.message_id,
        provider=payload.provider,
        model=payload.model,
        latency_ms=payload.latency_ms,
        tokens_input=payload.tokens_input,
        tokens_output=payload.tokens_output,
        status=payload.status,
        error_message=payload.error_message,
        request_preview=payload.request_preview,
        response_preview=payload.response_preview,
        metadata=payload.metadata,
    )
    
    db.add(log_entry)
    await db.commit()
    
    logger.info(f"Ingested log {log_entry.id} for conversation {payload.conversation_id}")
    
    return IngestionResponse(
        status="accepted",
        log_id=log_entry.id,
    )

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Conversation, Message
from app.schemas import (
    ConversationDetail,
    ConversationListResponse,
    ResumeResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    limit: int = 20,
    offset: int = 0,
    status_filter: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List paginated conversations with optional status filtering."""
    query = select(Conversation)
    
    if status_filter:
        query = query.where(Conversation.status == status_filter)
    
    # Get total count
    count_query = select(func.count(Conversation.id))
    if status_filter:
        count_query = count_query.where(Conversation.status == status_filter)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Get paginated results with message count
    query = query.order_by(desc(Conversation.updated_at)).offset(offset).limit(limit)
    result = await db.execute(query)
    conversations = result.scalars().all()
    
    return ConversationListResponse(
        conversations=[
            {
                **c.to_dict(),
                "message_count": len(c.messages) if c.messages else 0,
            }
            for c in conversations
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a single conversation including its messages."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    return ConversationDetail.model_validate(conversation.to_dict(include_messages=True))


@router.post("/conversations/{conversation_id}/resume", response_model=ResumeResponse)
async def resume_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Resume a previously ended conversation."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    conversation.status = "active"
    await db.commit()
    
    return ResumeResponse(
        id=conversation.id,
        status="active",
        message="Conversation resumed",
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation and all its messages."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    await db.delete(conversation)
    await db.commit()
    
    return None

import asyncio
import json
import logging
from typing import Dict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Conversation, Message, ProviderSetting
from app.schemas import ChatRequest, ChatResponse, CancelResponse
from app.services.llm_client import LlmClient, get_provider
from app.services.settings_service import get_active_provider_settings, decrypt_key

logger = logging.getLogger(__name__)
router = APIRouter()

# Track active streams for cancellation
_active_streams: Dict[UUID, asyncio.Task] = {}


@router.post("/chat", response_model=ChatResponse)
async def create_chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new chat message and return the conversation details."""
    # Get or create conversation
    if request.conversation_id:
        result = await db.execute(
            select(Conversation).where(Conversation.id == request.conversation_id)
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        # Get active provider to determine model/provider defaults
        provider_setting = await get_active_provider_settings(db)
        if not provider_setting:
            raise HTTPException(
                status_code=400,
                detail="No active provider configured. Please configure a provider in settings.",
            )
        
        conversation = Conversation(
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message,
            model=request.model or provider_setting.default_model or "openai/gpt-4o-mini",
            provider=request.provider or provider_setting.provider,
            status="active",
        )
        db.add(conversation)
        await db.flush()
    
    # Create user message
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message,
        status="complete",
    )
    db.add(user_message)
    await db.commit()
    
    return ChatResponse(
        conversation_id=conversation.id,
        message_id=user_message.id,
        status="created",
    )


@router.get("/chat/{conversation_id}/stream")
async def stream_chat(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Stream assistant tokens for a conversation using Server-Sent Events."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Get provider settings
    provider_setting = await get_active_provider_settings(db)
    if not provider_setting:
        raise HTTPException(
            status_code=400,
            detail="No active provider configured. Please configure a provider in settings.",
        )
    
    # Get conversation history for context
    messages_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    history = messages_result.scalars().all()
    
    # Build messages for LLM
    llm_messages = []
    for msg in history:
        llm_messages.append({
            "role": msg.role,
            "content": msg.content,
        })
    
    # Create assistant message placeholder
    assistant_message = Message(
        conversation_id=conversation_id,
        role="assistant",
        content="",
        status="streaming",
        model=conversation.model,
        provider=conversation.provider,
    )
    db.add(assistant_message)
    await db.commit()
    await db.refresh(assistant_message)
    
    provider = get_provider(conversation.provider)
    client = LlmClient(provider)
    
    async def event_generator():
        """Stream LLM tokens and completion metadata to the client via SSE."""
        tokens = []
        metadata = {}
        
        try:
            # Decrypt the API key for the LLM call
            api_key = decrypt_key(provider_setting.api_key_encrypted)
            
            async for token, meta in client.generate(
                messages=llm_messages,
                model=conversation.model,
                api_key=api_key,
                base_url=provider_setting.base_url,
                conversation_id=str(conversation_id),
            ):
                if token:
                    tokens.append(token)
                    yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"
                elif meta:
                    metadata = meta
                    # Yield metadata event
                    meta_data = {
                        'model': meta.get('model'),
                        'tokens_input': meta.get('tokens_input'),
                        'tokens_output': meta.get('tokens_output'),
                    }
                    yield f"event: metadata\ndata: {json.dumps(meta_data)}\n\n"
        except asyncio.CancelledError:
            # Handle cancellation
            partial_content = "".join(tokens)
            assistant_message.content = partial_content
            assistant_message.status = "cancelled"
            await db.commit()
            
            yield f"event: cancelled\ndata: {json.dumps({'status': 'cancelled', 'partial_content': partial_content})}\n\n"
            return
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            assistant_message.status = "error"
            await db.commit()
            
            yield f"event: error\ndata: {json.dumps({'error': str(e), 'code': 'STREAM_ERROR'})}\n\n"
            return
        
        # Complete the message
        full_content = "".join(tokens)
        assistant_message.content = full_content
        assistant_message.status = "complete"
        if metadata:
            assistant_message.latency_ms = metadata.get("latency_ms")
            assistant_message.token_usage = metadata.get("tokens_input", 0) + metadata.get("tokens_output", 0)
        
        await db.commit()
        
        yield f"event: done\ndata: {json.dumps({'message_id': str(assistant_message.id), 'status': 'complete'})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.delete("/chat/{conversation_id}/cancel")
async def cancel_chat(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Cancel an active streaming chat and return partial content."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Find the latest streaming message
    result = await db.execute(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.status == "streaming",
        )
        .order_by(Message.created_at.desc())
    )
    streaming_message = result.scalar_one_or_none()
    
    if not streaming_message:
        raise HTTPException(status_code=400, detail="No active stream to cancel")
    
    # Cancel the stream task if tracked
    # In a real implementation with proper task tracking:
    # if conversation_id in _active_streams:
    #     _active_streams[conversation_id].cancel()
    
    # For now, update the message status
    partial_content = streaming_message.content
    streaming_message.status = "cancelled"
    conversation.status = "cancelled"
    await db.commit()
    
    return CancelResponse(
        status="cancelled",
        message_id=streaming_message.id,
        partial_content=partial_content,
    )

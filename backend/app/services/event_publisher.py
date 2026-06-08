import json
import logging

from app.main import redis_client

logger = logging.getLogger(__name__)

CHANNEL = "inference:events"


async def publish_inference_event(metadata: dict):
    """Publish inference metadata to Redis Pub/Sub."""
    if redis_client is None:
        logger.warning("Redis not available, skipping event publish")
        return
    
    event = {
        "event_type": "inference.completed",
        "payload": metadata,
        "timestamp": metadata.get("timestamp_end"),
        "correlation_id": metadata.get("conversation_id"),
    }
    
    try:
        await redis_client.publish(CHANNEL, json.dumps(event))
        logger.debug(f"Published inference event to {CHANNEL}")
    except Exception as e:
        logger.error(f"Failed to publish inference event: {e}")

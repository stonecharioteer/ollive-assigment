import json
import logging
import signal
import sys
import time

import redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.models import InferenceLog
from app.services.pii_redaction import redact_pii

logger = logging.getLogger(__name__)
settings = get_settings()

CHANNEL = "inference:events"

# Use sync engine for worker
engine = create_engine(settings.database_url.replace("+asyncpg", ""))
Session = sessionmaker(bind=engine)


def process_event(payload: dict):
    """Process an inference event and persist to database."""
    session = Session()
    
    try:
        # Apply PII redaction
        request_preview = redact_pii(payload.get("request_preview"))
        response_preview = redact_pii(payload.get("response_preview"))
        error_message = redact_pii(payload.get("error_message"))
        
        log_entry = InferenceLog(
            conversation_id=payload.get("conversation_id"),
            provider=payload.get("provider"),
            model=payload.get("model"),
            latency_ms=payload.get("latency_ms", 0),
            tokens_input=payload.get("tokens_input", 0),
            tokens_output=payload.get("tokens_output", 0),
            status=payload.get("status"),
            error_message=error_message,
            request_preview=request_preview,
            response_preview=response_preview,
            metadata={
                **(payload.get("metadata") or {}),
                "timestamp_start": payload.get("timestamp_start"),
                "timestamp_end": payload.get("timestamp_end"),
            },
        )
        
        session.add(log_entry)
        session.commit()
        
        logger.info(f"Persisted inference log {log_entry.id}")
        
    except Exception as e:
        logger.error(f"Failed to process inference event: {e}")
        session.rollback()
    finally:
        session.close()


def run_worker():
    """Run the ingestion worker."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    
    logger.info("Starting ingestion worker...")
    
    redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    pubsub = redis_client.pubsub()
    pubsub.subscribe(CHANNEL)
    
    logger.info(f"Subscribed to Redis channel: {CHANNEL}")
    
    def shutdown(signum, frame):
        """Gracefully stop the worker on OS signals."""
        logger.info("Shutting down worker...")
        pubsub.unsubscribe()
        pubsub.close()
        redis_client.close()
        sys.exit(0)
    
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    
    try:
        for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    event = json.loads(message["data"])
                    if event.get("event_type") == "inference.completed":
                        process_event(event["payload"])
                except json.JSONDecodeError:
                    logger.error(f"Failed to decode event: {message['data']}")
                except Exception as e:
                    logger.error(f"Error processing event: {e}")
    except redis.ConnectionError:
        logger.error("Lost connection to Redis")
        raise


if __name__ == "__main__":
    run_worker()

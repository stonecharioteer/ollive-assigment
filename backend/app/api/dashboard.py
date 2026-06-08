import json
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import InferenceLog
from app.schemas import (
    ErrorsResponse,
    ErrorBreakdownItem,
    ErrorOverTimeItem,
    LatencyDataPoint,
    LatencyResponse,
    MetricsResponse,
    ProviderComparisonItem,
    ProvidersResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def parse_period(period: str) -> datetime:
    """Convert a period shorthand into a UTC datetime boundary."""
    now = datetime.now(timezone.utc)
    deltas = {
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
    }
    return now - deltas.get(period, timedelta(hours=24))


@router.get("/dashboard/metrics", response_model=MetricsResponse)
async def get_metrics(
    period: str = "24h",
    db: AsyncSession = Depends(get_db),
):
    """Return aggregated inference metrics for the selected period."""
    since = parse_period(period)
    
    # Total requests
    total_result = await db.execute(
        select(func.count(InferenceLog.id))
        .where(InferenceLog.created_at >= since)
    )
    total_requests = total_result.scalar()
    
    # Total tokens
    tokens_result = await db.execute(
        select(
            func.coalesce(func.sum(InferenceLog.tokens_input), 0),
            func.coalesce(func.sum(InferenceLog.tokens_output), 0),
        )
        .where(InferenceLog.created_at >= since)
    )
    input_tokens, output_tokens = tokens_result.first()
    total_tokens = input_tokens + output_tokens
    
    # Latency stats
    latency_result = await db.execute(
        select(
            func.avg(InferenceLog.latency_ms),
            func.percentile_cont(0.95).within_group(InferenceLog.latency_ms),
            func.percentile_cont(0.99).within_group(InferenceLog.latency_ms),
        )
        .where(InferenceLog.created_at >= since)
    )
    avg_latency, p95_latency, p99_latency = latency_result.first()
    
    # Error rate
    error_result = await db.execute(
        select(func.count(InferenceLog.id))
        .where(
            InferenceLog.created_at >= since,
            InferenceLog.status == "error",
        )
    )
    errors = error_result.scalar()
    error_rate = errors / total_requests if total_requests > 0 else 0.0
    
    # Cancelled rate
    cancelled_result = await db.execute(
        select(func.count(InferenceLog.id))
        .where(
            InferenceLog.created_at >= since,
            InferenceLog.status == "cancelled",
        )
    )
    cancelled = cancelled_result.scalar()
    cancelled_rate = cancelled / total_requests if total_requests > 0 else 0.0
    
    # Per-minute rates
    hours = {"1h": 1, "24h": 24, "7d": 168, "30d": 720}.get(period, 24)
    minutes = hours * 60
    requests_per_minute = total_requests / minutes if minutes > 0 else 0.0
    tokens_per_minute = total_tokens / minutes if minutes > 0 else 0.0
    
    return MetricsResponse(
        period=period,
        total_requests=total_requests,
        total_tokens=total_tokens,
        avg_latency_ms=round(avg_latency or 0, 2),
        p95_latency_ms=round(p95_latency or 0, 2),
        p99_latency_ms=round(p99_latency or 0, 2),
        error_rate=round(error_rate, 4),
        cancelled_rate=round(cancelled_rate, 4),
        requests_per_minute=round(requests_per_minute, 2),
        tokens_per_minute=round(tokens_per_minute, 2),
    )


@router.get("/dashboard/latency", response_model=LatencyResponse)
async def get_latency(
    period: str = "24h",
    granularity: str = "5m",
    db: AsyncSession = Depends(get_db),
):
    """Return time-series latency data for the selected period."""
    since = parse_period(period)
    
    # For simplicity, bucket by hour
    result = await db.execute(
        select(
            func.date_trunc('hour', InferenceLog.created_at).label('bucket'),
            func.avg(InferenceLog.latency_ms).label('avg'),
            func.percentile_cont(0.95).within_group(InferenceLog.latency_ms).label('p95'),
            func.count(InferenceLog.id).label('count'),
        )
        .where(InferenceLog.created_at >= since)
        .group_by(func.date_trunc('hour', InferenceLog.created_at))
        .order_by(func.date_trunc('hour', InferenceLog.created_at))
    )
    
    data = [
        LatencyDataPoint(
            timestamp=bucket.isoformat(),
            avg_latency_ms=round(avg, 2),
            p95_latency_ms=round(p95, 2) if p95 else 0,
            request_count=count,
        )
        for bucket, avg, p95, count in result.all()
    ]
    
    return LatencyResponse(data=data)


@router.get("/dashboard/errors", response_model=ErrorsResponse)
async def get_errors(
    period: str = "24h",
    db: AsyncSession = Depends(get_db),
):
    """Return error breakdown and time-series error counts."""
    since = parse_period(period)
    
    # Total errors
    total_result = await db.execute(
        select(func.count(InferenceLog.id))
        .where(
            InferenceLog.created_at >= since,
            InferenceLog.status == "error",
        )
    )
    total_errors = total_result.scalar()
    
    # Error breakdown by type
    breakdown_result = await db.execute(
        select(
            InferenceLog.error_message.label('error_type'),
            func.count(InferenceLog.id).label('count'),
        )
        .where(
            InferenceLog.created_at >= since,
            InferenceLog.status == "error",
        )
        .group_by(InferenceLog.error_message)
    )
    
    breakdown = []
    for error_type, count in breakdown_result.all():
        # Categorize error
        if error_type and "timeout" in error_type.lower():
            error_type = "PROVIDER_TIMEOUT"
        elif error_type and "rate" in error_type.lower():
            error_type = "RATE_LIMIT"
        elif error_type and "auth" in error_type.lower():
            error_type = "AUTH_ERROR"
        else:
            error_type = error_type or "UNKNOWN"
        
        breakdown.append(ErrorBreakdownItem(
            error_type=error_type,
            count=count,
            percentage=round(count / total_errors * 100, 1) if total_errors > 0 else 0,
        ))
    
    # Errors over time (hourly)
    time_result = await db.execute(
        select(
            func.date_trunc('hour', InferenceLog.created_at).label('bucket'),
            func.count(InferenceLog.id).label('count'),
        )
        .where(
            InferenceLog.created_at >= since,
            InferenceLog.status == "error",
        )
        .group_by(func.date_trunc('hour', InferenceLog.created_at))
        .order_by(func.date_trunc('hour', InferenceLog.created_at))
    )
    
    errors_over_time = [
        ErrorOverTimeItem(
            timestamp=bucket.isoformat(),
            count=count,
        )
        for bucket, count in time_result.all()
    ]
    
    return ErrorsResponse(
        total_errors=total_errors,
        error_breakdown=breakdown,
        errors_over_time=errors_over_time,
    )


@router.get("/dashboard/providers", response_model=ProvidersResponse)
async def get_provider_comparison(
    period: str = "24h",
    db: AsyncSession = Depends(get_db),
):
    """Return per-provider performance comparisons."""
    since = parse_period(period)
    
    result = await db.execute(
        select(
            InferenceLog.provider,
            InferenceLog.model,
            func.count(InferenceLog.id).label('request_count'),
            func.avg(InferenceLog.latency_ms).label('avg_latency'),
            func.avg(InferenceLog.tokens_input + InferenceLog.tokens_output).label('avg_tokens'),
        )
        .where(InferenceLog.created_at >= since)
        .group_by(InferenceLog.provider, InferenceLog.model)
    )
    
    providers = []
    for provider, model, request_count, avg_latency, avg_tokens in result.all():
        # Calculate error rate for this provider
        error_result = await db.execute(
            select(func.count(InferenceLog.id))
            .where(
                InferenceLog.created_at >= since,
                InferenceLog.provider == provider,
                InferenceLog.model == model,
                InferenceLog.status == "error",
            )
        )
        errors = error_result.scalar()
        error_rate = errors / request_count if request_count > 0 else 0.0
        
        providers.append(ProviderComparisonItem(
            provider=provider,
            model=model,
            request_count=request_count,
            avg_latency_ms=round(avg_latency, 2) if avg_latency else 0,
            avg_tokens_per_request=round(avg_tokens, 2) if avg_tokens else 0,
            error_rate=round(error_rate, 4),
        ))
    
    return ProvidersResponse(providers=providers)

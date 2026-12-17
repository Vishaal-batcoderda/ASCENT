from app.services.market_service import market_service
from app.services.technical_service import technical_service
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from app.schemas.responses import (
    StockInfoResponse,
    IndicatorPoint,
    BollingerBandsResponse
)
from app.schemas.requests import AnalysisRequest
from app.schemas.responses import AnalysisResponse
from app.agents.planner_agent import planner_agent
from app.graph.graph_builder import build_graph, resolve_plan

from datetime import date, datetime
from fastapi.responses import StreamingResponse
import json
import logging
import math
import uuid

import numpy as np
import pandas as pd
from openai import RateLimitError
from starlette.background import BackgroundTask

from app.routers.auth import get_optional_user
from app.schemas.auth import UserResponse
from app.services.research_limiter import (
    ResearchCapacityBusy,
    ResearchRateLimitExceeded,
    ResearchSlot,
    research_limiter,
)

logger = logging.getLogger(__name__)


def _sanitize_json_value(value):
    """Recursively convert pandas/NumPy values and non-finite floats to valid JSON primitives."""
    if value is None or value is pd.NaT or value is pd.NA:
        return None
    if isinstance(value, (bool, str)):
        return value
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        numeric = float(value)
        return numeric if math.isfinite(numeric) else None
    if isinstance(value, np.datetime64):
        return None if pd.isna(value) else pd.Timestamp(value).isoformat()
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _sanitize_json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize_json_value(item) for item in value]
    try:
        if np.ndim(value) == 0 and pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def _serialize_sse(payload: dict) -> str:
    """Serialize an SSE payload to valid JSON, rejecting any remaining non-finite values."""
    sanitized = _sanitize_json_value(payload)
    return f"data: {json.dumps(sanitized, allow_nan=False)}\n\n"

router = APIRouter(
    prefix="/stock",
    tags=["Stock"]
)


def _research_identity(request: Request, current_user: UserResponse | None) -> str:
    if current_user is not None:
        return f"user:{current_user.id}"

    client_ip = request.client.host if request.client else "unknown"
    return f"ip:{client_ip}"


def _acquire_research_slot(
    request: Request,
    current_user: UserResponse | None,
) -> ResearchSlot:
    try:
        return research_limiter.acquire(_research_identity(request, current_user))
    except ResearchRateLimitExceeded as exc:
        raise HTTPException(
            status_code=429,
            detail={
                "code": "research_rate_limited",
                "message": "Research submissions are limited. Please wait before trying again.",
            },
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc
    except ResearchCapacityBusy as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "research_capacity_busy",
                "message": "Another research analysis is running. Please try again shortly.",
            },
        ) from exc


def _provider_retry_after(error: RateLimitError) -> str | None:
    retry_after = error.response.headers.get("retry-after")
    if retry_after and retry_after.strip().isdigit():
        return retry_after.strip()
    return None


def _provider_rate_limit_message() -> str:
    return "The AI provider is temporarily at capacity. Please try again later."


def build_analysis(request: AnalysisRequest):

    plan = planner_agent.create_plan(
        request.query
    ).get("agents", ["report"])

    if not isinstance(plan, list) or not plan:
        raise ValueError(
            "Planner returned an invalid or empty execution plan."
        )

    if not all(isinstance(agent, str) for agent in plan):
        raise ValueError(
            "Planner returned invalid agent identifiers."
        )
    resolved_plan = resolve_plan(plan)
    graph = build_graph(resolved_plan)
    research_id = uuid.uuid4().hex

    initial_state = {
        "query": request.query,
        "ticker": request.ticker,
        "period": request.period,
        "sma_window": request.sma_window,
        "ema_window": request.ema_window,
        "rsi_window": request.rsi_window,
        "macd_fast": request.macd_fast,
        "macd_slow": request.macd_slow,
        "bollinger_window": request.bollinger_window,
        "market": None,
        "technical": None,
        "news": None,
        "analysis": None,
        "risk": None,
        "reflection": None,
        "report": None,
    }

    return graph, initial_state, resolved_plan, research_id

def format_analysis_response(result, research_id: str | None = None):

    history = None

    if result.get("market"):

        history_df = result["market"]["history"].dropna().reset_index()

        history_df["Date"] = history_df["Date"].astype(str)

        history = history_df.to_dict(orient="records")

    return {
        "research_id": research_id,
        "market": result["market"]["stock"] if result.get("market") else None,
        "technical": result.get("technical"),
        "history": history,
        "news": result.get("news"),
        "analysis": result.get("analysis"),
        "risk": result.get("risk"),
        "reflection": result.get("reflection"),
        "report": result.get("report")
    }

def event_generator(
    request: AnalysisRequest,
    slot: ResearchSlot | None = None,
):
    try:
        graph, initial_state, resolved_plan, research_id = build_analysis(request)

        yield _serialize_sse({
            "type": "plan",
            "agents": resolved_plan
        })

        completed = 0
        final_state = None

        for event in graph.stream(initial_state, stream_mode="updates"):
            for agent, update in event.items():
                if agent not in resolved_plan:
                    continue

                completed += 1

                if isinstance(update, dict):
                    if final_state is None:
                        final_state = dict(initial_state)
                    final_state.update(update)

                yield _serialize_sse({
                    "type": "progress",
                    "agent": agent,
                    "completed": completed
                })

        if final_state is None:
            raise RuntimeError("Analysis produced no results.")

        formatted_result = format_analysis_response(final_state, research_id=research_id)

        yield _serialize_sse({
            "type": "complete",
            "result": formatted_result
        })

    except RateLimitError as exc:
        logger.warning("ASCENT streaming analysis hit the provider rate limit")
        payload = {
            "type": "error",
            "code": "provider_rate_limited",
            "message": _provider_rate_limit_message(),
        }
        retry_after = _provider_retry_after(exc)
        if retry_after:
            payload["retry_after"] = retry_after
        yield _serialize_sse(payload)
    except Exception:
        logger.exception("ASCENT streaming analysis failed")

        yield _serialize_sse({
            "type": "error",
            "code": "analysis_failed",
            "message": "Analysis failed. Please try again."
        })
    finally:
        if slot is not None:
            slot.release()

@router.get("/{ticker}", response_model=StockInfoResponse)
def get_stock(ticker: str):
    return market_service.get_stock_info(ticker)

@router.get("/{ticker}/history")
def get_stock_history(ticker: str,period: str = Query(default="6mo")):

    history = market_service.get_historical_data(ticker, period)

    records = history.reset_index().to_dict(orient="records")
    return _sanitize_json_value(records)

@router.get("/{ticker}/sma", response_model=list[IndicatorPoint])
def get_sma(ticker: str,window: int = Query(default=20),period: str = Query(default="6mo")):

    history = market_service.get_historical_data(ticker,period)

    sma = technical_service.calculate_sma(history,window)

    return technical_service.format_indicator(sma)

@router.get("/{ticker}/ema", response_model=list[IndicatorPoint])
def get_ema(ticker: str,window: int = Query(default=20),period: str = Query(default="6mo")):

    history = market_service.get_historical_data(ticker, period)

    ema = technical_service.calculate_ema(history, window)

    return technical_service.format_indicator(ema)

@router.get("/{ticker}/rsi", response_model=list[IndicatorPoint])
def get_rsi(ticker: str,window: int = Query(default=14),period: str = Query(default="6mo")):

    history = market_service.get_historical_data(ticker, period)

    rsi = technical_service.calculate_rsi(history, window)

    return technical_service.format_indicator(rsi)

@router.get("/{ticker}/macd", response_model=list[IndicatorPoint])
def get_macd(
    ticker: str,
    fast_window: int = Query(default=12),
    slow_window: int = Query(default=26),
    period: str = Query(default="6mo")
):

    history = market_service.get_historical_data(ticker, period)

    macd = technical_service.calculate_macd(
        history,
        fast_window,
        slow_window
    )

    return technical_service.format_indicator(macd)

@router.get(
    "/{ticker}/bollinger",
    response_model=BollingerBandsResponse
)
def get_bollinger(ticker: str,window: int = Query(default=20),period: str = Query(default="6mo")):

    history = market_service.get_historical_data(ticker, period)

    bands = technical_service.calculate_bollinger_bands(history, window)

    return {
        "upper": technical_service.format_indicator(bands["upper"]),
        "middle": technical_service.format_indicator(bands["middle"]),
        "lower": technical_service.format_indicator(bands["lower"])
    }

@router.post(
    "/analyze",
    response_model=AnalysisResponse
)
def analyze_stock(
    analysis_request: AnalysisRequest,
    request: Request,
    current_user: UserResponse | None = Depends(get_optional_user),
):
    slot = _acquire_research_slot(request, current_user)
    try:
        graph, initial_state, _, research_id = build_analysis(analysis_request)
        result = graph.invoke(initial_state)
        return format_analysis_response(result, research_id=research_id)
    except RateLimitError as exc:
        logger.warning("ASCENT analysis hit the provider rate limit")
        headers = {}
        retry_after = _provider_retry_after(exc)
        if retry_after:
            headers["Retry-After"] = retry_after
        raise HTTPException(
            status_code=503,
            detail={
                "code": "provider_rate_limited",
                "message": _provider_rate_limit_message(),
            },
            headers=headers,
        ) from exc
    finally:
        slot.release()

@router.post("/analyze/stream")
async def analyze_stock_stream(
    analysis_request: AnalysisRequest,
    request: Request,
    current_user: UserResponse | None = Depends(get_optional_user),
):
    slot = _acquire_research_slot(request, current_user)
    return StreamingResponse(
        event_generator(analysis_request, slot),
        media_type="text/event-stream",
        background=BackgroundTask(slot.release),
    )
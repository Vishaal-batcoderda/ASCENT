from app.services.market_service import market_service
from app.services.technical_service import technical_service
from fastapi import APIRouter, Query
from app.schemas.responses import (
    StockInfoResponse,
    IndicatorPoint,
    BollingerBandsResponse
)
from app.schemas.requests import AnalysisRequest
from app.schemas.responses import AnalysisResponse
from app.agents.planner_agent import planner_agent
from app.graph.graph_builder import build_graph, resolve_plan

from fastapi.responses import StreamingResponse
import json

import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/stock",
    tags=["Stock"]
)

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

    return graph, initial_state, resolved_plan

def format_analysis_response(result):

    history = None

    if result.get("market"):

        history_df = result["market"]["history"].dropna().reset_index()

        history_df["Date"] = history_df["Date"].astype(str)

        history = history_df.to_dict(orient="records")

    return {
        "market": result["market"]["stock"] if result.get("market") else None,
        "technical": result.get("technical"),
        "history": history,
        "news": result.get("news"),
        "analysis": result.get("analysis"),
        "risk": result.get("risk"),
        "reflection": result.get("reflection"),
        "report": result.get("report")
    }

def event_generator(request: AnalysisRequest):
    try:
        graph, initial_state, resolved_plan = build_analysis(request)

        yield (
            "data: "
            + json.dumps({
                "type": "plan",
                "agents": resolved_plan
            })
            + "\n\n"
        )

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

                yield (
                    "data: "
                    + json.dumps({
                        "type": "progress",
                        "agent": agent,
                        "completed": completed
                    })
                    + "\n\n"
                )

        if final_state is None:
            raise RuntimeError("Analysis produced no results.")

        formatted_result = format_analysis_response(final_state)

        yield (
            "data: "
            + json.dumps({
                "type": "complete",
                "result": formatted_result
            })
            + "\n\n"
        )

    except Exception:
        logger.exception("ASCENT streaming analysis failed")

        yield (
            "data: "
            + json.dumps({
                "type": "error",
                "message": "Analysis failed. Please try again."
            })
            + "\n\n"
        )

@router.get("/{ticker}", response_model=StockInfoResponse)
def get_stock(ticker: str):
    return market_service.get_stock_info(ticker)

@router.get("/{ticker}/history")
def get_stock_history(ticker: str,period: str = Query(default="6mo")):

    history = market_service.get_historical_data(ticker, period)

    return history.reset_index().to_dict(orient="records")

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
def analyze_stock(request: AnalysisRequest):

    graph, initial_state, _ = build_analysis(request)

    result = graph.invoke(initial_state)
    
    return format_analysis_response(result)

@router.post("/analyze/stream")
async def analyze_stock_stream(request: AnalysisRequest):
    return StreamingResponse(
    event_generator(request),
    media_type="text/event-stream"
)
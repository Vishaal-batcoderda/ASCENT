from pydantic import BaseModel


class IndicatorPoint(BaseModel):
    date: str
    value: float
    
class StockInfoResponse(BaseModel):
    ticker: str
    company: str | None
    current_price: float | None
    price_source: str | None = None
    currency: str | None = None
    market_cap: int | None
    market_cap_currency: str | None = None
    volume: int | None
    high_52_week: float | None
    low_52_week: float | None

class BollingerBandsResponse(BaseModel):
    upper: list[IndicatorPoint]
    middle: list[IndicatorPoint]
    lower: list[IndicatorPoint]

class BollingerResponse(BaseModel):
    upper: float
    middle: float
    lower: float

class TechnicalAnalysisResponse(BaseModel):
    sma: float
    ema: float
    rsi: float
    macd: float
    bollinger: BollingerResponse
    
class PriceHistoryPoint(BaseModel):
    Date: str
    Open: float
    High: float
    Low: float
    Close: float
    Volume: int

class AnalysisResponse(BaseModel):
    research_id: str | None = None
    market: StockInfoResponse | None = None
    technical: TechnicalAnalysisResponse | None = None
    history: list[PriceHistoryPoint] | None = None
    news: str | None = None
    analysis: str | None = None
    risk: dict | None = None
    reflection: dict | None = None
    report: str | None = None
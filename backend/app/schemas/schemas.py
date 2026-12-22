from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class StockQuote(BaseModel):
    symbol: str
    name: str
    exchange: str
    currency: str
    current_price: float
    previous_close: float
    change: float
    change_percent: float
    volume: float
    timestamp: datetime
    indicators: dict


class PredictionRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    horizon_minutes: int = Field(default=60, ge=5, le=1440)


class PredictionOut(BaseModel):
    id: int
    symbol: str
    current_price: float
    predicted_price: float
    horizon_minutes: int
    confidence_score: float
    trend: str
    signal: str
    risk_score: float
    model_version: str
    features: dict
    explanation: str
    created_at: datetime

    class Config:
        from_attributes = True


class PortfolioCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    quantity: float = Field(gt=0)
    avg_buy_price: float = Field(ge=0)


class PortfolioOut(BaseModel):
    id: int
    symbol: str
    quantity: float
    avg_buy_price: float
    current_price: float | None = None
    market_value: float | None = None
    pnl: float | None = None
    pnl_percent: float | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class MarketTrendItem(BaseModel):
    symbol: str
    name: str
    price: float
    change_percent: float
    trend: str
    volume: float

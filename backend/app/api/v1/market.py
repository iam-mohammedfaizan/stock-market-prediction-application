from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.services.market_data import KNOWN_STOCKS, get_quote

router = APIRouter(prefix="/market-trends", tags=["market"])


@router.get("")
def market_trends(_: object = Depends(get_current_user)):
    items = []
    for sym in list(KNOWN_STOCKS.keys())[:10]:
        try:
            q = get_quote(sym)
            trend = "Bullish" if q["change_percent"] > 0.15 else "Bearish" if q["change_percent"] < -0.15 else "Sideways"
            items.append({
                "symbol": q["symbol"],
                "name": q["name"],
                "price": q["current_price"],
                "change_percent": q["change_percent"],
                "trend": trend,
                "volume": q["volume"],
            })
        except Exception:
            continue
    gainers = sorted(items, key=lambda x: x["change_percent"], reverse=True)[:5]
    losers = sorted(items, key=lambda x: x["change_percent"])[:5]
    return {"items": items, "gainers": gainers, "losers": losers}

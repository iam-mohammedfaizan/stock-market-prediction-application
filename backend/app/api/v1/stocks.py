from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.services.market_data import get_quote, get_stock_meta, KNOWN_STOCKS
from app.schemas.schemas import StockQuote

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search")
def search_stocks(q: str = Query("", max_length=32), _: object = Depends(get_current_user)):
    q = q.upper().strip()
    items = []
    for sym, meta in KNOWN_STOCKS.items():
        if not q or q in sym or q in meta["name"].upper():
            items.append({"symbol": sym, **{k: v for k, v in meta.items() if k != "base"}})
    # allow direct symbol lookup even if not in known list
    if q and not any(i["symbol"] == q for i in items):
        meta = get_stock_meta(q)
        items.insert(0, {"symbol": meta["symbol"], "name": meta["name"], "exchange": meta["exchange"], "currency": meta["currency"]})
    return {"items": items[:20]}


@router.get("/{symbol}", response_model=StockQuote)
def get_stock(symbol: str, _: object = Depends(get_current_user)):
    try:
        quote = get_quote(symbol)
        # remove history from schema-shaped response
        return {k: v for k, v in quote.items() if k != "history"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Unable to fetch stock data: {e}")


@router.get("/{symbol}/history")
def get_stock_history(symbol: str, _: object = Depends(get_current_user)):
    try:
        quote = get_quote(symbol)
        return {"symbol": quote["symbol"], "items": quote["history"], "indicators": quote["indicators"]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Unable to fetch stock history: {e}")

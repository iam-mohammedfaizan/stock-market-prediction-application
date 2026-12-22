from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.models import PortfolioItem, User
from app.schemas.schemas import PortfolioCreate, PortfolioOut
from app.services.market_data import get_quote

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


def _enrich(item: PortfolioItem) -> dict:
    try:
        quote = get_quote(item.symbol)
        current = float(quote["current_price"])
    except Exception:
        current = None
    market_value = current * item.quantity if current is not None else None
    cost = item.avg_buy_price * item.quantity
    pnl = (market_value - cost) if market_value is not None else None
    pnl_pct = (pnl / cost * 100) if pnl is not None and cost else None
    return {
        "id": item.id,
        "symbol": item.symbol,
        "quantity": item.quantity,
        "avg_buy_price": item.avg_buy_price,
        "current_price": current,
        "market_value": round(market_value, 4) if market_value is not None else None,
        "pnl": round(pnl, 4) if pnl is not None else None,
        "pnl_percent": round(pnl_pct, 4) if pnl_pct is not None else None,
        "created_at": item.created_at,
    }


@router.get("", response_model=list[PortfolioOut])
def list_portfolio(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    items = db.query(PortfolioItem).filter(PortfolioItem.user_id == current.id).order_by(PortfolioItem.created_at.desc()).all()
    return [_enrich(i) for i in items]


@router.post("", response_model=PortfolioOut)
def add_portfolio_item(payload: PortfolioCreate, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    symbol = payload.symbol.upper().strip()
    item = db.query(PortfolioItem).filter(PortfolioItem.user_id == current.id, PortfolioItem.symbol == symbol).first()
    if item:
        # merge position (weighted avg)
        total_qty = item.quantity + payload.quantity
        if total_qty > 0:
            item.avg_buy_price = ((item.avg_buy_price * item.quantity) + (payload.avg_buy_price * payload.quantity)) / total_qty
        item.quantity = total_qty
    else:
        item = PortfolioItem(user_id=current.id, symbol=symbol, quantity=payload.quantity, avg_buy_price=payload.avg_buy_price)
        db.add(item)
    db.commit()
    db.refresh(item)
    return _enrich(item)


@router.delete("/{item_id}")
def delete_portfolio_item(item_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    item = db.query(PortfolioItem).filter(PortfolioItem.id == item_id, PortfolioItem.user_id == current.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Portfolio item not found")
    db.delete(item)
    db.commit()
    return {"ok": True}

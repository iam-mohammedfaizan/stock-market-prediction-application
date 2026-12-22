from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.ml.predictor import predict_price
from app.models.models import Prediction, User
from app.schemas.schemas import PredictionRequest, PredictionOut

router = APIRouter(tags=["predictions"])


@router.post("/predict", response_model=PredictionOut)
def create_prediction_root(payload: PredictionRequest, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    """Primary predict endpoint (also available under /predictions/predict)."""
    return _create_prediction(payload, db, current)


@router.post("/predictions/predict", response_model=PredictionOut)
def create_prediction(payload: PredictionRequest, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    return _create_prediction(payload, db, current)


def _create_prediction(payload: PredictionRequest, db: Session, current: User) -> Prediction:
    try:
        result = predict_price(payload.symbol, payload.horizon_minutes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Prediction failed: {e}")

    pred = Prediction(
        user_id=current.id,
        symbol=result["symbol"],
        current_price=result["current_price"],
        predicted_price=result["predicted_price"],
        horizon_minutes=result["horizon_minutes"],
        confidence_score=result["confidence_score"],
        trend=result["trend"],
        signal=result["signal"],
        risk_score=result["risk_score"],
        model_version=result["model_version"],
        features=result["features"],
        explanation=result["explanation"],
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred


@router.get("/predictions", response_model=list[PredictionOut])
def list_predictions(limit: int = 50, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    limit = max(1, min(limit, 200))
    q = db.query(Prediction).order_by(Prediction.created_at.desc())
    if current.role != "admin":
        q = q.filter(Prediction.user_id == current.id)
    return q.limit(limit).all()


@router.get("/predictions/{prediction_id}", response_model=PredictionOut)
def get_prediction(prediction_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    pred = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found")
    if current.role != "admin" and pred.user_id != current.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    return pred

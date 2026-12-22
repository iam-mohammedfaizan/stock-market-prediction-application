import os, sys
from fastapi.testclient import TestClient

# ensure backend package import
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.db.session import Base, engine
from app.main import app  # noqa

Base.metadata.create_all(bind=engine)
client = TestClient(app)


def auth_headers():
    email = "test@example.com"
    password = "Test123!"
    r = client.post("/v1/auth/register", json={"email": email, "password": password, "full_name": "Test"})
    # may already exist
    r = client.post("/v1/auth/login-json", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_stock_and_prediction_flow():
    h = auth_headers()
    r = client.get("/v1/stocks/AAPL", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["symbol"] == "AAPL"
    assert body["current_price"] > 0

    r = client.post("/v1/predictions/predict", json={"symbol": "AAPL", "horizon_minutes": 60}, headers=h)
    assert r.status_code == 200
    pred = r.json()
    assert pred["symbol"] == "AAPL"
    assert pred["trend"] in {"Bullish", "Bearish", "Sideways"}
    assert pred["signal"] in {"BUY", "SELL", "HOLD"}
    assert 0 <= pred["confidence_score"] <= 100

    r = client.get("/v1/predictions", headers=h)
    assert r.status_code == 200
    assert len(r.json()) >= 1

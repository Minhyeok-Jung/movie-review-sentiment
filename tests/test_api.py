from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_index_page():
    res = client.get("/")
    assert res.status_code == 200
    assert "감성 분석" in res.text


def test_predict_positive_and_negative():
    pos = client.post("/api/predict", json={"text": "배우들 연기가 정말 최고였고 감동적인 영화"}).json()
    neg = client.post("/api/predict", json={"text": "시간 아깝다 진짜 지루하고 최악의 영화"}).json()
    assert pos["label"] == "긍정"
    assert neg["label"] == "부정"
    assert abs(pos["positive"] + pos["negative"] - 1) < 1e-3


def test_predict_validation():
    assert client.post("/api/predict", json={"text": "   "}).status_code == 400
    assert client.post("/api/predict", json={"text": "가" * 501}).status_code == 413


def test_model_info():
    info = client.get("/api/model-info").json()
    assert info["accuracy"] > 0.8

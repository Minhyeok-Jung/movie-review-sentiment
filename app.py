"""Korean movie review sentiment analysis web app (FastAPI + scikit-learn)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "sentiment.joblib"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"
STATIC_DIR = BASE_DIR / "static"
MAX_CHARS = 500
APP_VERSION = os.getenv("APP_VERSION", "dev")
GIT_SHA = os.getenv("GIT_SHA", "local")

app = FastAPI(title="Movie Review Sentiment Analyzer", version=APP_VERSION)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_model = None


class ReviewIn(BaseModel):
    text: str


def get_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise HTTPException(503, "학습된 모델이 없습니다. 'python scripts/train.py'를 먼저 실행하세요.")
        _model = joblib.load(MODEL_PATH)
    return _model


def key_phrases(model, text: str, top_k: int = 5):
    """Character n-grams that pushed the prediction most, in each direction."""
    vec = model.named_steps["tfidf"]
    clf = model.named_steps["clf"]
    x = vec.transform([text])
    names = vec.get_feature_names_out()
    contrib = x.multiply(clf.coef_[0]).tocsr()
    idx, vals = contrib.indices, contrib.data
    seen, pos, neg = set(), [], []
    for i in np.argsort(-np.abs(vals)):
        token = names[idx[i]].strip()
        if len(token) < 2 or token in seen:
            continue
        seen.add(token)
        (pos if vals[i] > 0 else neg).append({"text": token, "weight": round(float(vals[i]), 3)})
        if len(pos) >= top_k and len(neg) >= top_k:
            break
    return pos[:top_k], neg[:top_k]


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": MODEL_PATH.exists(),
            "version": APP_VERSION, "commit": GIT_SHA}


@app.get("/api/model-info")
def model_info():
    if not METRICS_PATH.exists():
        raise HTTPException(503, "모델 정보가 없습니다. 'python scripts/train.py'를 먼저 실행하세요.")
    info = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    info["version"] = APP_VERSION
    return info


@app.post("/api/predict")
def predict(review: ReviewIn):
    text = review.text.strip()
    if not text:
        raise HTTPException(400, "리뷰 내용을 입력하세요.")
    if len(text) > MAX_CHARS:
        raise HTTPException(413, f"리뷰는 {MAX_CHARS}자 이하로 입력하세요.")
    model = get_model()
    proba = float(model.predict_proba([text])[0][1])
    pos, neg = key_phrases(model, text)
    return {
        "text": text,
        "label": "긍정" if proba >= 0.5 else "부정",
        "positive": round(proba, 4),
        "negative": round(1 - proba, 4),
        "positive_phrases": pos,
        "negative_phrases": neg,
    }

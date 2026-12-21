# 🎬 Movie Review Sentiment Analyzer

한국어 영화 리뷰를 입력하면 **긍정/부정**을 판별하는 웹 서비스입니다.
네이버 영화 리뷰 데이터(NSMC) 약 20만 건으로 모델을 직접 학습하고, FastAPI로 서빙합니다.
오픈소스SW개발방법및도구 HW2 (From Development to Deployment 1) 과제로 바이브 코딩(AI 보조 개발)을 통해 만들었습니다.

- 백엔드: Python, FastAPI, Uvicorn
- 모델: 문자 n-gram TF-IDF + Logistic Regression (scikit-learn), CPU에서 약 20초 학습
- 프론트엔드: HTML / CSS / JavaScript
- CI: GitHub Actions — `main`에 push할 때마다 모델 학습과 테스트를 자동 실행

## 주요 기능

- 리뷰 입력 후 긍정/부정 판별과 확률 막대 표시
- 판단에 영향을 준 표현(문자 n-gram)을 긍정·부정별로 표시
- 예시 리뷰 버튼, Ctrl+Enter 분석, 최근 분석 기록
- 모델 정확도·학습 데이터 수·학습 시각 표시 (`/api/model-info`)
- 오류 처리: 빈 입력, 500자 초과, 모델 미학습

## MLOps 흐름

```
데이터 다운로드(NSMC) → 학습(scripts/train.py) → 평가(metrics.json) → 모델 저장(models/) → API 서빙(app.py)
                                   ↑
                    GitHub push 시 CI가 같은 과정을 자동 재현하고 테스트
```

## 프로젝트 구조

```
├── app.py                      # FastAPI 서버
├── requirements.txt
├── scripts/train.py            # 데이터 다운로드, 학습, 평가, 모델 저장
├── static/                     # index.html, style.css, app.js
├── tests/test_api.py           # API 테스트 (pytest)
├── models/                     # 학습된 모델 (Git에는 올리지 않음)
└── .github/workflows/ci.yml    # GitHub Actions
```

## 설치 (Windows PowerShell 기준)

Python 3.10 이상이 필요합니다.

```powershell
git clone https://github.com/<YOUR_GITHUB_ID>/<YOUR_REPOSITORY>.git
cd <YOUR_REPOSITORY>
python -m pip install -r requirements.txt
```

## 모델 준비 (학습)

데이터(약 19MB)를 내려받아 학습하고 `models/`에 저장합니다. 일반 노트북에서 1분 이내로 끝납니다.

```powershell
python scripts/train.py
```

빠르게 확인만 하려면 `python scripts/train.py --limit 20000` 처럼 일부만 학습할 수 있습니다.

## 실행

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

브라우저에서 http://127.0.0.1:8000 에 접속합니다.

## 테스트

```powershell
python -m pip install pytest httpx
python -m pytest -q
```

## API

`POST /api/predict`

```json
// 요청
{"text": "배우들 연기가 정말 최고였고 감동적인 영화"}
// 응답
{"label": "긍정", "positive": 0.97, "negative": 0.03,
 "positive_phrases": [{"text": "최고", "weight": 0.41}], "negative_phrases": []}
```

## 성능

NSMC 테스트셋(약 5만 건) 기준 정확도 약 86.7%. 반어법이나 맥락이 긴 문장에서는 틀릴 수 있습니다.

## 데이터 출처

Naver Sentiment Movie Corpus — https://github.com/e9t/nsmc (CC0 1.0)

## Docker CI/CD (HW3)

`main`에 push하면 다음이 자동으로 진행됩니다.

```
push → [CI] 학습·테스트 → Docker 이미지 빌드 → Docker Hub 업로드
     → [Deploy] 내 PC(Self-hosted Runner)에서 이미지 pull → 컨테이너 교체 → /health 확인
```

- `.github/workflows/ci.yml`: 테스트가 통과해야만 이미지를 빌드해서 `<DockerHub ID>/movie-review-sentiment` 로 올립니다 (`latest`, 버전, 커밋 SHA 태그).
- `.github/workflows/deploy.yml`: CI가 성공하면 Windows Self-hosted Runner에서 해당 커밋 이미지로 컨테이너를 교체합니다.
- 필요한 GitHub Secrets: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`
- 이미지는 빌드할 때 모델을 학습해서 포함하므로, 컨테이너만 띄우면 바로 동작합니다.
- `/health` 에서 배포된 버전(`VERSION` 파일)과 커밋을 확인할 수 있습니다.
- `scripts/watch.ps1`: 재배포하는 동안 API를 계속 호출해서 성공/실패 횟수와 버전 변화를 기록합니다.

직접 실행: `docker run -d -p 8000:8000 <DockerHub ID>/movie-review-sentiment:latest`

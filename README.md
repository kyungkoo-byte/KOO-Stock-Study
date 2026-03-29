# KOO-Stock-Study

주식 공부를 데이터로 쌓아가고, 매매 시점의 판단 근거를 체계적으로 기록·분석하는 개인 트레이딩 스터디 시스템.

## 핵심 철학

> "매매를 하는 시점에 체크해야 되는 리스트가 무엇인지 — 그 앵커값 자체가 없는 것이 문제"

매매 전 체크리스트를 강제로 통과하게 만들고, 데이터가 쌓이면 **어떤 조건에서 내 매매가 잘 되는가**를 스스로 발견하는 시스템.

## 명령어

| 명령어 | 설명 |
|---|---|
| `/체크` | 매매 전 체크리스트 (14단계) |
| `/매매` | 진입 기록 |
| `/청산` | 청산 기록 + 회고 |
| `/현황` | 열린 포지션 조회 |
| `/최근` | 최근 매매 5건 |

## 설치 및 실행

```bash
# 1. 가상환경 생성
python -m venv .venv
.venv\Scripts\activate  # Windows

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 환경변수 설정
cp .env.example .env
# .env 파일에 TELEGRAM_BOT_TOKEN 입력

# 4. 실행
python src/main.py
```

## 봇 토큰 얻기

`@subkoo_bot` 토큰:
1. Telegram에서 `@BotFather` 접속
2. `/mybots` → `@subkoo_bot` 선택
3. `API Token` 복사 → `.env`의 `TELEGRAM_BOT_TOKEN`에 붙여넣기

## 구조

```
src/
├── bot/
│   ├── checklist.py   # 매매 전 체크리스트 (14단계 ConversationHandler)
│   ├── journal.py     # 진입/청산 기록
│   └── commands.py    # 현황 조회 명령어
├── data/
│   ├── models.py      # DB 스키마 (Trade, Checklist, Note)
│   └── storage.py     # CRUD
└── main.py            # 봇 실행 진입점
```

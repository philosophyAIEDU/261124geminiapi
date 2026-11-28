# 교수님 AI 행정 도우미

**반복적인 행정업무, AI가 분류하고 판단을 도와드립니다.**

Google **Gemini Decisions API**(`gemini-decision-1`, `v1beta`)로 대학 행정업무 요청의 **업무 유형 · 정보 충분 여부 · 시급성 · 민감정보 가능성**을 판단하고, 사람이 최종 검토할 업무를 구분해 주는 교육용 웹앱입니다.

> AI가 교수님을 대신해 중요한 결정을 내리는 것이 아니라, 반복적인 판단과 분류 업무를 도와 교수님이 교육과 연구에 더 집중할 수 있도록 합니다.

제작: **필로소피 AI 교육** — AI로 성장하고, 그 성장을 나눕니다.

---

## 목차
1. [주요 기능](#1-주요-기능)
2. [폴더 구조](#2-폴더-구조)
3. [Gemini Decisions API 연동 방식](#3-gemini-decisions-api-연동-방식)
4. [설치 방법](#4-설치-방법)
5. [Google AI Studio API 키 발급](#5-google-ai-studio-api-키-발급)
6. [환경변수 설정](#6-환경변수-설정)
7. [실행 방법](#7-실행-방법)
8. [예제 데이터 사용 방법](#8-예제-데이터-사용-방법)
9. [검토 정책](#9-검토-정책)
10. [개인정보 보호와 보안](#10-개인정보-보호와-보안)
11. [테스트](#11-테스트)
12. [오류 해결](#12-오류-해결)
13. [API 요금 관련 주의사항](#13-api-요금-관련-주의사항)
14. [배포 방법](#14-배포-방법)

---

## 1. 주요 기능

| 메뉴 | 기능 |
|---|---|
| 홈 | 서비스 소개, 핵심 기능 3가지 |
| AI 업무 분석 | 직접 입력(여러 건, **여러 줄 한꺼번에 붙여넣기**), CSV 업로드(드래그 앤 드롭, UTF-8/UTF-8 BOM/CP949, ‘업무 내용’ 열이 없으면 **열 고르기** — 개인정보 열 경고), **기준일(오늘 날짜)** 설정, 예시 데이터 10건, 개인정보 확인, 진행률 표시, 분석 중지, 실패 업무만 재시도 |
| 분석 결과 | 통계 카드 5종, 유형·시급성·검토 상태 필터, 검색, 정렬, 상세 화면(후보별 확률, 판단 기준), 사람 검토(유형·시급성 수정, 메모, 검토 완료), CSV 다운로드 |
| Gemini Decisions API 알아보기 | noul / choice / score 설명, 일반 Gemini와의 비교, 장점, FAQ, 실습 연결 |
| 이용 방법 | 5단계 안내(설명용 예시 화면), 관리자용 API 키 설정 안내 |
| 검토 기준 설정 (`/settings`) | 신뢰도 임계값과 민감정보 경고 기준 변경 |

**모의 분석 (데모 모드)** — API 키 없이 화면을 체험할 수 있도록 키워드 규칙으로 만든 결과를 보여 줍니다. 모의 결과는 화면의 모든 위치와 CSV에 **‘모의 결과(실제 AI 판단 아님)’** 로 표시됩니다. `ENABLE_DEMO_MODE=false` 로 끌 수 있습니다.

## 2. 폴더 구조

```text
.
├── frontend/                 React + TypeScript + Vite + Tailwind CSS v4 + Lucide
│   ├── src/
│   │   ├── components/       Layout, UI 부품, 배지, 업무 상세(TaskDetail), 상태 배너
│   │   ├── pages/            Home, Analyze, Results, Learn, Guide, Settings
│   │   ├── context/          AppStore (메모리 상태, 분석 실행·재시도·중지)
│   │   ├── services/api.ts   백엔드 호출 (API 키 없음)
│   │   ├── lib/              검토 정책(evaluate.ts + 테스트), 상수, 도움말, 내보내기
│   │   └── types/
│   ├── public/_redirects     Netlify SPA 라우팅
│   └── .env.example
├── backend/                  Python FastAPI + google-genai
│   ├── app/
│   │   ├── main.py           API 엔드포인트, CORS, 요청 크기·횟수 제한, 접속 코드
│   │   ├── decisions.py      Decisions API 질문 정의·호출·응답 해석·오류 변환
│   │   ├── mock.py           모의 분석
│   │   ├── csv_service.py    CSV 해석(인코딩 감지), 안전한 CSV 내보내기
│   │   ├── schemas.py        요청·응답 스키마
│   │   ├── sample_data.py    가상 업무 10건
│   │   └── config.py         환경변수 설정
│   ├── scripts/check_real_api.py   실제 API 연결 점검
│   ├── tests/                pytest
│   ├── requirements.txt
│   └── .env.example
├── sample-data/admin_tasks.csv     가상 업무 10건 (UTF-8 BOM)
├── practice-kit/                 영상 실습용 워크북·촬영 큐시트·실습 CSV (practice-kit/README.md)
├── netlify.toml
└── README.md
```

## 3. Gemini Decisions API 연동 방식

`google-genai` **3.6.1** SDK 소스에서 요청·응답 구조를 확인했고, 실제 엔드포인트(`POST https://generativelanguage.googleapis.com/v1beta/decisions`)가 응답하는 것도 확인했습니다. 다만 아래 [테스트](#11-테스트)에 적었듯이 **유효한 API 키로 호출해 본 적은 아직 없습니다.**

```python
from google import genai

client = genai.Client(api_key=KEY, http_options={"api_version": "v1beta"})  # v1beta 필수
resp = await client.aio.decisions.create(
    model="gemini-decision-1",
    input="[기준일] 2026년 11월 30일 (월)\n[업무 요청]\n<업무 한 건의 내용>",  # 공유 입력 (업무 1건)
    questions={
        "info_sufficient": {"type": "noul", "instructions": "...",
                            "criteria": {"true_description": "...", "false_description": "..."}},
        "category":        {"type": "choice", "instructions": "...",
                            "criteria": {"dept_admin": "학과 행정: ...", ...}},   # 옵션ID → 기준
        "urgency":         {"type": "score", "instructions": "...",
                            "criteria": ["0단계 ...", "1단계 ...", "2단계 ...", "3단계 ..."]},
        ...
    },
)
```

응답(`resp.answers[질문ID]`):

| 유형 | 필드 | 의미 |
|---|---|---|
| noul | `noul`, `confidence` | ‘예’일 확률(0.01~0.99), 신뢰도 = max(p, 1−p) |
| choice | `choice`, `probabilities`, `confidence` | 선택된 옵션 ID, 옵션별 확률, 신뢰도 = 최고 확률 |
| score | `score`, `probabilities`, `legend`, `confidence` | **확률 가중 연속 점수(Σk·p_k, 정수 아님)**, 단계별 확률, 신뢰도 = 최고 확률 |

`prompt_feedback.block_reason` 이 있으면 입력이 차단된 것이며, 이 경우 ‘사람 검토 필요’로 처리합니다.

**업무 한 건 = 요청 한 건.** 한 요청 안에는 같은 업무에 대한 판단 질문 6개를 함께 보냅니다(정보 충분, 기한·영향 정보, 모호함, 민감정보, 업무 유형, 시급성). API의 ‘최대 1,000개 질문’은 **하나의 입력에 대한 질문 수**이므로, 서로 다른 업무를 한 입력에 섞지 않습니다. 여러 건은 프런트엔드가 5건씩 묶어 순서대로 보내고, 서버는 `MAX_CONCURRENCY`(기본 3)만큼만 동시에 호출합니다. SDK는 429와 5xx 응답을 자체적으로 재시도합니다.

> API는 판단 **이유를 글로 제공하지 않습니다.** 상세 화면의 ‘검토 사유’는 반환된 확률에 이 앱의 규칙을 적용한 결과이며, 화면에도 그렇게 표시합니다.

## 4. 설치 방법

필요 프로그램: **Python 3.10 이상**, **Node.js 20 이상**

```bash
git clone <이 저장소 주소>
cd <저장소 폴더>
```

백엔드:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

프런트엔드:

```bash
cd frontend
npm install
```

## 5. Google AI Studio API 키 발급

1. https://aistudio.google.com/apikey 에 Google 계정으로 로그인합니다.
2. **API 키 만들기(Create API key)** 를 누릅니다.
3. 만든 키를 복사해 아래 `backend/.env` 에 붙여 넣습니다.
4. 키는 비밀번호처럼 다뤄 주세요. 프런트엔드 코드, 화면, Git 저장소에 넣지 마세요.

공식 문서: https://aistudio.google.com/docs/decisions-api

## 6. 환경변수 설정

**백엔드** — `backend/.env.example` 을 `backend/.env` 로 복사한 뒤 값을 채웁니다.

| 변수 | 기본값 | 설명 |
|---|---|---|
| `GEMINI_API_KEY` | (없음) | **필수.** 없으면 실제 분석 대신 ‘API 키 없음’ 안내를 보여 줍니다 |
| `GEMINI_MODEL` | `gemini-decision-1` | 모델 |
| `GEMINI_API_VERSION` | `v1beta` | API 버전 (v1beta가 아니면 404가 납니다) |
| `ALLOWED_ORIGINS` | `http://localhost:5173,...` | CORS 허용 프런트엔드 주소(쉼표 구분) |
| `MAX_TASKS_PER_UPLOAD` | `100` | 한 번에 분석할 수 있는 최대 건수 |
| `MAX_TASK_LENGTH` | `2000` | 업무 1건의 최대 글자 수 |
| `MAX_UPLOAD_BYTES` | `1048576` | CSV 최대 크기(1MB) |
| `MAX_CONCURRENCY` | `3` | Gemini 동시 호출 수 |
| `REQUEST_TIMEOUT_SECONDS` | `60` | 호출 1회 제한 시간 |
| `RATE_LIMIT_TASKS_PER_MINUTE` | `120` | IP별 1분당 분석 건수 제한 |
| `ENABLE_DEMO_MODE` | `true` | 모의 분석 허용 여부 |
| `APP_ACCESS_CODE` | (없음) | 값을 넣으면 접속 코드를 아는 사람만 분석·업로드 가능 |

**프런트엔드** — `frontend/.env.example` 참고. 이 파일에는 **API 키를 넣지 않습니다.**

| 변수 | 설명 |
|---|---|
| `VITE_API_BASE_URL` | 배포된 백엔드 주소. 로컬 개발 시 비워 두면 Vite 프록시(`/api` → `localhost:8000`)를 사용 |

## 7. 실행 방법

터미널 두 개를 엽니다.

백엔드 (터미널 1):

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

프런트엔드 (터미널 2):

```bash
cd frontend
npm run dev
```

브라우저에서 http://localhost:5173 을 엽니다. API 문서는 http://localhost:8000/api/docs 에 있습니다.

## 8. 예제 데이터 사용 방법

- **화면에서:** AI 업무 분석 → **예시 데이터** 탭 → 개인정보 확인란 체크 → 분석.
- **CSV로:** `sample-data/admin_tasks.csv` 를 업로드하거나, 화면의 **CSV 예시 파일 다운로드** 버튼으로 받습니다.
- CSV 형식: 첫 줄은 머리글. `업무 내용` 열이 있으면 그대로 쓰고, 없으면 화면에서 쓸 열을 고릅니다(여러 열은 `열 이름: 값 / …`으로 이어 붙임). `ID`(또는 `번호`)는 선택(없으면 T001…), 최대 100건.
- **교수님이 실제로 갖고 있을 법한 자료**(메일함·공문 목록·LMS 게시판·메모·회의록) 예시와 활용법은 `practice-kit/교수님_자료활용_가이드.docx`와 `practice-kit/real-materials/`에 있습니다.
- 10건 모두 **가상 데이터**입니다. 010번은 일부러 모호하게 만든 요청으로, 검토 대상으로 분류되는지 확인하는 데 씁니다.

## 9. 검토 정책

**종합 신뢰도**는 업무 유형, 정보 충분, 시급성 신뢰도 중 가장 낮은 값입니다.

| 종합 신뢰도 | 구분 |
|---|---|
| 0.80 이상 | 일반 검토 |
| 0.60 이상 0.80 미만 | 재확인 권장 |
| 0.60 미만 | 사람 검토 필요 |

이 기준은 **앱의 초기 운영 기준이며, 실제 데이터로 검증된 정확도 기준이 아닙니다.** `/settings` 화면에서 바꿀 수 있고, 바꾼 값은 해당 브라우저에 저장됩니다.

다음 경우에는 신뢰도와 관계없이 **사람 검토 필요**로 표시합니다.
- 입력이 모호함 (noul ≥ 0.5)
- 정보 부족 (정보 충분 noul < 0.5이거나, 그 신뢰도가 사람 검토 기준 미만)
- 민감정보 가능성이 경고 기준 이상
- 업무 유형이 ‘기타·검토 필요’
- API 오류
- 구체적인 기한·영향 근거 없이 2단계 이상의 시급성이 나온 경우. 이때 시급성은 **‘추가 확인 필요’** 로 표시하고 긴급 건수에 넣지 않습니다.

담당자가 수정한 업무 유형, 시급성, 메모, 검토 완료 여부는 **AI 원래 판단과 따로 보관**하며, CSV에도 별도 열로 저장합니다.

## 10. 개인정보 보호와 보안

- API 키는 서버 환경변수로만 다루며, 프런트엔드나 응답에 노출하지 않습니다(테스트로 확인). `.env` 는 `.gitignore` 에 포함되어 있습니다.
- 분석 요청과 결과는 서버 디스크나 DB에 **저장하지 않습니다.** 결과는 브라우저 메모리에만 있으며, 새로고침하면 사라집니다.
- 서버 로그에는 건수와 상태 코드만 남기고 **요청 원문은 남기지 않습니다**(테스트로 확인). 입력 형식 오류(422) 응답도 입력값을 되돌려 보내지 않습니다.
- ⚠️ **업무 내용은 분석을 위해 Google Gemini API(외부 서버)로 전송됩니다.** 이 앱 서버에 저장하지 않는다고 해서 개인정보가 완전히 보호되는 것은 아닙니다. 실제 학생 정보나 비공개 자료는 입력하지 말고, 필요하면 **전송 전에 익명화**해 주세요. 분석 전에는 확인 체크를 받습니다.
- AI의 민감정보 판단은 **참고용**이며, 개인정보를 완벽하게 찾아내는 보안 장치가 아닙니다.
- 제한: 업로드 1MB, `.csv` 확장자만, 최대 100건, 1건당 2,000자, JSON 본문 2MB, IP별 분당 120건.
- CSV 내보내기에서는 `= + - @ | %` 와 탭·줄바꿈으로 시작하는 셀 앞에 `'` 를 붙여 **수식 주입(Formula Injection)** 을 막습니다.
- 외부 공개 배포 시에는 `APP_ACCESS_CODE`(공유 접속 코드), `ALLOWED_ORIGINS`, 요청 제한을 설정하세요. 사용자별 인증이 필요하면 `main.py` 의 `require_access` 를 SSO나 OAuth로 바꾸면 됩니다. 속도 제한은 단일 프로세스 메모리 기반이므로, 서버를 여러 대 둘 때는 Redis 같은 공유 저장소나 게이트웨이 수준의 제한을 쓰세요.

## 11. 테스트

```bash
cd backend && .venv/bin/python -m pytest -q   # 백엔드 42개
cd frontend && npm test                       # 검토 정책 6개
cd frontend && npm run build                  # 타입 검사 + 빌드
```

| 구분 | 내용 | 방식 |
|---|---|---|
| 백엔드 단위·API | 질문 구조, 응답 파싱(SDK 모델 객체 포함), 연속 점수 유지, 차단·누락 응답, 오류 분류(인증·호출 제한·시간 초과·네트워크·404·5xx), 일부 실패 시 성공분 유지, API 키 없음, 키 비노출, 로그 원문 미기록, 422 원문 미반환, 건수·길이·용량 제한, 속도 제한, 접속 코드, CSV(BOM·CP949·자동 ID·중복 ID·빈 파일·열 없음·잘못된 인코딩·100건), 수식 주입 방지 | **모의 SDK 클라이언트** (네트워크 사용 안 함) |
| 프런트엔드 단위 | 신뢰도 구간, 강제 사람 검토 조건, ‘추가 확인 필요’, 담당자 수정 분리, 오류 처리 | Vitest |
| 화면(E2E) | 예시 데이터 → 모의 분석 → 결과 표, 필터, 검색, 정렬, 상세, 도움말, 수정, 검토 완료, CSV 다운로드(BOM, 수식 방지), 설정, CSV 업로드(CP949, 잘못된 확장자, 열 없음), FAQ, 실습 이동, 모바일(가로 넘침 없음, 햄버거 메뉴) | Playwright, **모의 분석 모드** |
| 실제 API | `backend/scripts/check_real_api.py` | **아직 실행하지 못함**(키 없음) |

**실제 API 호출 테스트는 아직 하지 못했습니다.** 개발 환경에 `GEMINI_API_KEY` 가 없었기 때문입니다. 위 표의 결과는 모두 모의 클라이언트나 모의 분석으로 얻은 것입니다. 확인한 것은 다음 두 가지입니다.
- SDK가 만드는 요청을 로컬 서버로 받아 형식을 확인했습니다.
- 가짜 키로 실제 엔드포인트를 호출해 `400 API_KEY_INVALID` 가 오는 것을 확인했습니다(엔드포인트와 v1beta 경로는 존재함).

키를 받은 뒤 아래 명령으로 가상 업무 3건을 실제로 분석해 보세요.

```bash
cd backend && .venv/bin/python scripts/check_real_api.py
```

## 12. 오류 해결

| 증상 | 해결 |
|---|---|
| ‘분석 서버에 연결하지 못했습니다’ | 백엔드(포트 8000)가 실행 중인지 확인합니다. 배포 환경이라면 `VITE_API_BASE_URL` 과 `ALLOWED_ORIGINS` 를 확인합니다 |
| ‘API 키가 설정되지 않았습니다’ | `backend/.env` 에 `GEMINI_API_KEY` 를 넣고 서버를 다시 시작합니다 |
| ‘API 키 인증에 실패했습니다’ | 키 오타, 키 삭제·제한 여부, Gemini API 사용 권한을 확인합니다 |
| ‘모델을 찾을 수 없습니다’ | `GEMINI_API_VERSION=v1beta`, `GEMINI_MODEL=gemini-decision-1` 인지 확인합니다 |
| ‘사용 한도에 도달했습니다’ | 잠시 기다린 뒤 **실패한 업무만 다시 시도** 를 누릅니다. `MAX_CONCURRENCY` 를 낮추는 것도 방법입니다 |
| CSV 한글이 깨지거나 읽히지 않음 | 엑셀에서 ‘다른 이름으로 저장 → CSV UTF-8(쉼표로 분리)’로 저장합니다. CP949 파일도 읽을 수 있습니다 |
| ‘업무 내용으로 쓸 열을 골라 주세요’ | 오류가 아닙니다. 메일·LMS 등에서 내려받은 파일이면 제목·본문처럼 업무 내용이 담긴 열을 고르세요 |
| 날짜가 적힌 업무의 시급성이 이상함 | 분석 화면의 **기준일**이 오늘(또는 자료 기준 날짜)인지 확인하세요 |
| 결과가 사라짐 | 의도된 동작입니다. 결과는 저장하지 않으니 CSV로 내려받아 두세요 |

## 13. API 요금 관련 주의사항

Gemini Decisions API는 사용량에 따라 요금이 발생할 수 있습니다. 이 앱은 **업무 1건당 API 요청 1회**를 보냅니다(판단 질문 6개 포함). 100건을 분석하면 요청 100회입니다. 무료 이용 범위와 실제 요금은 Google AI Studio의 최신 안내를 확인하세요. 실패한 업무를 재시도하면 추가 요청이 생깁니다. 모의 분석은 API를 호출하지 않습니다.

## 14. 배포 방법

### 프런트엔드 (Netlify)
1. Netlify에서 이 저장소를 연결합니다. 루트의 `netlify.toml` 이 `frontend` 를 빌드해 `dist` 를 배포합니다.
2. **Site settings → Environment variables** 에 `VITE_API_BASE_URL=https://<백엔드 주소>` 를 추가하고 다시 배포합니다.
3. SPA 라우팅은 `frontend/public/_redirects` 가 처리합니다.

### 백엔드 (Render, Railway, Cloud Run, 일반 서버 등)
- 시작 명령: `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (작업 폴더는 `backend`)
- 설치: `pip install -r requirements.txt`
- 환경변수: `GEMINI_API_KEY`(서비스의 비밀 저장소에), `ALLOWED_ORIGINS=https://<Netlify 주소>`, 공개 배포라면 `APP_ACCESS_CODE`, 필요하면 `ENABLE_DEMO_MODE=false`
- 프록시 뒤에 둘 때는 IP별 제한이 정확하도록 `uvicorn --proxy-headers --forwarded-allow-ips=<프록시 IP>` 를 사용하세요.
- HTTPS 환경에서만 운영하세요.

---

ⓒ 필로소피 AI 교육 · 실습 데이터는 모두 가상 데이터입니다.

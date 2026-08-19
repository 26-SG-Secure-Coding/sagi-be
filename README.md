# RentGuard SG — Backend

싱가포르 임대차 계약서(PDF/이미지/붙여넣은 텍스트)를 업로드하면 OpenAI 모델이 사기·불공정 조항을 찾아주는 FastAPI 백엔드입니다. 파일 업로드 시 PaddleOCR로 텍스트를 추출하는 동시에 원본 페이지 이미지도 함께 LLM에 전달해, 손글씨 메모나 원/체크 표시 같은 텍스트로는 잡히지 않는 시각적 단서까지 반영합니다.

프론트엔드 저장소: `sagi-fe` (별도 리포지토리, 이 백엔드를 `VITE_API_BASE_URL` 등으로 호출).

## 아키텍처 요약

| 구성 요소 | 설명 |
|---|---|
| `main.py` | FastAPI 앱 전체 (인증, 레이트리밋, OCR, LLM 호출) |
| 인증 | Google OAuth 2.0 ID 토큰 검증 (아래 참고) |
| OCR | PaddleOCR (영어), PDF는 `pymupdf`로 페이지별 이미지 변환 |
| LLM | OpenAI Responses API (`client.responses.parse`), Structured Output으로 JSON 스키마 강제 |
| 레이트리밋 | `slowapi`, IP 기준 (in-memory, 단일 프로세스 기준) |
| 상태 저장소 | 없음 (완전 stateless — DB/세션 없이 매 요청 독립 처리) |

## 인증: Google OAuth 2.0

이 백엔드는 자체 로그인/세션을 만들지 않습니다. 대신 프론트엔드가 **Google Identity Services**로 로그인시킨 뒤 발급받은 **ID 토큰**을 그대로 `Authorization: Bearer <ID 토큰>`으로 보내면, 백엔드는 매 요청마다 그 토큰을 구글 공개키로 검증합니다.

```
[브라우저] --Google 로그인 팝업--> [Google]
[브라우저] <--ID 토큰(JWT)------- [Google]
[브라우저] --Authorization: Bearer <ID 토큰>--> [이 백엔드] --구글 공개키로 서명/aud/만료 검증--> [Google]
```

- 검증 항목: 서명, 만료 시간(`exp`), audience(`aud`)가 `GOOGLE_CLIENT_ID`와 일치하는지
- 서버 측 세션/DB 없음 — 토큰 자체가 매 요청의 유일한 인증 근거
- 현재는 **유효한 Google 계정이면 누구나 허용** (이메일 화이트리스트 없음)
- 검증 실패(토큰 없음/만료/서명 불일치/audience 불일치) 시 `401`

### Google Cloud Console 설정

1. [Google Cloud Console](https://console.cloud.google.com/) → 프로젝트 생성 또는 선택
2. **APIs & Services → OAuth consent screen** 설정 (User type: External, 앱 이름/이메일만 있으면 충분 — scope 추가 불필요, 로그인 후 이메일만 사용)
3. **APIs & Services → Credentials → Create Credentials → OAuth client ID → Web application**
4. **Authorized JavaScript origins**에 프론트엔드 도메인 등록 (예: `http://localhost:5173`, 배포 도메인)
5. 생성된 **Client ID**를 아래 두 곳에 동일하게 설정:
   - 백엔드: `.env`의 `GOOGLE_CLIENT_ID`
   - 프론트엔드(`sagi-fe`): `VITE_GOOGLE_CLIENT_ID` (Google Identity Services 로그인 버튼에 사용)

프론트엔드는 Google Identity Services JS SDK로 로그인 버튼을 렌더링하고, 로그인 성공 콜백에서 받은 `credential`(ID 토큰)을 그대로 이 백엔드에 Bearer 토큰으로 보내면 됩니다. 백엔드 쪽 별도 콜백/리다이렉트 엔드포인트는 필요 없습니다.

## 설치 및 실행

### 요구사항

- Python 3.12+
- (선택) Docker — 배포/일관된 환경 실행용

### 로컬 실행

```bash
git clone <repo-url>
cd sagi-be
python -m venv .venv
source .venv/Scripts/activate   # Windows(Git Bash); macOS/Linux는 source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
# .env를 열어 OPENAI_API_KEY, GOOGLE_CLIENT_ID 등을 채운다

uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

서버가 뜨면 `http://localhost:8080`에서 API를 사용할 수 있습니다.

### Docker 실행

```bash
docker build -t rentguard-be .
docker run --env-file .env -p 8080:8080 rentguard-be
```

Docker 이미지는 빌드 시점에 PaddleOCR 모델 가중치를 미리 내려받아 포함하므로, 컨테이너는 런타임에 OCR 모델 다운로드를 위한 네트워크 접근이 필요 없습니다.

### 테스트

```bash
pip install -r requirements-dev.txt
pytest
```

테스트는 OpenAI/Google 검증 호출을 모두 모킹하므로 실제 API 키나 네트워크 접근 없이 실행됩니다 (`OPENAI_API_KEY`, `GOOGLE_CLIENT_ID`는 테스트 파일에서 더미 값으로 설정됨).

## 환경 변수

| 변수 | 필수 | 기본값 | 설명 |
|---|---|---|---|
| `OPENAI_API_KEY` | ✅ | — | OpenAI API 키 |
| `OPENAI_MODEL` | | `gpt-5` | 계약서 분석에 쓸 모델 |
| `ANALYSIS_TEMPERATURE` | | `0` | 응답 일관성을 위한 샘플링 온도 (reasoning 전용 모델은 미지원) |
| `GOOGLE_CLIENT_ID` | ✅ | — | 프론트엔드 Google 로그인과 동일한 OAuth 클라이언트 ID |
| `CORS_ORIGINS` | | (빈 값) | API를 직접 호출할 수 있는 브라우저 origin (콤마 구분). nginx/vite 프록시 뒤에서만 쓰면 비워둬도 됨 |
| `ANALYZE_RATE_LIMIT` | | `10/minute` | `/api/analyze-contract`의 클라이언트(IP)당 요청 제한 |

## API 스펙

### `POST /api/analyze-contract`

계약서 텍스트 또는 파일을 분석해 위험 조항을 반환합니다.

**인증**

```
Authorization: Bearer <Google ID 토큰>
```

**요청** — `multipart/form-data`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `propertyType` | `"hdb"` \| `"private"` | ✅ | HDB 플랫 / 민간 주거용 여부 (표준 조항 판단 기준이 다름) |
| `contractText` | string | ⚠️ | 붙여넣은 계약서 텍스트. `file`이 없으면 필수 |
| `file` | file (PDF/이미지) | ⚠️ | 업로드된 계약서 파일. `contractText`가 없으면 필수. 최대 20MB |

`contractText`와 `file` 중 최소 하나는 있어야 합니다.

**응답** — `200 OK`, `application/json`

```jsonc
{
  "score": 62,               // 0(매우 위험) ~ 100(문제 없음)
  "summary": "한 문장 요약",
  "findings": [
    {
      "id": "string",
      "severity": "high" | "medium" | "low",
      "title": "string",
      "suspiciousText": "계약서에서 그대로 인용한 문장",
      "evidence": "왜 위험한지 설명",
      "suggestion": "서명 전 확인/질문해야 할 것",
      "templateReference": "string | null"
    }
  ]
}
```

**curl 예시**

```bash
curl -X POST http://localhost:8080/api/analyze-contract \
  -H "Authorization: Bearer $GOOGLE_ID_TOKEN" \
  -F "propertyType=hdb" \
  -F "contractText=Tenant shall pay a non-refundable deposit under all circumstances..."
```

파일 업로드:

```bash
curl -X POST http://localhost:8080/api/analyze-contract \
  -H "Authorization: Bearer $GOOGLE_ID_TOKEN" \
  -F "propertyType=private" \
  -F "file=@contract.pdf"
```

**에러 응답**

| 상태 코드 | 상황 |
|---|---|
| `400` | `contractText`와 `file`이 둘 다 없음 |
| `401` | Bearer 토큰 없음, 또는 유효하지 않은/만료된 Google ID 토큰 |
| `413` | 업로드 파일이 20MB 초과 |
| `422` | `propertyType`이 `hdb`/`private`가 아님, 또는 업로드 파일을 OCR로 읽지 못함 |
| `429` | `ANALYZE_RATE_LIMIT` 초과 |
| `502` | OpenAI 호출 실패 |

파일 업로드 요청은 내부적으로 OCR 초안 분석 후 시각적 마크(원/체크 표시) 오독을 줄이기 위한 자기교정 패스를 한 번 더 거치므로, 텍스트만 보내는 요청보다 응답 시간이 더 걸릴 수 있습니다.

## 배경: 유저 스토리 (한국인 유학생 페르소나)

### 페르소나

| 항목 | 내용 |
|---|---|
| 이름 | 김지우 (가상) |
| 상황 | 싱가포르 소재 대학 입학 예정, 첫 해외 자취 |
| 배경 | 싱가포르 임대차법(Tenancy Law), Stamp Duty, TA(Tenancy Agreement) 조항에 대한 사전 지식 없음 |
| 언어 | 영어 계약서 독해는 가능하나 법률 용어에 익숙하지 않음 |
| 목표 | 안전하게 방을 구하고, 불리한 조항에 서명하지 않기 |

### 유저 스토리

As a 싱가포르로 유학 온 한국인 학생으로서,
I want to 임대차 계약서의 조항을 이해하고 계약 전 위험 요소를 미리 확인하고 싶다,
So that 잘 모르는 법률/관행 때문에 보증금을 잃거나 불리한 조건에 묶이지 않을 수 있다.

### 겪는 어려움 (Pain Points)

| 단계 | 어려움 | 왜 문제인가 |
|---|---|---|
| 계약 전 정보 탐색 | Singapore Tenancy Agreement(TA)의 표준 구조를 모름 | 어떤 조항이 "정상"이고 어떤 게 "이례적"인지 판단 불가 |
| Stamp Duty | 임대차 계약에도 인지세(Stamp Duty)가 있다는 사실 자체를 모름 | 미납 시 법적 효력 문제 발생 가능, 세금 계산법 낯섦 |
| Security Deposit | 통상 1개월(1년 계약)/2개월(2년 계약) 보증금 관행을 모름 | 집주인이 과도한 금액을 요구해도 이상함을 못 느낌 |
| Diplomatic Clause | 조기 퇴거 시 필요한 "외교 조항" 존재를 모름 | 유학생 신분(비자 만료, 조기 귀국 등) 리스크 대비 불가 |
| Minor's Clause / Guarantor | 미성년자·유학생 신분에서 보증인(Guarantor)이 필요할 수 있음을 모름 | 계약 자체가 무효화되거나 부모 서명이 뒤늦게 필요해짐 |
| Maintenance 책임 구분 | 에어컨 서비스, 소소한 수리비를 세입자가 부담하는 관행(주로 S$150~200 이하 건)을 모름 | 나중에 예상 밖의 비용 청구를 받고 분쟁 발생 |
| 부동산 중개인(Agent) 신뢰 | 에이전트가 세입자 편인지 집주인 편인지 구조를 모름 (Co-broking 등) | 중개 수수료 관행, 이해 상충 가능성을 인지 못함 |
| 계약 해지/분쟁 절차 | 문제가 생겼을 때 어디에 문의해야 하는지 모름 (CEA, Small Claims Tribunal 등) | 분쟁 발생 시 대응 방법을 몰라 손해를 감수하게 됨 |
| 언어/문화 장벽 | "Letter of Intent(LOI)"에 서명하면 이미 구속력이 생긴다는 사실을 간과 | 계약 의사가 없어도 예치금을 몰수당할 수 있음 |

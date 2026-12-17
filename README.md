<div align="center">

<img src=".github/readme/header.svg" width="100%" alt="TradePilot">

# TradePilot

**VLM·LLM 기반 무역문서 분석 및 지능형 업무지원 서비스**<br>
*An on-premise AI assistant that turns English trade documents (invoices, purchase orders) into plain-Korean explanations, standardized trade data and action checklists.*

</div>

> [!TIP]
> 영문 인보이스·발주서(PO)를 PDF·스캔·사진으로 한 번 업로드하면, 핵심 거래정보를 한글 표로 정리하고 금액을 자동 검산한 뒤,
> 무역 비전문가도 이해할 수 있는 쉬운 해설과 할 일 체크리스트를 만들어 주는 온프레미스 AI 서비스입니다.
> 외부 API 없이 사내 GPU 서버 한 대(RTX 4090)에서 문서 한 장을 평균 **11.2초**에 처리합니다.

<div align="center">

![status](https://img.shields.io/badge/status-완료%20·%2012.17%20최종%20발표-3F5AD9?style=for-the-badge)
![period](https://img.shields.io/badge/기간-2026.11.23~12.17-7C5CFF?style=for-the-badge)
![team](https://img.shields.io/badge/team-Eye2Text%20(3인)-10B981?style=for-the-badge)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-FFD21E?style=flat-square&logo=huggingface&logoColor=black)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![RTX 4090](https://img.shields.io/badge/RTX%204090-76B900?style=flat-square&logo=nvidia&logoColor=white)

<img src=".github/readme/pipeline.svg" width="100%" alt="업로드 → VLM 추출 → 코드 검산 → 키워드 RAG → LLM 번역·해석 → 결과 화면">

</div>

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 🧭 목차
1. [왜 만드나요](#-1-왜-만드나요)
2. [무엇을 하나요](#-2-무엇을-하나요)
3. [어떻게 동작하나요](#-3-어떻게-동작하나요)
4. [팀원별 역할과 작업 내용](#-4-팀원별-역할과-작업-내용)
5. [기술 스택](#-5-기술-스택)
6. [저장소 구조](#-6-저장소-구조)
7. [일정과 마일스톤](#-7-일정과-마일스톤)
8. [성공 기준](#-8-성공-기준)
9. [데이터·모델 출처와 라이선스](#-9-데이터모델-출처와-라이선스)
10. [협업 규칙](#-10-협업-규칙)

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 💡 1. 왜 만드나요

무역 전담 인력이 없는 국내 중소기업 실무자는 해외 거래처의 영문 인보이스·발주서를 받으면 세 단계에서 막힙니다.

| 병목 | 내용 |
| --- | --- |
| ① 정보 탐색 | 거래처마다 양식·항목 이름·배치가 달라 필요한 거래정보를 찾는 데 시간이 걸린다 |
| ② 용어 해석 | Incoterms, Payment Terms 같은 전문용어와 축약된 거래조건을 따로 검색·번역해야 한다 |
| ③ 후속 업무 정리 | 결제·구매·생산·물류 부서가 확인할 일을 다시 정리해야 하고, 전달 과정에서 오기입·누락이 생긴다 |

**근거**
- ICT 중소기업의 해외진출 애로 중 "무역 전문 인력 부족"은 2017년 15.9%에서 2022년 29.2%로 늘어 2위가 되었다 (과학기술정보통신부, 「ICT중소기업실태조사」, KOSIS).
- 수출입신고서를 정정하면 오류점수가 누적되어 P/L(무서류) 신고 정지, 검사비율 상향 등의 제재를 받는다 (관세청, 「수출입신고 오류방지에 관한 고시」). 원본 거래 문서 단계에서 정확히 읽고 검산하는 것이 중요하다.
- 인보이스·PO에는 거래처·단가·계좌 같은 영업 기밀이 들어 있어, 외부 클라우드 API 없이 사내에서 처리할 필요가 있다.

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 🎯 2. 무엇을 하나요

| ID | Must 기능 | 완료 기준 | 최종 결과 |
| --- | --- | --- | --- |
| FR-01 | 문서 업로드 및 핵심 필드 추출 | 지정된 JSON 스키마 파싱 오류 0건 | 학습 정답 5,000건 형식 오류 0건, 처음 보는 양식 정확도 **98.4%** |
| FR-02 | 데이터 검증 (품목 금액 합산 ↔ 문서 총액 검산) | 추출 수치의 계산 오류 탐지 | 금액 오류 탐지 **52 / 52**, 숫자 보존 100% |
| FR-03 | 한글 번역 및 거래정보 구조화 | 당사자·품목·총액·결제 조건·마감일·배송이 한글 결과에 누락 없이 매핑 | 무역 용어 적중률 **100%** (1,090건) |
| FR-04 | 쉬운 업무 해설 및 할 일 체크리스트 | 당사자·금액 흐름·결제 방법·기한이 들어간 해설 + 문서에서 나온 할 일 | 팀원 채점 **95.1%** (문서 30건, 기준 85%) |

**함께 구현한 업무 기능**
- 📍 **원문 위치 표시**: 추출한 값이 원문 어디에 있는지 같은 색 네모로 보여 줍니다. 스캔·사진은 OCR로 글자 위치를 찾습니다.
- 📷 **선명도 검사**: 흐린 사진은 분석 전에 걸러 재촬영을 안내합니다.
- 🗄️ **문서 보관함**: 분석한 문서와 할 일을 SQLite에 저장하고 처리 상황을 추적합니다.
- ✉️ **송금 요청 메일 (MCP)**: 금액 검산을 통과한 송장은 코드가 메일 초안을 채우고, 사람이 확인해 [전송]하면 메일 MCP 서버가 Gmail로 보냅니다.

**결과 화면에 나오는 해설 예시**
> [!NOTE]
> 영국 Atlas Cycles가 자전거 11대 등을 판매한 송장이에요. 결제 조건은 30일 이내 지급(Net 30)이라 2027.01.03까지 15,691.93 GBP를 보내야 해요.
> 품목은 투어링 자전거 TR-900 11대(11,319.54 GBP)와 페달 등 부품 16개(1,252.10 GBP)이고, 할인·운임·부가세 3,120.29 GBP가 더해졌어요. 품목 금액을 다시 더해 보니 총액과 맞아요.
> 대금은 영국 NatWest 런던 지점 계좌로 보내면 돼요.

> [!WARNING]
> **제외 범위**: 통관·관세 신고 자동화, ERP·회계 시스템 연동, 영어 외 문서 (향후 확장 계획으로 남겨 둠)

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 🔧 3. 어떻게 동작하나요

```mermaid
flowchart LR
    A["1 입력 · PDF 변환<br/>200dpi 이미지 · 전자 PDF 텍스트 힌트"] --> B["2 선명도 검사<br/>흐린 사진은 재촬영 안내"]
    B --> C["3 VLM 필드 추출<br/>Qwen2.5-VL → JSON · 후처리 R-01~24"]
    C --> D["4 코드 검산 · 보안<br/>품목·세금·총액 재계산 · 인젝션 문구 격리"]
    D --> E["5 키워드 RAG<br/>무역 용어집 · 코드표 매칭"]
    E --> F["6 용어 고정 번역<br/>A.X 4.0 Light · 숫자 보존"]
    F --> G["7 해설 · 할 일 생성<br/>A.X 4.0 Light"]
    G --> H["8 반환 · 보관 · 메일<br/>원문 위치 표시 · 보관함 · 송금 요청 메일"]
```

> [!IMPORTANT]
> **설계 원칙**
> - **숫자는 코드가 책임진다.** 금액·날짜·수량은 LLM에 보내지 않고, 검산한 JSON 값을 형식만 맞춰 그대로 넣는다. 송금 할 일도 코드가 쓴다.
> - **용어는 용어집이 책임진다.** 무역 용어집의 키워드로 문서 표현을 찾아(키워드 기반 RAG) 용어를 고정한다. 같은 영문 용어는 어느 문서에서든 같은 한국어로 나온다.
> - **LLM은 문장을 책임진다.** 같은 로컬 LLM(A.X 4.0 Light)을 두 번 호출해 ① 품목·조건·문장을 한국어로 번역하고(용어는 `[[T1]]` 같은 자리표시로 가렸다가 용어집 번역으로 되돌림) ② 받은 사실만으로 쉬운 해설과 할 일을 쓴다. 번역 뒤 코드가 자리표시와 숫자를 검사해 어긋나면 한 번 더 번역하고, 그래도 다르면 원문을 그대로 보여 준다.
> - **실행은 사람이 확인한다.** 메일은 코드가 채운 초안을 사람이 보고 [전송]해야 MCP로 나간다.
> - **외부로 나가지 않는다.** 두 모델 모두 사내 RTX 4090 한 장에 4bit로 상시 올려(13.5GB) 실행한다.

**최종 결과** (학습에 쓰지 않은 문서 기준)

| 지표 | 결과 |
| --- | --- |
| VLM 처음 보는 양식 정확도 | 80.5% → **98.4%** 🏆 (베이스 모델 → 최종 학습 + 후처리) |
| 무역 핵심 항목 정확도 | 24.2% → **98.9%** |
| 환각 (빈 항목을 지어서 채움) | 32.4% → **0.1%** |
| 무역 용어 적중률 | **100%** (1,090건) |
| 금액 오류 탐지 · 숫자 보존 | **52 / 52** · 100% |
| 해설 · 할 일 팀원 채점 | **95.1%** (252 / 265, 애매 21개 제외 · 부적절로 세어도 88.1%) |
| 평균 처리 시간 | **11.2초** (목표 30초, VLM 추출 8.0초) |
| Docker 전환 전후 결과 | 25 / 25 동일 |

<details>
<summary>학습 전 사전 테스트 (참고: Qwen2.5-VL-7B 베이스, RTX 4090, 평가셋 송장 50건·발주서 50건)</summary>

| 입력 방식 | 송장 정확도 | 발주서 정확도 | 문서당 시간 |
| --- | --- | --- | --- |
| 스캔 이미지 | 98.8% | 91.6% | 약 9~12초 |
| PDF 이미지 | 98.7% | 88.7% | 약 9~12초 |
| PDF 이미지 + 텍스트 힌트 | 99.7% | 93.1% | 약 9~12초 |

</details>

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 👥 4. 팀원별 역할과 작업 내용

**팀명: Eye2Text** · PM: 한병준 · 커밋 기록 기준으로 정리했고, 같은 일은 마무리한 사람 한 명에게만 적었습니다.

| 이름 | 역할 | 한 줄 요약 |
| --- | --- | --- |
| **김종호** | ![](https://img.shields.io/badge/Vision%20·%20Data%20·%20평가-3F5AD9?style=flat-square) | 문서를 "읽는" 부분: VLM을 고르고 프롬프트·후처리 규칙을 다듬고, 평가와 품질 판정을 맡았다 |
| **이규남** | ![](https://img.shields.io/badge/LLM%20·%20Backend-EC4899?style=flat-square) | 문서를 "설명하는" 부분: 학습 데이터·학습 환경, 검산·RAG·번역·해설 엔진, 백엔드 배포와 메일 연계를 만들었다 |
| **한병준** | ![](https://img.shields.io/badge/PM%20·%20Frontend-10B981?style=flat-square) | 문서를 "보여주는" 부분: 화면·보관함·원문 위치 표시와 용어집·대응 규칙을 만들고, 일정과 결과보고서를 총괄했다 |

### 🔵 김종호 — Vision · Data · 평가

**작업 폴더**: [`members/jongho/`](members/jongho/)

| 분야 | 한 일 |
| --- | --- |
| VLM 선정 | Qwen2.5-VL-7B · InternVL3-8B 학습 전 비교 → 완전히 맞힌 문서가 더 많은 Qwen 선정 |
| 프롬프트 | v2 → s06 개선: 무역 문서 항목 이름 대응표, 효과 있는 규칙만 남기기, 발주처 · 공급사 · 구매자 역할 구분 |
| 학습 · 모델 결정 | InternVL3 · Qwen QLoRA 파인튜닝 파이프라인, v5 재학습 모델 평가 → 서비스 모델 v4 확정 |
| 후처리 | VLM 출력 정리 규칙 R-01 ~ R-22 (항목 이름 동의어 통일, 소계가 없을 때 품목 합으로 총액 검산 등) |
| 평가 | 통합 평가 도구(eval_v4), 평가 데이터 누수 점검, 데이터 명세 v1, 필드 F1 측정(dev 99.3% · 처음 보는 양식 98.6%), v4 최종 시험 |
| 품질 판정 | 테스트 케이스 13종 판정, 해설 · 체크리스트 적절성 채점(95.1%)과 채점에서 나온 해설 풀이 개선(Net N 기준일, 인도 조건 장소) |
| 화면 다듬기 | 홈 · 무역 문서 보관함의 문구 · 아이콘 · 배치 정리 |
| 결과보고서 | 결과보고서 후반부(21 ~ 40장) 제작: 구현 과정 및 결과, 서비스 확장 가능성 |

### 🩷 이규남 — LLM · Backend

**작업 폴더**: [`members/knlee/`](members/knlee/)

| 분야 | 한 일 |
| --- | --- |
| 저장소 · 스키마 | 프로젝트 구조와 README, 데이터 내려받기 · 정제 도구, 추출 JSON 스키마 v0.1 → v0.2 |
| 학습 데이터 | 합성 발주서 생성기(양식 8종, 정답 자동 생성), AI Hub 정답 전수 검사, 세 데이터를 합친 학습 목록(v4 · v5) |
| 학습 환경 | 시험 학습 2,000건 무인 실행, 클라우드 A100 학습 스크립트(DDP · bf16), 4bit 평가 · 어댑터 병합 |
| 검산 · 보안 | 품목 · 세율 · 총액 검산(V-01 ~ 07), 금액 검산 평가 세트, 흐린 이미지 차단, 문서 속 지시 문구 격리 |
| RAG · 번역 | 키워드 RAG 엔진(`retrieval.py`), 추가 용어집 159개, 무역 용어 적중률 측정(1,090건), 용어 고정 LLM 번역(A.X 토크나이저 숫자 오류 수정), 번역 모델 비교(A.X vs EXAONE) |
| 해설 · 할 일 | 쉬운 해설과 할 일 생성, 송금은 코드 · 문서 요청은 LLM으로 나눈 할 일 규칙, 적절성 평가용 문서 30건 · 채점 기준 준비 |
| 백엔드 · 배포 | FastAPI 파이프라인 통합, Docker 이미지 · Compose 배포와 팀 서버 전환 |
| 업무 연계 | 송금 요청 메일 MCP (사람이 [전송], 원문 이미지 첨부, 보낼 내용 미리보기) |
| 결과보고서 | 결과보고서 초안 v1 · v2 |

### 🟢 한병준 — PM · Frontend

**작업 폴더**: [`members/hbj/`](members/hbj/)

| 분야 | 한 일 |
| --- | --- |
| 기획 · 관리 | 기획서 총괄, 개발 계획서 v0.2 · v0.3(담당자별 오전 · 오후 일정, 진행률, 회의 안건) |
| UX · 디자인 | UX 정의서, UI 프로토타입, 디자인 시안 비교 → 최종 화면 디자인 |
| 화면 | 백엔드 · 화면 뼈대(FastAPI 목업 모드 · React) 첫 구성과 서버 첫 배포, 홈 · 문서 불러오기, 결과 화면(원문 대조 · 거래정보 표 · 해설 · 할 일) |
| 무역 문서 보관함 | 설계 · DB 스키마, SQLite 저장 · API, 남은 할 일 추적 · 검산 오류 묶음 |
| 원문 위치 표시 | 추출한 값의 원문 위치 표시, 스캔 · 사진은 RapidOCR(CPU) 글자 위치로 연결(`POST /ocr`) |
| 학습 데이터 | AI Hub 상업송장 양식 분류 · 분할, 스키마 v0.2 정답 자동 생성기, 학습 · 평가 목록 변환 |
| 용어집 · 대응 규칙 | 통합 무역 용어집 구축(스키마 칸 번역표 포함), 핵심 용어 233개 전수 검수, 대응 규칙 60개(`knowledge/rules.yaml`) |
| 후처리 보강 | VLM 출력 JSON 복구, R-10 할인 전 소계 검산, R-23 발주서 요청 사항, R-24 발행처 · 공급사 바뀜, 부가 비용 차이 처리 |
| 시연 | 2026년판 시연 문서 · 스캔 제작, 보관함 시연 문서 43건, 시연 영상 |
| 결과보고서 | 결과보고서 전반부(1 ~ 20장) 제작: 프로젝트 개요, 역할분담 · 일정 · 활용장비, 전체 파이프라인 · 아키텍처, 전체 통합 · 디자인, 기획서 · 최종보고서 PDF |

### 🤲 함께 하는 일
- **JSON 스키마 확정**: 세 파트를 잇는 계약이라 전원이 함께 결정했습니다 (v0.2, 11.30).
- **매일 합쳐 시험**: 각자 맡은 모듈을 날마다 합쳐 실제 서버에서 처음부터 끝까지 돌려 봤습니다.
- **교차 검토**: 데이터 · 정답 생성기 · 후처리 · 해설은 만든 사람과 다른 팀원이 검토했습니다.
- **결과물 제작 (12.15 ~ 12.17)**: 결과보고서, 발표, 시연 영상

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 🧰 5. 기술 스택

| 영역 | 사용 기술 |
| --- | --- |
| Vision (문서 인식) | Qwen2.5-VL-7B-Instruct 파인튜닝 (5,000건 · 양식 14종 · 프롬프트 s06). InternVL3-8B와 학습 전 비교 후 선정 |
| LLM (번역 · 해설) | A.X 4.0 Light 7B. EXAONE 3.5와 블라인드 평가(3명 459표) 후 선정 |
| RAG | 키워드 기반 RAG (통합 무역 용어집 8,937개 + 관세청 HS 코드 12,469개). 벡터 검색은 쓰지 않음 |
| OCR | RapidOCR (CPU) — 스캔·사진의 원문 위치 표시 전용 |
| 문서 처리 | PyMuPDF (200dpi 렌더링 · 전자 PDF 텍스트 추출), Pillow (선명도 검사) |
| Backend | Python 3.11, FastAPI, PyTorch 2.6, Hugging Face Transformers, bitsandbytes (4bit), SQLite, MCP |
| Frontend | React (Vite), Nginx |
| 배포 | Docker Compose — web · backend 컨테이너 2개, 모델 · 실행 기록 · 보관함은 볼륨 |
| 실행 환경 | 사내 GPU 서버 RTX 4090 (24 GB, 두 모델 상시 13.5GB) · 학습은 클라우드 A100 · H100 · 외부 API 없음 |

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 📁 6. 저장소 구조

```
TradePilot/
├─ backend/                FastAPI 서버와 AI 파이프라인
│  ├─ src/                 입력 · 선명도 · VLM 추출 · 검산 · 검색 · 번역 · 생성 · 보관함 · 메일 모듈
│  ├─ prompts/             LLM 번역 프롬프트
│  └─ deploy/              Docker Compose · Dockerfile · Nginx 설정
├─ frontend/               React 화면 (업로드 · 원문 위치 대조 · 거래정보 표 · 해설 · 할 일 · 보관함)
├─ knowledge/              추가 용어 · 대응 규칙 (YAML) — 본 용어집은 members/hbj/rag_data/glossary/
├─ schemas/                추출 JSON 스키마 (공통 · 송장 · 발주서)
├─ data/                   데이터 안내 (실제 데이터는 Git에 올리지 않음)
├─ tools/                  데이터 내려받기 · 정제 · 정답 변환 · 검사 스크립트
├─ tests/                  테스트 코드
├─ docs/                   기획서 · 계획서 · 설계서 · 최종 보고서 (docs/README.md)
├─ members/                팀원별 실험 공간
│  ├─ jongho/            김종호
│  ├─ knlee/             이규남
│  └─ hbj/               한병준
├─ .env.example            환경 변수 예시
└─ README.md
```

- 실험·시도는 `members/<본인>/`에서 자유롭게 하고, 검증된 코드만 `backend/`, `frontend/`로 옮깁니다.
- 데이터셋과 모델 가중치는 용량 때문에 Git에 올리지 않습니다.

### 📥 데이터 받기

| 데이터 | 용량 | 명령 |
| --- | --- | --- |
| 평가셋 (송장 50 + 발주서 50) | 약 34 MB | `python tools/download_data.py` |
| 정제 데이터셋 (영문 5종 전체) | 약 9 GB | `pip install -r tools/dataset_prep/requirements.txt` → `python tools/dataset_prep/prepare_dataset.py` |

대부분의 작업은 평가셋만으로 충분합니다. 자세한 내용은 [`data/README.md`](data/README.md)를 참고하세요.

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 📅 7. 일정과 마일스톤

| 기간 | 단계 | 마일스톤 |
| --- | --- | --- |
| 11.23 ~ 11.27 | 1. 사전 기획 | 현장 문제 정의 · 기획서 v0.2 확정 |
| 11.24 ~ 12.03 | 2. 데이터 · 설계 | 학습 · 평가셋 구축 · **스키마 · UI 설계 동결** |
| 12.02 ~ 12.07 | 3. AI 모델링 | VLM v4 파인튜닝 · A.X 번역 모델 확정 |
| 12.03 ~ 12.11 | 4. 서비스 구축 | 검산 · RAG · 해설 파이프라인 · 웹 연동 |
| 12.07 ~ 12.17 | 5. 검증 · 발표 | TC 13종 검증 · Docker 전환 · 시연 완성 · **12.17 최종 발표** |

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 🏁 8. 성공 기준

| 구분 | 지표 | 목표 | 결과 | 측정 방법 |
| --- | --- | --- | --- | --- |
| 모델 품질 | 핵심 필드 추출 정확도 | 90% 이상 | ✅ **98.4%** | 학습에 쓰지 않은 처음 보는 양식, 정답 JSON과 항목별 비교 |
| 검증 정확도 | 금액 오류 탐지율 | 90% 이상 | ✅ **100%** (52 / 52) | 금액 하나를 틀리게 다시 인쇄한 문서 |
| 업무지원 품질 | 핵심 정보 반영 · 할 일 적절성 | 85% 이상 | ✅ **95.1%** | 팀원 3명이 문서 30건의 해설 · 할 일을 원본과 비교해 채점 |
| 응답 성능 | 전체 처리 시간 | 30초 이내 | ✅ **11.2초** | RTX 4090, 단일 페이지 문서 평균 |

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 📜 9. 데이터·모델 출처와 라이선스

| 구분 | 출처 | 라이선스 · 이용 조건 |
| --- | --- | --- |
| 학습 · 평가 데이터 | AI Hub 상업송장 (스캔 · 양식 5종, 2,604건) | AI Hub 데이터 이용 정책 |
| 학습 · 평가 데이터 | [AyoubChLin/Company-document-dataset-v2](https://huggingface.co/datasets/AyoubChLin/Company-document-dataset-v2) (영문 송장 · 발주서, 26,665건) | Apache-2.0 |
| 학습 · 평가 데이터 | 합성 발주서 (팀 생성기 · 양식 8종, 1,200건), 금액 검산 평가 문서 (102건) | 팀 제작 |
| Vision 모델 | [Qwen/Qwen2.5-VL-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) | Apache-2.0 |
| LLM | [skt/A.X-4.0-Light](https://huggingface.co/skt/A.X-4.0-Light) (SK Telecom) | Apache-2.0 |
| LLM 비교 대상 | [LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct](https://huggingface.co/LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct) | EXAONE AI Model License (비상업) |
| OCR | [RapidOCR](https://github.com/RapidAI/RapidOCR) (PaddleOCR 모델 ONNX 변환) | Apache-2.0 |
| 무역 용어집 | 무역보험공사 · KOTRA · 산업통상부 · 무역위원회 용어집, EU 전자송장 코드, 외교부 국가 · 중진공 통화 코드, 관세청 HS 코드 | 각 기관의 공공데이터 이용 조건 |

> [!NOTE]
> - 개발과 평가에는 공개 데이터셋과 팀이 만든 합성 문서만 사용하며, 실제 기업 문서는 저장소에 포함하지 않습니다.
> - 이 저장소는 AI캠퍼스 교육 과정의 비상업 프로젝트입니다. EXAONE 모델은 LLM 비교 평가에만 사용했고 서비스에는 쓰지 않습니다.

<p align="center"><img src=".github/readme/divider.svg" width="100%" height="6" alt=""></p>

## 🤝 10. 협업 규칙

- **작업 범위**: 각자 `members/<본인>/` 폴더에서 작업한 것만 커밋합니다. `backend/`, `frontend/`, `schemas/` 같은 공통 폴더를 바꿀 때는 팀과 합의한 뒤 반영합니다.
- **서버 사용**: 팀 GPU 서버에서는 `git pull`로 받아 실행만 하고, 커밋·푸시는 각자 PC에서 합니다. 실행 결과(`results/`, `logs/`)는 git에서 제외됩니다.
- **브랜치**: `main`은 항상 실행 가능한 상태로 유지합니다. 각자 PC에서 `git pull --rebase`로 최신 상태를 받은 뒤 `main`에 바로 푸시합니다.
- **커밋 메시지**: `[W-05] PO 프롬프트에 납품처 항목 추가`처럼 WBS ID를, 또는 `[hbj]`처럼 작성자 이름을 앞에 붙입니다.
- **비밀 정보**: 서버 주소, 계정, 토큰은 `.env`에만 두고 커밋하지 않습니다. `.env.example`에 키 이름만 적습니다. Docker 이미지에도 넣지 않습니다.
- **대용량 파일**: 데이터·모델·결과 이미지(100 MB 초과)는 올리지 않습니다.
- **줄바꿈**: 모든 텍스트 파일은 LF로 저장합니다 (`.gitattributes`로 자동 적용).

<img src=".github/readme/footer.svg" width="100%" alt="">

<div align="center"><sub>AI캠퍼스 프로젝트 · Team Eye2Text (김종호 · 이규남 · 한병준) · 2026</sub></div>

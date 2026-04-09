# Architecture Overview

## 1. 시스템 구성

플랫폼은 세 층으로 나뉩니다.

1. 수집/분석 계층
   - FastAPI API
   - arq 워커
   - OpenAI Responses API 오케스트레이터
2. 저장/큐 계층
   - PostgreSQL
   - Redis
   - TimescaleDB extension
3. 사용자 인터페이스 계층
   - Next.js App Router 웹앱

## 2. 일일 파이프라인

1. 공식/뉴스 원문을 `ingested_documents`에 적재
2. 이벤트 분류와 중복 제거 후 `event_clusters` 생성
3. 미국 지수/ETF/직접 관련주/거시자산 반응을 `market_reactions`에 저장
4. 규칙 기반 한국 테마 번역과 종목 랭킹을 `theme_predictions`, `stock_candidates`에 저장
5. 멀티 에이전트가 동일 증거 팩을 읽고 역할별 논지를 생성
6. 최종 판정 결과와 불확실성을 `prediction_runs`, `agent_runs`에 저장
7. 다음 날 실제 한국장 결과와 비교해 `evaluation_runs`, `evaluation_metrics`에 축적

## 3. 설계 원칙

- 수집 원문과 정규화 결과를 분리 저장
- 모델 라우팅과 프롬프트 버전을 중앙 설정으로 관리
- 프롬프트/가중치 승격은 평가 아티팩트 기반 수동 승인
- UI는 확신과 위험 플래그를 동시에 노출
- 점수 계산은 먼저 결정론적으로 수행하고, LLM은 해석과 논증에 집중

## 4. 디렉터리 구조

```text
apps/
  web/
    app/
    components/
    lib/
services/
  api/
    app/
      api/routes/
      core/
      db/
      models/
      repositories/
      schemas/
      services/
      workers/
    tests/
packages/
  contracts/
infra/
  sql/init/
scripts/
docs/
```

## 5. 운영 플로우

- 프리마켓: 전일 미국 이벤트와 반응 요약 확인
- 장중: 시가/15분/종가 메모 기록
- 포스트마켓: 예측 대 실현 비교, 리플레이, 평가 후보 생성


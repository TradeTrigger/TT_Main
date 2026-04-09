# GitHub Work Items

이 문서는 지금까지의 구현/대화 내용을 바탕으로 `TradeTrigger/TT_Main` 저장소에 올릴 이슈와 PR을 기능별, 버전별로 나눈 초안이다. 실제 GitHub 앱 권한이 현재 저장소에 연결되어 있지 않아 자동 생성은 못 했고, 아래 본문을 그대로 복붙해서 사용하면 된다.

## 버전 로드맵

| 버전 | 목표 | 상태 |
| --- | --- | --- |
| v0.1.0 | 모노레포 스캐폴딩, 로컬 실행, 기본 스키마, 문서화 | 초안 완료 |
| v0.2.0 | 수집 파이프라인, 이벤트 정규화, 미국 반응 엔진 | 초안 완료 |
| v0.3.0 | 한국 테마 번역, 주도주/2등주 예측, 대시보드 | 초안 완료 |
| v0.4.0 | 작업 실행 UX, 중복 제거, 파이프라인 안정화, UI 정리 | 초안 완료 |
| v0.5.0 | 과거 7거래일 리플레이, 실제 한국장 반응 비교, 평가 보강 | 초안 완료 |
| v0.6.0 | 운영 배포 패키징, 스케줄링, 관측성, 클라우드 배포 문서 | 예정 |

## Issue Drafts

### Issue 1

**Title**
`[v0.1.0] 모노레포 스캐폴딩 및 로컬 실행 기반 구축`

**Labels**
`type:feature`, `area:platform`, `version:v0.1.0`

**Body**

```md
## 배경
개인용 이벤트 기반 한미 증시 리서치 플랫폼의 초기 구조를 세팅한다. 웹, API, 워커, DB, 캐시를 분리하고 로컬에서 일관되게 재현 가능한 실행 환경이 필요하다.

## 범위
- Next.js App Router + TypeScript + Tailwind 웹앱 구성
- FastAPI + SQLAlchemy + arq 워커 서비스 구성
- PostgreSQL / Redis / Docker Compose 로컬 개발 환경 구성
- 공용 contracts 패키지 구성
- README, 아키텍처 문서, 환경변수 예시, AGENTS.md 작성

## 완료 조건
- `npx pnpm dev`로 웹/API가 함께 실행된다
- 워커를 별도 프로세스로 실행할 수 있다
- `.env.example` 기준으로 로컬 실행이 가능하다
- 핵심 아키텍처/DB/API 문서가 저장소에 포함된다

## 비고
- 브로커 연동, 실주문, 소셜 기능은 제외한다
```

### Issue 2

**Title**
`[v0.2.0] 미국 공식/시장 데이터 수집 및 이벤트 정규화 엔진 구현`

**Labels**
`type:feature`, `area:ingestion`, `area:event-engine`, `version:v0.2.0`

**Body**

```md
## 배경
미국 뉴스/정책/공시/시장 데이터를 수집하고, 이를 중복 제거 가능한 정규 이벤트로 바꿔야 다음 단계 분석이 가능하다.

## 범위
- 공식 소스/시장 뉴스 커넥터 구현
- 소스 메타데이터, fetch/publication timestamp, raw/parsed content 저장
- deduplication key / reliability score / cluster id 저장 구조 구현
- 이벤트 카테고리 분류
- duplicate detection / clustering / novelty/directness/surprise/persistence scoring 구현

## 완료 조건
- 최소 1회 수집 작업이 DB에 원문과 파싱 결과를 저장한다
- 동일 문서 재수집 시 dedupe가 동작한다
- 이벤트 클러스터가 생성되고 점수 필드가 채워진다
- 핵심 분류/스코어링 로직에 테스트가 있다

## 비고
- 모델은 보조 수단이고, 파싱/분류/스코어링은 우선 deterministic 하게 처리한다
```

### Issue 3

**Title**
`[v0.2.0] 미국 시장 반응 엔진 및 교차자산 확인 로직 추가`

**Labels**
`type:feature`, `area:market-reaction`, `version:v0.2.0`

**Body**

```md
## 배경
단순 뉴스 수집만으로는 다음날 한국장에 연결할 수 없다. 이벤트 이후 미국 시장이 실제로 어떻게 반응했는지 확인하는 단계가 필요하다.

## 범위
- 주요 지수, 섹터 ETF, 직접 수혜/피해 종목 반응 계산
- intraday / after-hours 구분
- reaction window metric 계산
- DXY, 금리, 원자재, BTC 등 교차자산 확인 로직 추가
- yfinance 기반 반응 계산 방어 로직 추가

## 완료 조건
- 이벤트 단위로 market reaction row가 저장된다
- confirmation score가 계산된다
- MultiIndex/Series 반환 같은 공급자 예외 케이스를 방어한다
- 반응 계산 테스트가 포함된다

## 비고
- 데이터 소스는 향후 Polygon/기관급 공급자로 교체 가능하도록 구조를 유지한다
```

### Issue 4

**Title**
`[v0.3.0] 미국 이벤트를 한국 테마/주도주 후보로 번역하는 엔진 구현`

**Labels**
`type:feature`, `area:korea-translation`, `version:v0.3.0`

**Body**

```md
## 배경
검증된 미국 이벤트를 다음 한국장 테마와 종목 후보로 연결하는 번역 계층이 핵심 제품 가치다.

## 범위
- explicit theme mapping rule 적용
- historical analog retrieval 기반 보강
- theme fit / tradability / gap-fade / priced-in risk 점수화
- leader / second-tier candidate 추출
- invalidation condition 저장
- 동일 테마/종목 중복 제거 로직 구현

## 완료 조건
- 예측 결과에 한국 테마, 주도주, 2등주, 무효화 조건이 저장된다
- 동일 테마/종목이 반복 저장되지 않는다
- 최신 prediction run 기준으로 화면이 정리된다
- 번역/중복 제거 테스트가 있다
```

### Issue 5

**Title**
`[v0.3.0] 대시보드·이벤트 탐색기·한국 테마 보드 기본 UI 구축`

**Labels**
`type:feature`, `area:web`, `area:dashboard`, `version:v0.3.0`

**Body**

```md
## 배경
실제 개인 사용 환경을 위해 장전/장후에 빠르게 훑어볼 수 있는 UI가 필요하다.

## 범위
- Dashboard 페이지
- Event Explorer 페이지
- Korea Theme Board 페이지
- 불확실성, confidence, risk flag 노출
- 테마/종목 rationale과 invalidation condition 노출
- 한국어 중심의 compact typography 정리

## 완료 조건
- 세 페이지가 API와 연결된다
- 데이터 없을 때와 데이터 있을 때 상태가 모두 정리된다
- UI가 불확실성을 숨기지 않는다
- 주요 카드/배지/버튼 스타일이 공통 컴포넌트로 정리된다
```

### Issue 6

**Title**
`[v0.4.0] 수집 후 분석 실행 버튼, 작업 상태 표시, 최근 실행 결과 UI 추가`

**Labels**
`type:feature`, `area:ops`, `area:web`, `version:v0.4.0`

**Body**

```md
## 배경
개인 도구라도 매번 터미널에서 수집/분석 작업을 수동 호출하면 사용성이 떨어진다. UI에서 파이프라인을 제어하고 최근 실행 결과를 확인할 수 있어야 한다.

## 범위
- ingest / analyze / refresh API 추가
- run_full_pipeline_job 구현
- job_runs 저장 구조 추가
- 작업 중 상태, 최근 실행 결과, 자동 새로고침 UI 추가
- 최근 실행 결과는 최대 2개만 표시하도록 제한

## 완료 조건
- 웹에서 버튼 클릭으로 파이프라인 실행이 가능하다
- 작업 상태가 queued/running/completed/failed 로 기록된다
- 최근 실행 결과가 과도하게 쌓이지 않고 compact 하게 보인다
- 워커 실행 전제와 실패 메시지가 분명하게 드러난다
```

### Issue 7

**Title**
`[v0.4.0] 파이프라인 신뢰성 보강 및 외부 소스 실패 격리`

**Labels**
`type:bug`, `type:hardening`, `area:ingestion`, `version:v0.4.0`

**Body**

```md
## 배경
외부 소스 URL 변경이나 공급자 응답 형태 변화로 전체 파이프라인이 깨지면 실사용성이 떨어진다.

## 범위
- Treasury 소스 404 대응
- 단일 소스 실패 시 전체 파이프라인이 중단되지 않도록 격리
- yfinance 반환 형태 방어
- 안정적인 dedupe key 보강
- 회귀 테스트 추가

## 완료 조건
- 특정 소스 실패가 전체 작업 실패로 곧바로 이어지지 않는다
- `수집 후 분석 실행` 경로가 반복 실행돼도 치명 오류 없이 완료된다
- 관련 회귀 테스트가 추가된다
```

### Issue 8

**Title**
`[v0.5.0] 최근 7거래일 리플레이 및 실제 한국장 반응 비교 페이지 구현`

**Labels**
`type:feature`, `area:replay`, `area:evaluation`, `version:v0.5.0`

**Body**

```md
## 배경
현재 추론 과정이 과거 구간에서 실제로 어떤 결과를 냈는지 검증할 수 있어야 신뢰할 수 있다.

## 범위
- 최근 7거래일 리플레이 생성
- 각 날짜 장전 시점 이전 정보만 사용하도록 time cutoff 적용
- 미국 뉴스/시장 반응을 같은 로직으로 재분석
- 실제 한국 주도주/2등주 시가 갭, 종가 수익률, 장중 움직임 계산
- hit day, 평균 leader 수익률 등 집계 표시
- 리플레이 전용 응답 스키마/API/페이지 구현

## 완료 조건
- 더미 데이터가 아닌 실제 기사/시장 데이터 기반으로 7일치가 채워진다
- look-ahead bias가 없다
- 리플레이 화면에서 evidence source/link 와 실제 반응을 같이 볼 수 있다
- 관련 테스트가 포함된다
```

### Issue 9

**Title**
`[v0.5.0] 평가 센터와 프롬프트/모델 변경 게이팅 규칙 보강`

**Labels**
`type:feature`, `area:eval`, `area:llm`, `version:v0.5.0`

**Body**

```md
## 배경
프롬프트/모델/라우팅은 자동으로 바뀌면 안 되고, 롤링 OOS 검증을 통과한 뒤 수동 승인되어야 한다.

## 범위
- prediction artifact 저장 필드 점검
- prompt version / model role-version / evidence hash 저장 강화
- eval 결과와 promoted configuration 분리 저장
- rolling out-of-sample 비교 뷰 설계
- false positive / confusion by regime 분석 보강

## 완료 조건
- 예측 산출물에 감사 추적 필드가 모두 들어간다
- production prompt self-modification이 불가능하다
- 승인 전 검증 규칙이 문서와 UI에 드러난다
```

### Issue 10

**Title**
`[v0.6.0] AWS/OCI 배포 패키지 및 운영 문서 작성`

**Labels**
`type:feature`, `area:deploy`, `version:v0.6.0`

**Body**

```md
## 배경
개인용 실서비스로 사용하려면 로컬 개발 환경을 넘어 클라우드 배포 구조와 운영 문서가 필요하다.

## 범위
- production env example 분리
- web/api/worker 컨테이너 분리 실행 전략 문서화
- AWS ECS/Fargate + RDS + ElastiCache + ALB 배포 문서
- OCI Compute/Container 기반 배포 문서
- 스케줄러, 로깅, 시크릿, 헬스체크 전략 정리

## 완료 조건
- 최소 1개 클라우드 타깃에 대해 재현 가능한 배포 절차가 있다
- worker와 scheduler 운영 방식이 문서화된다
- production 환경 변수와 시크릿 관리 정책이 포함된다
```

## Pull Request Drafts

### PR 1

**Title**
`feat: bootstrap finance-helper monorepo and local runtime`

**Branch**
`codex/v0.1-bootstrap-platform`

**Body**

```md
## 요약
- Next.js 웹, FastAPI API, arq 워커 기반의 모노레포를 초기 구성했습니다
- PostgreSQL/Redis/Docker Compose 기반 로컬 개발 환경을 추가했습니다
- README, 아키텍처, DB/API, 평가 문서와 AGENTS.md를 작성했습니다

## 포함 이슈
- Closes #1

## 주요 변경
- monorepo 구조 생성
- web/api/contracts 패키지 추가
- Docker Compose 및 환경변수 예시 추가
- 초기 문서 및 실행 가이드 작성

## 검증
- [ ] 로컬 개발 서버 실행 확인
- [ ] 시드 실행 확인
- [ ] 문서 링크 검토
```

### PR 2

**Title**
`feat: add us ingestion pipeline, event clustering, and market reaction engine`

**Branch**
`codex/v0.2-ingestion-reaction`

**Body**

```md
## 요약
- 미국 공식/시장 데이터 수집 커넥터와 이벤트 정규화 엔진을 추가했습니다
- 미국 시장 반응 엔진과 교차자산 확인 로직을 추가했습니다
- scoring 및 reaction 회귀 테스트를 보강했습니다

## 포함 이슈
- Closes #2
- Closes #3

## 주요 변경
- ingestion connectors 추가 및 소스 메타데이터 저장
- event clustering / novelty / directness / surprise / persistence scoring 구현
- 지수/섹터 ETF/종목/교차자산 반응 계산 추가
- yfinance 예외 케이스 방어 로직 추가

## 검증
- [ ] pytest 통과
- [ ] 수집 작업 후 이벤트/반응 데이터 생성 확인
```

### PR 3

**Title**
`feat: translate validated us events into korea themes and leader candidates`

**Branch**
`codex/v0.3-korea-theme-board`

**Body**

```md
## 요약
- 미국 이벤트를 한국 테마/주도주/2등주 후보로 번역하는 엔진을 추가했습니다
- Dashboard, Event Explorer, Korea Theme Board를 연결했습니다
- 불확실성, 리스크 플래그, invalidation condition을 UI에 반영했습니다

## 포함 이슈
- Closes #4
- Closes #5

## 주요 변경
- KoreaTranslationEngine 및 theme merge/dedupe 로직 추가
- prediction runs / theme predictions / stock candidates 저장
- dashboard/theme board API 및 화면 연결

## 검증
- [ ] theme dedupe 테스트 통과
- [ ] 대시보드에서 최신 예측 결과 확인
```

### PR 4

**Title**
`feat: add pipeline controls, job status panels, and reliability hardening`

**Branch**
`codex/v0.4-pipeline-ops-hardening`

**Body**

```md
## 요약
- 웹에서 수집 후 분석 실행을 제어할 수 있는 버튼과 최근 실행 결과 패널을 추가했습니다
- 외부 소스 실패 격리, dedupe 안정화, 파이프라인 회귀 버그를 수정했습니다
- UI를 더 compact 하고 일관된 rounded style로 정리했습니다

## 포함 이슈
- Closes #6
- Closes #7

## 주요 변경
- refresh job / job_runs / recent jobs API 추가
- 최근 실행 결과 2개 제한
- Treasury 404 대응 및 source failure 격리
- Series/float 변환 오류 방어 및 회귀 테스트 추가
- 버튼/배지/패널 라운딩 일관화

## 검증
- [ ] 수집 후 분석 실행 완료 확인
- [ ] 최근 실행 결과 UI 확인
- [ ] pytest 및 tsc 통과
```

### PR 5

**Title**
`feat: add weekly replay with real us evidence and korea market outcomes`

**Branch**
`codex/v0.5-weekly-replay`

**Body**

```md
## 요약
- 최근 7거래일을 동일 추론 로직으로 재분석하는 weekly replay를 추가했습니다
- 실제 미국 기사 근거와 실제 한국장 반응을 함께 비교할 수 있게 했습니다
- look-ahead bias 방지용 cutoff와 관련 테스트를 보강했습니다

## 포함 이슈
- Closes #8
- Closes #9

## 주요 변경
- weekly replay service / API / frontend page 추가
- Reuters/CNBC/MarketWatch 기반 evidence source 표시
- 한국 종목/지수 실제 움직임 계산
- aggregate metrics 및 리플레이 UI 추가
- scoring false positive 감소

## 검증
- [ ] pytest 통과
- [ ] replay API 응답에 최근 7거래일 데이터 확인
- [ ] 리플레이 페이지에서 실제 근거 링크/종목 반응 확인
```

### PR 6

**Title**
`docs: add production deployment plans for aws and oci`

**Branch**
`codex/v0.6-deployment-docs`

**Body**

```md
## 요약
- AWS와 OCI 대상 운영 배포 구조와 절차를 문서화했습니다
- web/api/worker 분리 배포, DB/Redis 관리형 서비스, 스케줄링/시크릿/로깅 전략을 정리했습니다

## 포함 이슈
- Closes #10

## 주요 변경
- production env example 추가
- AWS ECS/Fargate 배포 문서 추가
- OCI Compute 또는 Container 기반 배포 문서 추가
- 운영 체크리스트와 리스크 노트 정리

## 검증
- [ ] 환경변수/헬스체크/스케줄링 문서 검토
- [ ] 대상 클라우드 기준 재현 가능성 점검
```

## 권장 업로드 순서

1. Issue 1, 2, 3 생성
2. PR 1, PR 2 업로드
3. Issue 4, 5, 6, 7 생성
4. PR 3, PR 4 업로드
5. Issue 8, 9 생성
6. PR 5 업로드
7. Issue 10 생성
8. PR 6 업로드

## 메모

- 현재 로컬 작업은 아직 큰 단일 변경 세트에 가깝다.
- 실제 Git 히스토리를 깔끔하게 맞추려면 위 PR 단위에 맞게 커밋/브랜치를 다시 나누는 편이 좋다.
- 이슈 번호는 실제 생성 순서에 따라 본문의 `Closes #...`를 맞춰서 바꾸면 된다.

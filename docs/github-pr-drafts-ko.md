# GitHub PR Drafts

실제 이슈는 생성 완료되었다. 현재 저장소 작업은 하나의 큰 변경 세트로 누적되어 있으므로, 실제 PR은 아래 분리안대로 브랜치/커밋을 나눈 뒤 생성하는 것을 권장한다.

## 생성된 Issue

- #1 [v0.1.0] 개인용 한미 이벤트 리서치 플랫폼 모노레포 스캐폴딩 구축
- #2 [v0.2.0] 미국 공식 소스 수집, 이벤트 정규화, 시장 반응 엔진 구현
- #3 [v0.3.0] 한국 테마 번역, 주도주/2등주 랭킹, 대시보드 기본 UI 연결
- #4 [v0.4.0] DESIGN.md 기반 전체 UI 리디자인과 공통 스타일 시스템 정리
- #5 [v0.4.0] 웹 버튼 기반 파이프라인 실행, 작업 상태 표시, 자동 새로고침 추가
- #6 [v0.4.1] 수집/분석 파이프라인 런타임 오류 복구와 안정성 하드닝
- #7 [v0.4.2] 한국장 예상 테마와 종목 후보 중복 제거 로직 개선
- #8 [v0.5.0] 최근 7거래일 리플레이와 실제 한국장 반응 비교 페이지 구현
- #9 [v0.5.1] 예측 아티팩트 감사 추적과 프롬프트/모델 게이팅 평가 보강
- #10 [v0.6.0] 로컬 실행 단순화와 AWS·OCI 배포 준비 문서 정리

## PR 1

**Title**
`feat: bootstrap finance-helper monorepo and core platform docs`

**Branch**
`codex/v0.1-bootstrap-platform`

**Closes**
- `Closes #1`

**Body**

```md
## 요약
- 개인용 한미 이벤트 리서치 플랫폼의 모노레포 기본 구조를 추가했습니다.
- Next.js 웹, FastAPI API, 공용 contracts, Docker Compose, seed script, 기본 문서를 정리했습니다.

## 포함 내용
- 루트 workspace / package manager 설정
- `apps/web`, `services/api`, `packages/contracts` 초기 구조
- `.env.example`, `docker-compose.yml`, README, AGENTS.md, docs 추가

## 검증
- [ ] 로컬 의존성 설치
- [ ] 웹/API 기동 확인
- [ ] 참조 데이터 시드 확인

## 관련 이슈
- Closes #1
```

## PR 2

**Title**
`feat: add us ingestion pipeline, event scoring, and market reaction engine`

**Branch**
`codex/v0.2-ingestion-reaction`

**Closes**
- `Closes #2`

**Body**

```md
## 요약
- 미국 공식/시장 데이터 수집 파이프라인을 추가했습니다.
- 이벤트 정규화, 클러스터링, 점수화, 미국 시장 반응 엔진을 구현했습니다.

## 포함 내용
- source connector 및 raw/parsed document 저장
- event categorization / clustering / scoring
- market confirmation, cross-asset reaction 계산
- reaction engine 회귀 테스트 추가

## 검증
- [ ] 수집 작업 실행 후 문서/이벤트 생성 확인
- [ ] 시장 반응 row 생성 확인
- [ ] pytest 통과

## 관련 이슈
- Closes #2
```

## PR 3

**Title**
`feat: add korea translation workflow and unified dashboard experience`

**Branch**
`codex/v0.3-korea-dashboard`

**Closes**
- `Closes #3`
- `Closes #4`

**Body**

```md
## 요약
- 검증된 미국 이벤트를 한국 테마/주도주/2등주 후보로 번역하는 엔진을 추가했습니다.
- Dashboard, Event Explorer, Theme Board를 연결하고 DESIGN.md 기반 디자인 시스템을 통일했습니다.

## 포함 내용
- korea translation engine
- prediction run / theme prediction / stock candidate 저장
- invalidation condition, uncertainty, risk flag 노출
- 전체 페이지 공통 rounded style / typography 정리

## 검증
- [ ] 대시보드/이벤트 탐색기/테마 보드 렌더링 확인
- [ ] theme translation 결과 확인
- [ ] 타입체크 통과

## 관련 이슈
- Closes #3
- Closes #4
```

## PR 4

**Title**
`feat: add pipeline controls and harden runtime reliability`

**Branch**
`codex/v0.4-pipeline-ops`

**Closes**
- `Closes #5`
- `Closes #6`
- `Closes #7`
- `Closes #10`

**Body**

```md
## 요약
- 웹에서 수집/분석을 실행하는 버튼과 작업 상태 UI를 추가했습니다.
- 최근 실행 결과, 자동 새로고침, 최근 2건 제한을 추가했습니다.
- Treasury 404, yfinance Series 오류, 중복 테마/종목 문제를 해결했습니다.
- `pnpm dev`, `pnpm app:all` 실행 전략과 로컬 실행 문서를 정리했습니다.

## 포함 내용
- job control API / UI
- job_runs 저장 구조와 recent jobs 조회
- source failure 격리와 reaction engine 방어 로직
- theme/stock dedupe
- one-terminal 실행 스크립트

## 검증
- [ ] `수집 후 분석 실행` 완료 확인
- [ ] 최근 실행 결과 UI 확인
- [ ] pytest / tsc 통과
- [ ] `pnpm app:all` 실행 확인

## 관련 이슈
- Closes #5
- Closes #6
- Closes #7
- Closes #10
```

## PR 5

**Title**
`feat: add weekly replay, real evidence backfill, and evaluation audit trail`

**Branch**
`codex/v0.5-replay-eval`

**Closes**
- `Closes #8`
- `Closes #9`

**Body**

```md
## 요약
- 최근 7거래일을 현재 추론 로직으로 재분석하는 weekly replay를 추가했습니다.
- 실제 미국 기사 근거와 실제 익일 한국장 반응을 같은 화면에서 비교할 수 있게 했습니다.
- 예측 아티팩트와 평가 게이팅 규칙을 보강했습니다.

## 포함 내용
- weekly replay service / API / UI
- 실제 기사 source/link 표시
- 한국 종목/지수 반응 계산
- prediction artifact 저장 필드와 평가 규칙 보강

## 검증
- [ ] replay API 응답 확인
- [ ] 최근 7거래일 리플레이 화면 확인
- [ ] pytest 통과

## 관련 이슈
- Closes #8
- Closes #9
```

## 실제 PR 생성 전 체크

1. 변경 파일을 위 PR 범위에 맞춰 브랜치별로 나눈다.
2. `.codex-*.log`, 로컬 임시 파일, `.env` 등은 제외한다.
3. 각 브랜치에서 관련 없는 파일 변경은 빼고 커밋한다.
4. 그다음 `gh pr create --draft`로 올린다.

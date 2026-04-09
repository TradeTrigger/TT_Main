# GitHub Issue & PR Plan

이 문서는 지금까지 사용자가 내린 주요 명령과 그에 따른 구현 흐름을 기능별, 버전별로 나눈 GitHub 작업 계획이다.

## 명령 기준 분해

1. `Please create a web project ... Start implementing the project files.`
2. `Project rules ...`
3. `Please design the project using DESIGN.md file.`
4. `로컬에서 돌려볼라 하는데 명령어 뭐 입력해야돼`
5. `그럼 버튼을 누르면 ... 작업이 실행되도록 수정해줄 수 있을까?`
6. `작업 중 표시 / 최근 실행 결과 / 자동 새로고침`
7. `수집 후 분석 실행` 오류 수정들
8. `내일 한국장 예상 테마와 주도주 / 2등주 후보가 계속 중복`
9. `과거 7일치 한국 증시 분석 ... 실제로 돌려서 채워넣어줘`
10. `npx pnpm dev는 웹+API / npx pnpm app:all은 웹+API+워커`
11. `AWS나 Oracle Cloud에 올리고 싶다`

## 실제 생성할 Issue 목록

### Issue A
- 버전: `v0.1.0`
- 제목: `[v0.1.0] 개인용 한미 이벤트 리서치 플랫폼 모노레포 스캐폴딩 구축`
- 기준 명령:
  - `Please create a web project ...`
  - `Project rules ...`

### Issue B
- 버전: `v0.2.0`
- 제목: `[v0.2.0] 미국 공식 소스 수집, 이벤트 정규화, 시장 반응 엔진 구현`
- 기준 명령:
  - `Please create a web project ...`

### Issue C
- 버전: `v0.3.0`
- 제목: `[v0.3.0] 한국 테마 번역, 주도주/2등주 랭킹, 대시보드 기본 UI 연결`
- 기준 명령:
  - `Please create a web project ...`

### Issue D
- 버전: `v0.4.0`
- 제목: `[v0.4.0] DESIGN.md 기반 전체 UI 리디자인과 공통 스타일 시스템 정리`
- 기준 명령:
  - `Please design the project using DESIGN.md file.`
  - `변경된 DESIGN.md로 재 디자인해줘`
  - `전체 페이지 전부 동일하게 다듬어줘`

### Issue E
- 버전: `v0.4.0`
- 제목: `[v0.4.0] 웹 버튼 기반 파이프라인 실행, 작업 상태 표시, 자동 새로고침 추가`
- 기준 명령:
  - `그럼 버튼을 누르면 ...`
  - `작업 중 표시 ...`
  - `최근 실행 결과 ... 최대 최근 두 개`

### Issue F
- 버전: `v0.4.1`
- 제목: `[v0.4.1] 수집/분석 파이프라인 런타임 오류 복구와 안정성 하드닝`
- 기준 명령:
  - Treasury 404 오류
  - `float() argument must be a string or a real number, not 'Series'`
  - 버튼/작업 상태 관련 반복 검증

### Issue G
- 버전: `v0.4.2`
- 제목: `[v0.4.2] 한국장 예상 테마와 종목 후보 중복 제거 로직 개선`
- 기준 명령:
  - `내일 한국장 예상 테마와 주도주 / 2등주 후보가 계속 중복`

### Issue H
- 버전: `v0.5.0`
- 제목: `[v0.5.0] 최근 7거래일 리플레이와 실제 한국장 반응 비교 페이지 구현`
- 기준 명령:
  - `현재 추론 과정을 통한 ... 일주일치의 과거 자료`
  - `의미 없는 더미 데이터가 아니라 ... 실제로 돌려서 채워넣어줘`

### Issue I
- 버전: `v0.5.1`
- 제목: `[v0.5.1] 예측 아티팩트 감사 추적과 프롬프트/모델 게이팅 평가 보강`
- 기준 명령:
  - `Project rules ...`
  - 리플레이/평가 관련 후속 요구

### Issue J
- 버전: `v0.6.0`
- 제목: `[v0.6.0] 로컬 실행 단순화와 클라우드 배포 준비 문서 정리`
- 기준 명령:
  - `로컬에서 돌려볼라 하는데 명령어 뭐 입력해야돼`
  - `지금 명령어 입력하는게 너무 귀찮은데`
  - `AWS나 Oracle ...`

## PR 초안 분리안

### PR 1
- 제목: `feat: bootstrap monorepo and core platform contracts`
- 브랜치: `codex/v0.1-bootstrap-platform`
- 닫는 이슈: `A`

### PR 2
- 제목: `feat: add us ingestion pipeline and reaction engine`
- 브랜치: `codex/v0.2-ingestion-reaction`
- 닫는 이슈: `B`

### PR 3
- 제목: `feat: add korea translation engine and dashboard experience`
- 브랜치: `codex/v0.3-korea-dashboard`
- 닫는 이슈: `C`, `D`

### PR 4
- 제목: `feat: add job controls and harden pipeline reliability`
- 브랜치: `codex/v0.4-pipeline-ops`
- 닫는 이슈: `E`, `F`, `G`, `J`

### PR 5
- 제목: `feat: add weekly replay and evaluation audit trail`
- 브랜치: `codex/v0.5-replay-eval`
- 닫는 이슈: `H`, `I`

## 메모

- 현재 작업물은 하나의 큰 변경 세트로 누적되어 있어, 실제 PR 생성 전에는 브랜치 분리와 커밋 재구성이 필요하다.
- 따라서 이슈는 지금 바로 GitHub에 생성하고, PR은 위 분리안을 기준으로 후속 정리하는 편이 가장 안전하다.

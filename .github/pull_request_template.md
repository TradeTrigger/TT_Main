## 요약
- 

## 관련 이슈
- Closes #

## 변경 범위
- 

## 설계/제품 규칙 체크
- [ ] look-ahead bias를 추가하지 않았다
- [ ] production prompt self-modification을 추가하지 않았다
- [ ] 모델 라우팅은 role 기준으로 configurable 하다
- [ ] deterministic parsing/scoring 우선 원칙을 유지했다
- [ ] LLM 호출은 explicit schema / structured output 기준을 따른다
- [ ] prediction artifact 저장 필드가 필요한 경우 함께 반영되었다
- [ ] UI가 uncertainty와 invalidation condition을 숨기지 않는다

## 검증
- [ ] `pytest services/api/tests -q`
- [ ] `npx pnpm --filter @finance-helper/web exec tsc --noEmit`
- [ ] 로컬에서 핵심 플로우를 직접 확인했다

## 리스크 / 후속 작업
- 

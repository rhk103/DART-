# probe — admin-reports-api 「원문 대조 추출값 정정은…」 400 응답 본문 실측

- 목적: DB54 admin-reports-api.test.mjs 3번 시험이 R4-G에서 HTTP 400을 돌려준 원인 문구를 확인.
- 방법: `test/admin-reports-api.test.mjs` 사본에서 `assert.equal(response.status, 200);` 앞에 `console.log('PROBE_STATUS', response.status, 'BODY', await response.clone().text());` 한 줄을 넣어
  임시 파일 `test/zz-r4g-probe-admin-reports.test.mjs`로 저장 → `python3 scripts/r4g_pg.py batch --tag probe-admin-reports --files test/zz-r4g-probe-admin-reports.test.mjs --budget 100` 로 1회 실행(실 PG18.7·test-db-shim) → 즉시 삭제.
- 결과: `results/probe-admin-reports/response-body.txt`
  `PROBE_STATUS 400 BODY {"error":"업무 신원 기반 배열 병합 불가(AMBIGUOUS_EXISTING_ITEM): 세력지도 사본(dart_power_map_disclosures): recipientDetails: 편집 기준선에 없던 항목(name:테스트인수인)이 저장 원본에 이미 있어 신규 항목인지 변경인지 확정할 수 없습니다","amountStatusIssues":[]}`
- 시험 파일·제품 코드·dist 는 변경하지 않았다(사본은 삭제, 지문은 삭제 후 재계산).

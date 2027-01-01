# D-03 Track D DELTA2 외부 독립 재감사 요청

- 대상: `v8.61-TRACK-D-DELTA1-INDEPENDENT-REAUDIT` 지적 BLOCKER 2건(`EXT-DD1-B01`, `EXT-DD1-B02`) + MAJOR 4건(`EXT-DD1-M01`~`M04`) + §10 DB 소유권 가드(`EXT-DD1-S01`) + §2.2 SHA-256 오기 정정 + §12 `TD-20` 계보 확인.
- 기준 커밋: DELTA1 게시 `96a37645…`의 후속 신규 폴더 `d03-track-d-delta2-20270101/`.
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (원본 `/workspace/dart` 무수정).
- 기준 통합 패치 `01-INTEGRATED-PATCH.diff` SHA-256: `eed69e5704235acc21a9e0ab75cc202fdc2dc4a62acb770d1c740be30a2e2bf9` (64자, 실바이트 확인).
- 경계: 운영 반영·배포 0, 텔레그램 실발송 0, 운영 DB 무접촉, `approval_issued:false`, `operationalCutoverReady:false`, `d03_only:true`, `iaas_mixed:false`. `R17-G`·`Option A`·`P2-R18`·`FV-03` 미재개.

표준 문구: "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

## 검토 요청 초점
1. `EXT-DD1-B01` — NULL 잔액 후보 보존, 미확정·부분합·전부 미확정·실제 0·조회 불가의 의미 분리, 로더/원장요약/오버행/공개·관리자 API 동일 판정, 842개사 합계 영향 설명(`04`, `05`).
2. `EXT-DD1-B02` — 누락 청크 복구의 logicalKey 필수화 및 조회 실패 fail-closed, 부정시험 증거(`10`).
3. `EXT-DD1-M01` — 21그룹 근거 기반 17/4 분류, 금액 차이만으로 별개 의무 확정 금지, 미확정 보류(`07`).
4. `EXT-DD1-M02` — SQL↔JS 효력일 계약(컬럼→rcept_dt, detail 판독 제거) 및 1,150건·경계 반례(`06`).
5. `EXT-DD1-M03` — 실제 재기동·정책 부재·전송자 제한 모드·관리자 미리보기·자동 원장 연결(`09`).
6. `EXT-DD1-M04` — 운영 기본 스키마 유지 롤백과 DRAFT 복원 SQL 내부 강제 계약(`11`).
7. `EXT-DD1-S01` — 실행별 폐기용 DB, 충돌 거부, 실행 소유 DB 단위 폐기(`scripts/db-target-guard.mjs`).
8. `TD-20` — R17-G 113파일 계보·교집합 6파일·빌드 지문을 `13-TD20-PROVENANCE.json`에 기록. **R17-G 결합 통합은 수행하지 않았으며 PARTIAL로 표기**했다. 실가동 전환 전 결합 후보 필요 여부에 대한 판단을 요청한다.

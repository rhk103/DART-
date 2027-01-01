# 03 — MR-01~07 보완 자료 증거 (경로·해시·비교표)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **R1 부록 증거 목록** — HK·Astra 검토용, 승인 기록 아님 |
| 회신 대상 | Pilot-020 Round 1 `MR-01~07` (`reply-raw.txt` §18.1 추가 자료 요청) |
| 패키지 루트 | `/workspace/downloads/iaas-c1-remediation-design-r1-20261231/` |
| 상태 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · 외부 변경 0회 |

> 모든 해시는 2026-12-31 로컬 바이트 기준 읽기 전용 재산출값이다. `SHA256SUMS.txt`가 이 패키지의 모든 파일(자기 제외)을 검증한다.

---

## MR-01 — Pilot-020 게시 8파일 원본 바이트 보존 단일 묶음

- **파일**: `iaas-c1-remediation-pilot-020-all8.zip` — **85,121 B**, sha256 `4741faf7a9e5aa6274981978c2698047065fe64227714bb8612bae64c237cfca`
- **대상**: Pilot-020 게시 8파일(`published_payload/`)을 바이트 동일하게 zip 1개로 묶음. zip 내부 8개 멤버 해시가 게시 원본 8/8과 일치함을 생성 시 검증.
- **해시 대조표**:

| 멤버 | 바이트 | SHA-256 | 게시 매니페스트/체크섬 대조 |
|---|---:|---|---|
| `00-CASE-MANIFEST.json` | 15,907 | `117e7518601fba9590470b306ab297ffaf723ddea0db0e0eda5aa2b9bd2df3f5` | 일치(Astra §2.2·§2.3과 동일) |
| `01-REVIEW-REQUEST.md` | 67,130 | `0c7d25ed5494c6c796d5f45e71df0031aa25aff1495f57d1fb2c751b3e37792c` | 일치 |
| `SHA256SUMS.txt` | 736 | `04d2cb898ce907ad133dc1af95d7c71d0d2cfc36ef83b8fcaf0c42e8ef40f8c0` | 상위 체크섬(자기 제외 7항목) |
| `c1-remediation-design/00-C1-ASSESSMENT-AND-DESIGN.md` | 48,388 | `6d1d92db4d4592fead0be89e6b300b1a3fc4fae057578a44998593b28675ba93` | 일치 |
| `c1-remediation-design/01-PRE-A-28-CHECKLIST.json` | 63,065 | `2d6ede1eaa787d83d17ba5ebb5347db677096136c629f58def7225868f29b0e9` | 일치 |
| `c1-remediation-design/01-PRE-A-28-CHECKLIST.md` | 52,178 | `0ecade0a9311179d63251868790427e9cd424c60e764a3efb17104043fc7ec72` | 일치 |
| `c1-remediation-design/02-HK-DECISION-GATE.md` | 17,823 | `ade25c342501076a0abcc6da239b9511e370b5b929351d229861a76028520b39` | 일치 |
| `c1-remediation-design/SHA256SUMS.txt` | 370 | `de144674831e72b4f53605ca6e454a79c20ada1eae72589f083b0358c4fe3bce` | 일치 |

- 합계: 8파일 265,597 B. 게시 커밋 `d402459c994001bef6f7fd87c78e717514488c43`. 이 묶음은 원본을 수정·재생성하지 않았으며, 로컬 `published_payload`와 바이트 동일이다.
- 참고: 로컬 published_payload 8파일을 직접 읽어 해시를 재산출했다(읽기 전용). GitHub 재접속은 하지 않았다.

## MR-02 — R1 설계 4문서·수정 차이표·체크섬

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-C1-R1-DESIGN-REMEDIATION.md` | 80,024 | `2a54c27016dacccd64b18867d8697b12f55c4da8a3bea663ba5403ac00260ab3` | R1 통합 보완 설계서(§7 1:1 매핑·39 반례·U11~U20) |
| `01-PRE-A-28-CHECKLIST-R1.json` | 74,790 | `254325dace1dad44e1e02a195898f40d30374afa19a288e94c122d326852d0a2` | PRE-A 28 체크리스트 R1 기계용 |
| `01-PRE-A-28-CHECKLIST-R1.md` | 63,739 | `5ed15856d9a601f311536776bbf5f967e2eaf0e25a0d4e278a5346c339b0e3a3` | PRE-A 28 체크리스트 R1 사람용(JSON에서 생성) |
| `02-HK-DECISION-GATE-R1.md` | 18,723 | `ed3f568d256ca6377e1522145bec79ca407e025a55a29182dfd793c79b029a63` | HK 결정 게이트 R1(DG-1~6·HK-D1~D7) |
| `05-DIFF-SUMMARY.md` | 6,674 | `e335efa79941cf6c8739964d99ed4a009b203cf65a8f1046d69751defb7878f9` | N01~N18 변경 차이표(MR-02 `DIFF-SUMMARY.md`) |
| `04-TRACEABILITY-N01-N18.json` | 이 파일은 아래 추적성 절 참조 | — | 결함↔설계↔계약↔반례↔산출물 기계 추적 |
| `SHA256SUMS.txt` | — | — | 패키지 전체 파일 체크섬(자기 제외) |

## MR-03 — C1 원장 상태·권한·복구 계약

| 요구(Astra §18.1) | 파일 | 바이트 | SHA-256 |
|---|---|---:|---|
| `c1-ledger-state-and-recovery-contract` | `contracts/c1-ledger-state-and-recovery-contract.json` | 15,071 | `91af643bc97838a45e43f5e6c9440b1c61a0dd33dc5952401450c75b9f590982` |
| `c1-approval-and-authority-boundary` | `contracts/c1-approval-and-authority-boundary.json` | 9,340 | `0c44154a4b859d4307fb2f64d654c821139f88eb3f0d6c72e1f0ac93544d4077` |
| `c1-four-candidate-execution-plan-contract` | `contracts/c1-four-candidate-execution-plan-contract.json` | 10,442 | `435abe494580941f283a533edda9f330856a6274c9be000691bb4f4cb5a1883d` |

- 원장 계약: CAS 단일화·독립 앵커 10필드·2단계 DISPATCH·12상태/22전이/금지 전이 122쌍·GO 8불변조건 매핑·final_acceptance 별도 행 필드·recover 무자동재개·모호 실패 8표·영속 영수증 8단계.
- 승인·권한 경계: 신뢰 구역 5개·권한표 10영역·저장소 단위 강제·HK 승인 19필드·서명 정책·DG-6 이중 권한·`DISPATCH_ELIGIBLE`/`PRODUCT_START_ALLOWED`·2단계 job 구조.
- 4후보 계약: 계획 필드 13·`EXECUTION_PLAN_V1` 바인딩·후보 명령/슬롯/기대 ID 해시·Candidate GO 조건·실패/재시도 정책·10반례 대응.

## MR-04 — 445개 입력 manifest 및 폐쇄성·전달 경로 분석

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `inputs/execution-input-manifest.json` | 533,050 | `69a08f22a528daca06fffef103ddc7485e10b38a180e23f761f5307afe0a49b1` |
| `inputs/input-closure-and-transport-analysis.md` | 7,829 | `d9d8cb3ff472c46146ff850550d73f040be4ada89042d25dfdfd68a749060c27` |

- manifest: 445엔트리 / 23,371,529 B (361+26+19+39), 경로 중복 0·불일치 0·누락 0·심볼릭 0. 예산 잔여 55엔트리 / 6,628,471 B. 필수 15필드 전건 포함. `transport_required_in_execution_vm=true` 126엔트리 / 9,824,714 B, `reference_only` 319.
- 전달 매체: `iaas-sim` 고정 커밋 `c1-inputs/` 445파일 바이트 동일 반입(DG-4 APPLY 승인 대상). 폐쇄성 12필수 시험은 prepare 단계 차단으로 매핑.

## MR-05 — C1 실제 관측 검증 계약 및 VM 재검증표

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `evidence/c1-real-measurement-verification-contract.json` | 5,018 | `243881f6ebf163a9389cf131ff147ce27cab474e6dc56bb3851e3dee35d20aea` |
| `evidence/c1-execution-environment-revalidation-matrix.json` | 8,948 | `4213440b6d2847d8468b10300085e6d92bcd714dff491705685a2748a63eb917` |

- 실제 관측 검증 계약: 측정자/독립 검증자 분리·검증 레코드 필드 21·결론 3종·시각 규칙·동결 모듈 무패치 명시 인자(`verification_paths=`)·C1 검증 어댑터(`c1_pre_a_verifier.py`)·혼합 금지·합성/실측 구분.
- 실행 VM 재검증 매트릭스: `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30행(RV-01~RV-30) × 분류 5종 × 불일치 정책. 위치: 실제 실행 VM 생성 → [이 계층] → PRE-B → 원장 소비 → DURABLE GO → 후보.

## MR-06 — 905 보존 대조 원자료 및 집계 근거

| 파일 | 바이트 | SHA-256 | 내용 |
|---|---:|---|---|
| `evidence/preservation-905-before.json` | 307,290 | `f1824834a5a4b825a74bf6656306e694ae279ed21a81635f75902a1dfb0d7ae9` | 작업 전 스캔: 905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0 |
| `evidence/preservation-905-after.json` | 307,290 | `a7e96939395f0633851de046fb3be203cf7788495f8964624768cd328a599b30` | 작업 후 스캔(동일 기준선) |
| `evidence/preservation-905-comparison.json` | 1,250 | `5b3ffa27d4881dbcc7e763d5c8e6985808ccb1ca1d72b47c1a3920376593c89c` | 전후 비교: 동일 905/905 · bytes 일치 · changed/missing/added 0/0/0 |

- 기준선 구성: `preservation-after.json` 870엔트리(42,368,874 B) + R8.1 산출물 35파일(2,381,356 B) = 905엔트리 44,750,230 B. 870은 파일별 기록 SHA-256 대조, R8.1 35는 `SHA256SUMS.txt` 34항목 + `SHA256SUMS.txt` 자신.
- 대조 방법: 두 시점 각각 905파일 전수 SHA-256 재산출 → 기록값 및 before↔after 일치. 스캐너는 읽기 전용이며 보존 경로에 아무것도 쓰지 않는다.

## MR-07 — 과거 회신 2종 원문(바이트 보존)

| 파일 | 바이트 | SHA-256 | 대조 |
|---|---:|---|---|
| `mr07/IAAS-BRIDGE-01-R8-1-PILOT-019-R10-reply-raw.txt` | 110,494 | `1dda2dff91af8a03f4d3a42f33978871409d1a8a08505ba9074cd534442fe15f` | Pilot-020 §7 핀·Astra §12.4 값과 일치 |
| `mr07/IAAS-C1-REVIEW-V139-reply-raw.txt` | 48,230 | `2006dfbe092d1fbfca7f5fa94565b6f76d7a9651cc100a7db62e8aeb622711b7` | 동일 |

- 로컬 `iaas-interop/inbox/` 원문이 존재하여 바이트 동일 사본으로 포함했다. 이는 v14.10·v13.9 핀 독립 확인용 선택 자료(MR-07)이며 내용을 수정하지 않았다.

## 부록 A — 핀 재검증 (C1D-N18)

- `evidence/source-pin-verification-r1.json` — 15,202 B, sha256 `8c87232a132525dda6f2be711a0a23a1721b04b3f23313b83cd7a000645f076c`.
- 결과: Pilot-020 §7 참조 핀 표 **32/32 OK** · `bridge_phase_evidence.py` **35,017 B, `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807`** OK · R1 회신 원문 147,281 B `de9059fc7c757dfbc8f09b0c664ab27539ad9c7d4be283c2261eeee1dbbd5870` OK.

## 부록 B — 안전 확인

- **민감정보 스캔**: `evidence/sensitive-scan-result.json` — 패키지 전체 텍스트/JSON/마크다운 대상 토큰·키·전화번호·이메일·쿠키 패턴 스캔 결과 `PASS_0_HITS`.
- **외부 변경 0**: GitHub API·push·설정 변경·저장소 생성·자격 발급·Actions 활성화·프로브·PRE-A 실측·제품 663건 실행·D-03 접촉 0회.
- **원본 보존**: Pilot-020 원본 디렉터리 5파일 sha256 재확인(무변경) · BRIDGE-01/READINESS-01/EL-R1·905 보존 0/0/0.

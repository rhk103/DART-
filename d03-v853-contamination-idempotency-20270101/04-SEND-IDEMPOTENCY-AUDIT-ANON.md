# 04 — C-08 텔레그램 중복 발송 멱등성 감사 (익명화)

- **감사 번호**: `D03-V853-SEND-IDEMPOTENCY-01` · **작성 시각**: 2027-01-01 (KST)
- **분류**: `LOCAL_ONLY` · 익명화 라벨만 사용(회사명·`corp_code`·접수번호·DB 행 ID·메시지 ID 0건)
- **근거 데이터**: 로컬 격리 복원본(`dart-prod-readonly-20270101.dump`, sha256 `01268e67…`, 격리 PG 로컬 루프백 포트 55488)의 `dart_events`(47,963)·`dart_telegram_chunks`(2,762)·`dart_disclosures`(17,702)·`dart_collection_runs`(9,913)
- **근거 코드**: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` **읽기 전용**(무수정). 이 저장소의 git 이력은 2026-12-13 이후만 남아 있어 **2026-11-04·11-25 당시의 코드 원문은 직접 열람할 수 없다**. 따라서 당시 동작은 DB 증거(이벤트·청크·수집 실행 시각)로 재구성하고, 현 HEAD 코드의 잔여 경합 지점은 별도로 표기한다.
- **안전 경계**: 운영 DB 접촉 0 · 텔레그램 발송 0 · 저장소 무수정 · 외부 게시 0

---

## 0. 결론 요약

1. **C-08 4건은 모두 "동일 접수번호가 겹친 수집 실행 2개에서 각각 발송된" 경합(TOCTOU) 사본이다.** 각 사본에서 수집 실행 두 개의 실행 시간이 실제로 겹쳐 있었고, 두 실행 모두 그 접수번호를 처리(`processed`)한 기록이 남아 있다.
2. 발송 간격은 `6.9초 ~ 87.3초`. 4건 모두 **같은 접수번호·같은 `chunk_index=0 / total_chunks=1`**로 **동일 논리 청크**가 두 번 나갔고, **관리자 재처리·재발송 이벤트(`admin_reprocess_*`)는 0건**, 발송 사이의 **재시도·실패 이벤트도 0건**(사례 A는 2차 발송 *직후*의 저장 실패 이벤트만 존재)이다. 즉 "의도된 재발송"이나 "응답 유실 재시도"가 아니라 **동시 처리된 두 실행의 중복 발송**이다.
3. 사본은 두 가지 저장 순서 형태로 나타난다.
   - **형태 ① (2건, 11-04)**: 발송 후 저장(insert)하던 시기 — 2차 발송자가 메시지를 보낸 뒤 공시 행 insert가 유일 제약에 걸려 `failed` 이벤트를 남겼다. 메시지는 이미 나갔고, 2차 발송자의 청크 행은 `disclosure_id=NULL`이다.
   - **형태 ② (2건, 11-25)**: 행이 이미 존재하는 상태에서 두 실행이 함께 처리 — 두 발송 모두 **같은 공시 행(`disclosure_id` 동일)**의 청크 행으로 남았고, 저장 실패 이벤트도 없다. 두 실행이 모두 "아직 sent 아님"으로 판단한 시점에 각자 발송한 뒤 `sent_at`을 나중 실행이 덮어썼다.
4. **현 HEAD 코드에는 원자적 선점(`claimDisclosureForDelivery`)이 추가됐지만**, 그 선점을 우회할 수 있는 **잔여 경합 창 5가지**(§4)가 남아 있다. 특히 **재저장이 선점 상태를 `queued`로 되돌리는 창**, **전송 계층 `callTelegram`의 모호한 오류 자동 재시도**, **청크 재시도가 공시 행을 닫지 못하는 경로**가 남아 있으며, DB에는 이를 막을 **논리 알림 멱등키·유일 제약·목적지(`chat_id`)·세대(generation) 컬럼**이 없다.
5. **C-08 탐지 규칙(동일 접수 collection `sent` 2회)이 놓친 인접 중복 3건**을 추가 발견했다. `sent` 이벤트는 1회뿐이지만 **청크 행은 sent 2개**(서로 다른 발송 시각·서로 다른 청크 메시지)다. 00시대 실패 실행에서 청크 재시도가 먼저 배달됐고, 같은 날 15시대 수집이 같은 행을 다시 발송한 형태다(§6.3). C-08 건수(4건)는 브리프 정의 그대로 유지하되, **발송 멱등성 감사 범위에는 이 3건도 포함**해야 한다.
6. 데이터에 근거한 한계: 청크 테이블에 **목적지(`chat_id`) 컬럼이 없고** `message_type`은 레거시 행이 NULL이며 **세대(generation) 컬럼이 없다**. 따라서 "동일 목적지·동일 알림 종류"는 저장값으로 독립 입증되지 않는다. 메시지 ID가 서로 다르다는 사실만으로는 중복 확정이 부족하다는 v8.53 감사 지적(EXT-RD-03)은 이 스키마에서 여전히 유효하다.

---

## 1. C-08 4건 익명 관측표

| 라벨 | 발생일(KST) | 알림 분류(제목 문형) | 발송 간격 | 겹친 수집 실행(트리거) | 저장 순서 형태 | 1차→2차 발송 근거 |
|---|---|---|---:|---|---|---|
| `C08-A` | 2026-11-04 | 기재정정 CB 발행결정 | **87.3초** | `scheduled`(실패) ↔ `github-action`(성공, 처리 2) | 형태 ① 발송→insert | 1차: `sent` 이벤트, 청크 `disclosure_id` 있음 · 2차: `sent` 이벤트 → **+0.03초** 뒤 `failed`(공시 행 insert 오류) |
| `C08-B` | 2026-11-04 | 기재정정 CB 발행결정 | **20.4초** | `realtime-poll`(실패, 실패 1) ↔ `github-action`(성공, 처리 1) | 형태 ① 발송→insert | 1차: `sent` · 2차: `sent` → **+0.06초** 뒤 `failed`(insert 오류) |
| `C08-C` | 2026-11-25 | 단기차입금 증가결정 | **6.9초** | `realtime-poll`(성공, 처리 1) ↔ `realtime-poll`(성공, 처리 1) | 형태 ② 기존 행 동시 처리 | 두 `sent` 이벤트, 두 청크 모두 **같은 `disclosure_id`**·`chunk_index=0/1`; 공시 행 `sent_at`·메시지 ID는 1차 값 유지 |
| `C08-D` | 2026-11-25 | 신주인수권 행사가액 조정 | **30.2초** | `realtime-poll`(성공, 처리 1) ↔ `realtime-poll`(성공, 처리 1) | 형태 ② 기존 행 동시 처리 | `C08-C`와 동일 구조 |

### 1.1 사례별 상세 (라벨만)

- **`C08-A` / `C08-B` (형태 ①)**
  - 두 사건 모두 **2차 발송자의 청크 행에 `disclosure_id`가 NULL**이다. 즉 메시지를 보낸 시점에 아직 공시 행이 없거나 연결되지 않았고(발송 후 insert 구조), 1차 발송자가 먼저 행을 만든 뒤 2차 발송자의 insert가 유일 제약으로 실패했다.
  - 실패 이벤트 문구는 `Failed query: insert into "dart_disclosures" ...` 형태의 **DB 삽입 오류**이며, 텔레그램 API 오류가 아니다. 즉 **메시지는 이미 발송됐지만 DB에는 없다고 기록된** 상태다.
  - 두 사건 모두 각 실행 시간이 **수십 초~수 분 겹쳤다**(`C08-A`: 약 2분 30초 겹침, `C08-B`: 약 5분 겹침). 성공 실행과 실패 실행이 같은 접수번호를 모두 처리했다.
  - 실사용자 관점: 1차·2차 메시지가 각각 다른 메시지 ID로 **2번 도착**했다.

- **`C08-C` / `C08-D` (형태 ②)**
  - 공시 행이 **1차 발송 시각 직후 생성**됐고(발송 전 저장), 두 발송의 청크 행이 모두 **같은 공시 행 ID(null 아님)** 로 저장됐다. 두 청크의 `updated_at`은 **2차 발송 시각**으로 같아졌지만, 공시 행의 `sent_at`·`telegram_message_id`는 **1차 발송 시각·1차 메시지**를 그대로 유지했다(2차 실행은 발송 후 공시 행 상태를 갱신하지 않았다).
  - 발송 사이에 **실패·오류·재시도 이벤트가 없다**. 두 실행 모두 `processed=1`로 성공 종료했다. 즉 각 실행이 독립적으로 "미발송"으로 판단해 각자 보냈다.
  - 특징: 두 실행이 **같은 종류의 `realtime-poll`**(시작 시각 3~9초 차이)이었고, 처리 시간이 18~21초라 **존재 확인(sent 아님) 시점이 발송 전에 겹쳤다**.

### 1.2 데이터 규모(중복 탐지)

| 탐지 | 건수 | 비고 |
|---|---:|---|
| 동일 접수 `collection` `sent` 이벤트 ≥2 (**C-08 정의**) | **4** | 위 4건 |
| `admin_reprocess_success sent`가 2회 이상인 접수 | 54 | 관리자 명시 재처리 이력(의도된 재발송 계열 — 별도 세대 관리 필요) |
| `sent` 이벤트 ≥2인 접수(전체 유형 합산) | 63 | 54(관리자 다회) + 4(C-08) + 5(관리자 1회+수집 1회 등) |
| 같은 `(접수, chunk_index)`에 `sent` 청크 ≥2 | 67접수 / 65그룹 / 초과 145청크 | 60접수는 관리자 재발송 이력 있음, **7접수는 관리자 이력 없음** = C-08 4 + 인접 3 |
| 같은 `telegram_message_id`가 서로 다른 접수에서 재등장 | 68행 | 메시지 ID는 채팅별 일련번호 — 목적지 컬럼 부재로 교차 확인 불가 |

---

## 2. 발송 신원(identity) 판정 — v8.53 §9.1 6개 확인사항

| 확인 항목 | 판정 | 근거 / 한계 |
|---|---|---|
| 동일 목적 채팅인지 | **미입증(구조상 개연)** | 청크·이벤트 테이블에 `chat_id`/목적지 컬럼이 없다. 발송 함수는 호출 시 설정된 단일 `chatId`를 쓰도록 코딩돼 있으나(설정값은 미열람), 같은 `telegram_message_id`가 몇 달 떨어진 다른 접수에서 재등장(68행)하므로 **메시지 ID만으로 같은 채팅임을 단정할 수 없다**. |
| 동일 알림 종류인지 | **미입증(이벤트상 개별 공시)** | 레거시 청크 행의 `message_type`은 NULL. `dart_events.event_type='collection'`, `source_identifiers`에 개별 공시 메타가 있어 **개별 공시 알림 계열**로 보이나, 저장 컬럼으로 종류를 확정할 수 없다. |
| 동일 논리 청크인지 | **예** | 4건 모두 같은 접수번호, `chunk_index=0`, `total_chunks=1`, 상태 `sent`, 서로 다른 메시지 ID 2개. |
| 동일 발송 목적·버전(세대)인지 | **예(간접)** | 발송 사이에 관리자 재처리·재발송 이벤트(`admin_reprocess_*`)가 0건이고 `forceResend` 흔적이 없다. 다만 `generation` 컬럼이 없어 저장값으로 직접 증명할 수는 없다. |
| 재시도 여부 | **아니오** | 두 `sent` 이벤트 사이에 텔레그램 실패·재시도 이벤트가 없다. 대신 **겹친 별도 실행 2개가 각각 그 접수번호를 처리**했다(실행 기록). |
| 관리자 재처리 여부 | **아니오** | 4건 모두 해당 접수에 `admin_reprocess_success/failure` 이벤트 0건. |

**종합**: "중복 발송 강한 의심 4건"보다 한 단계 강한 **동일 논리 청크의 이중 배달(동시 수집 경합)** 증거가 확보됐다. 다만 **목적지·알림 종류 동일성은 스키마 부재로 독립 입증 불가**라는 것이 정확한 현재 위치다.

---

## 3. 근본 원인 구조 (RCA)

### RCA-1 — 발송 전 원자적 선점(claim) 부재와 존재 확인-발송 사이의 경합 창

2026-11·25 당시 동작(DB 이벤트·청크·실행 시각으로 재구성):

```
실행 1 (겹침)                                  실행 2 (겹침)
────────────────────────────────────────────────────────────
접수 목록 조회                                   접수 목록 조회
exists? → "아직 sent 아님"                       exists? → "아직 sent 아님"
(publish/요약/렌더 등 처리 18~21초)               (같은 처리 18~21초)
[11-04 형태] 텔레그램 sendMessage → sent 이벤트    [11-04] 텔레그램 sendMessage → sent 이벤트
             → 공시 행 INSERT 실패(유일 제약)                ↳ failed 이벤트 남음 / 메시지는 이미 도착
[11-25 형태] 텔레그램 sendMessage → sent 이벤트    [11-25] 텔레그램 sendMessage → sent 이벤트
             → 공시 행에 sent/sent_at 기록                   → 같은 행에 청크 sent만 저장(공시 행은 1차 값 유지)
```

- **공통 원인**: "이 접수번호가 이미 발송됐는가?"라는 **비원자적 확인**과 실제 외부 발송 사이에 **DB 잠금·유일 제약·선점(CAS)**이 없다. 겹치는 실행 수만큼 같은 메시지가 나간다.
- **겹침의 원천**: `github-action` 크론과 서버 내부 `realtime-poll`, 또는 `realtime-poll` 중복 기동이 같은 시각대에 실행된다(`dart_collection_runs`에서 4건 모두 겹침 확인). 실행 간 배타 락이 없다.
- **형태 ①의 2차 피해**: 발송 후 저장 구조여서 insert 실패가 곧 "보낸 메시지의 유령화"가 됐다. 현 HEAD는 저장을 발송보다 먼저 하도록 바뀌었지만, **경합 자체는 별도로 막아야 한다**(§4).

### RCA-2 — 멱등키의 부재/불충분

현재 멱등키로 쓸 수 있는 것은 `dart_disclosures.receipt_no` 유일 제약 하나뿐이다. 그것은 **공시 행 단위**이며, 다음을 표현하지 못한다.

- **논리 알림 신원** = 업무 사건(접수번호) + 목적지(채팅/스레드) + 알림 종류 + 승인된 발송 세대 + 논리 청크 번호
- `dart_telegram_chunks`에는 `(disclosure_id, chunk_index, generation, destination)` 유일 제약이 없다 → 같은 공시·같은 청크 인덱스의 `sent` 행이 실제로 2개 존재한다(C-08 C/D, 인접 3건).
- `destination(chat_id)`·`generation`·`message_type(레거시 NULL)` 컬럼이 없어 **사후 판정조차 불가**하다.
- 재시도 횟수·실행 시각은 멱등 신원에 넣으면 안 되지만, 현재는 그 반대다 — 재시도/재실행마다 새 청크 행이 생긴다.

---

## 4. 현 HEAD(`2d06f523`) 코드 추적 — 잔여 경합·재시도 지점

현 HEAD는 아래 순서로 바뀌었다: ① 존재 확인(pre-check) → ② `processReport` → ③ `storeDisclosureForDispatch`(저장 먼저, insert는 `onConflictDoNothing`) → ④ `assertDispatchable` → ⑤ `claimDisclosureForDelivery`(원자적 `queued→sending`, `dispatch_attempts+1`) → ⑥ `sendTrackedTelegramMessage` → ⑦ `markDisclosureSent`/이벤트. 이 순서는 RCA-1의 11-04형(발송 후 insert 실패) 문제를 크게 줄였으나, 아래 창은 **여전히 남아 있다**.

### RW-1 (높음) — 재저장이 다른 주자의 선점을 되돌리는 창
`service.ts` `storeDisclosureForDispatch` (~L588-612)
- 기존 행 분기에서 먼저 `select {id,status,...}`로 상태를 읽고, 그 값이 `sent/sending/partial_failed/unrecoverable`이 아니면 **조건 없이 id만으로** `update set status='queued', dispatch_attempts=0, metadata...`를 실행한다.
- 경합 시나리오: 실행 B가 `select`에서 `queued`를 읽은 직후, 실행 A가 `claimDisclosureForDelivery`로 `sending`(A가 발송 중)로 바꾼 뒤, B의 무조건 update가 **`sending`을 `queued`로 되돌리고 시도 예산까지 0으로 초기화**한다. 이어 B의 `claim`이 성공(queued→sending)하면 **A와 B가 둘 다 발송**한다.
- 필요한 조치: update에 `WHERE status = 읽은 값`(또는 `status NOT IN ('sending','sent',...)`) 조건을 걸고, **`dispatch_attempts` 초기화는 새 세대/명시 재발송에만** 하도록 제한.

### RW-2 (높음) — 전송 계층의 모호한 오류 자동 재시도 (DELIVERY_UNKNOWN 부재)
`telegram.ts` `callTelegram` (~L85-125), `sendTelegramMessage` (~L310-360)
- `sendMessage`를 포함한 모든 Telegram API 호출을 **오류 시 최대 3회 자동 재시도**한다. `fetch` 타임아웃·연결 끊김·응답 파싱 실패는 **Telegram이 이미 처리했을 수 있는 모호한 실패**인데도 재시도한다 → 같은 메시지가 2~3회 배달될 수 있다.
- 반대로 3회 모두 실패하면 `sendTelegramMessage`가 실패 청크를 기록하고(관찰자), 공시 행은 `failed`(전송 조각 0) 또는 `partial_failed`로 남아 **스위퍼·다음 폴링이 다시 집어 재발송**한다 → 이미 배달된 메시지의 중복 가능.
- `DELIVERY_UNKNOWN`에 해당하는 별도 상태는 **청크 증거 저장 실패**(`persistenceFailed`) 경로에만 `skip_reason`으로 있고, **전송 응답 모호성**에는 없다.
- 필요한 조치: 전송 결과를 3분류(확정 성공 / **확정 미전송** / 불명)로 나누고, 불명은 자동 재시도 금지·운영자 확인 대상(`DELIVERY_UNKNOWN`)으로 종결. 자동 재시도는 429(`retry_after`)·명시적 거부(4xx)처럼 **미전송이 확정된 경우**로만.

### RW-3 (중간~높음) — 청크 재시도가 공시 행을 닫지 못하는 경우
`service.ts` `retryTelegramChunk` (~L1090-1215), `telegram-retry.ts`
- 청크 재시도가 성공하면 `chunk.disclosureId`가 있을 때만 형제 청크를 확인해 공시 행을 `sent`로 마감한다. **초기 실패 청크의 `disclosure_id`가 NULL**이면(발송 후 행 연결 전 실패) 청크만 `sent`가 되고 공시 행은 `failed`로 남는다.
- 그러면 다음 수집·스위퍼가 같은 행을 다시 선점·발송 → **청크 재시도 배달 + 재수집 배달의 이중**. 실제 DB에서 이 형태의 **인접 중복 3건**(§6.3)이 확인된다.
- 필요한 조치: 청크는 `receipt_no` 기준으로도 공시 행을 찾아 마감하고, 청크 재시도 성공 시 **공시 행 상태 회복(대상이 완전 배달됐는지)**을 같은 트랜잭션으로 보장.

### RW-4 (중간) — 청크·발송의 DB 유일 제약 부재와 신원 컬럼 부재
- `dart_telegram_chunks`: `(disclosure_id, chunk_index, generation)` 유일 제약 없음, `chat_id`·`generation` 컬럼 없음, 레거시 `message_type` NULL.
- `dart_disclosures`: 접수번호 유일 제약은 있으나 **발송 1회를 보장하지 않는다**(상태 전이로만 관리).
- 필요한 조치(최소): ① 청크에 `destination`, `generation` 추가 + `(disclosure_id, chunk_index, generation, destination)` 유일 제약(또는 `receipt_no, chunk_index, generation, destination`). ② `generation`은 관리자 명시 재발송·정정 알림 같은 **업무 사건에서만** +1. ③ 접수 단위로는 **sent 전이를 CAS**로만 허용.

### RW-5 (중간) — 최종 쓰기가 상태 조건 없이 id만으로 갱신
`markDisclosureSent` (~L754) 및 `dispatchStoredDisclosure`의 최종 update (~L8770-8790)가 `WHERE id = ...`만 건다. RW-1 같은 경합이 생기면 마지막 쓰기가 이기고, 선점 상태 확인 없이 `sent_at`·`telegram_message_id`를 덮어쓴다.
- 필요한 조치: 최종 마감을 `WHERE id=$1 AND status='sending' AND dispatch_attempts=$n`(내가 선점한 그 시도)로 제한하고, 실패 시 불일치 이벤트를 남긴다.

### 4.1 코드 경로 참조(읽기 전용)
| 관심 지점 | 위치 |
|---|---|
| 수집 루프 존재 확인(비원자적 pre-check) | `artifacts/api-server/src/dart-bot/service.ts` ~L10058 |
| 저장(발송 선행) + 기존 행 무조건 update | `service.ts` `storeDisclosureForDispatch` ~L554-700 (RW-1: ~L588-612) |
| 원자적 선점 | `service.ts` `claimDisclosureForDelivery` ~L715-738 |
| 선점 상태 상수 | `dart-bot/disclosure-dispatch.ts` L62 (`CLAIMABLE_STATUSES=['queued','failed']`) |
| 전송 계층 재시도 | `dart-bot/telegram.ts` `callTelegram` ~L85-125, `sendTelegramMessage` ~L310-360 |
| 청크 관찰·저장(D-048) | `service.ts` `sendTrackedTelegramMessage` ~L989-1130 |
| 청크 재시도/CAS | `service.ts` `retryTelegramChunk` ~L1090-1215 |
| 공시 단일 발송 경로 | `service.ts` `dispatchStoredDisclosure` ~L8413-8800 |
| 스위퍼·복구 | `service.ts` `recoverStuckDispatches` ~L832, `sweepUndeliveredDispatches` ~L8985 |
| 설정 chatId 단일 사용 | `service.ts` `settings().chatId` (설정 원문은 미열람) |

---

## 5. 최소 구조 수정 권고안 (이번 작업에서 코드 수정 없음)

브리프·감사 §9.3의 최소 발송 상태 계약을 현 코드에 가장 작게 얹는 순서다.

1. **논리 알림 신원 도입(최소 컬럼)**
   - `logical_key = hash(receipt_no, destination, kind, generation)` + 청크 `chunk_index`.
   - `dart_telegram_chunks`에 `destination`, `generation` 추가, `(logical_key, chunk_index)` 유일 인덱스. `dart_disclosures`의 발송은 `(receipt_no, destination, generation)` 유일 제약으로 **한 세대에 한 번**만 `sent` 가능하게.
2. **선점 CAS 보존**
   - `storeDisclosureForDispatch`의 기존 행 update를 `WHERE id=$1 AND status=$2`(읽은 값)로 제한하고, `sending/sent/partial_failed/unrecoverable`에서 `queued`로 되돌리지 말 것. `dispatch_attempts` 초기화는 `requeueDisclosureForForceResend`(명시 재발송)에서만.
   - 모든 마감 update를 `WHERE id AND status='sending' AND dispatch_attempts=$n`으로.
3. **전송 결과 3분류와 `DELIVERY_UNKNOWN`**
   - `callTelegram(sendMessage)`은 **모호한 오류에 자동 재시도 금지**. 확정 미전송(429·4xx 거부)만 재시도.
   - 불명은 `DELIVERY_UNKNOWN`(현 `skip_reason` 또는 새 상태)으로 두고 자동 재발송 금지. 운영자 확인·`getUpdates`/메시지 조회로 확정 후에만 재시도.
4. **청크 재시도의 공시 마감 연계**
   - 청크 재시도 성공 시 `receipt_no`로도 공시 행을 찾아, 해당 세대의 모든 청크가 sent면 CAS로 공시 행을 `sent`로 마감. `disclosure_id` NULL 청크라도 누락 없이.
5. **겹침 실행의 사전 배타(선택이지만 값싼 방어)**
   - 동일 접수번호 처리 락(advisory lock) 또는 실행 단위 중복 방지(트리거+날짜+시간대)로 `github-action`·`realtime-poll`·`scheduled` 겹침을 축소.
6. **DB 고유 제약·신원으로 막을 수 없는 외부 정확히 한 번**
   - 외부 발송은 본질적으로 exactly-once가 불가능하므로, "보내기 전에 커밋된 의도(intent) 1행"을 먼저 남기고(유일 제약), 그 intent당 외부 호출을 1회만 허용하는 **outbox/의도 패턴**이 최소 해법이다. 위 1~5가 사실상 그 최소 형태다.

### 5.1 필수 반례(합격 기준) — 감사 §9.3
| 시험 | 합격 기준 |
|---|---|
| 같은 작업 동시 처리(2 실행) | 논리 알림당 외부 `sendMessage` 호출 1회 |
| 발송 직전 프로세스 종료 | 복구 가능(선점 만료 후 재시도)하며 중복 없음 |
| 발송 성공 후 DB 기록 전 종료 | `DELIVERY_UNKNOWN` 보존, 자동 재발송 0 |
| 외부 응답 유실(타임아웃) | 자동 재발송 0(불명 처리) |
| 스케줄러 겹침(github-action ↔ realtime-poll ↔ scheduled) | 중복 0 |
| 관리자 재처리·재발송 | 의도된 세대만 1회, 자동 경로와 충돌 0 |
| 동일 공시 다중 채팅 | 목적지별 각 1회 |
| 정상 분할 메시지(다중 청크) | 청크 누락·중복 0 |
| 정정 알림 | 새 세대(explicit generation)로 기존과 구분 |
| 격리 시험 | 실제 외부 발송 0 |

---

## 6. C-09~C-12 및 재처리 상태 (감사 §9.4~9.7 요청)

### 6.1 C-09 — 고아 텔레그램 청크 540건
- 정의: `disclosure_id`가 NULL이거나 존재하지 않는 공시 행을 가리키는 청크 = **540** (412건은 사라진 공시 id 참조 + 128건은 `disclosure_id` NULL — 그중 49건은 `daily_digest`).
- 상태 분포: **전부 `sent` 478 + `daily_digest` sent 49 + `resolved` 11 + `disclosure` sent 2. `failed`/`pending`/대기 0**.
- 판단: 즉시 발송될 대상이 아니며 이력 보존 대상. 다만 이 고아 행들이 **청크 재시도·중복 판정의 근거(`sent` 청크 존재)**로 쓰이므로 삭제 전 보존 의미(감사 이력 vs 중복 방지) 확정 필요.

### 6.2 C-11 / C-12
- **C-11**: `status='skipped'`인데 `sent_at` 존재 **37건**. 전부 **2026-09-14** 하루치(초기 수집분)이고 그중 1건은 `telegram_message_id`도 있다. 당시 상태 전이 이력의 잔재로 보이나, `skipped`가 "미발송"을 뜻하는 코드 경로(스위퍼·재수집 판정)가 이 행들을 어떻게 보는지 별도 확인 필요.
- **C-12**: `sent_at < created_at` **949건**, 최대 차이 **0.266초**. 모두 같은 처리 흐름 안의 기록 순서 차이로 무해.

### 6.3 인접 발견 — C-08 탐지가 놓친 이중 배달 3건 (발송 멱등성 범위)
- **증상**: 접수 3건(2026-12-04 접수, 12-05 발송)에서 같은 공시 행·`chunk_index=0`에 **`sent` 청크가 2개**(서로 다른 메시지 ID, 발송 시각 00시대 vs 15:40경)다. 그러나 `dart_events`의 `sent` 이벤트는 **1회**뿐이라 C-08 규칙(동일 접수 sent 2회)에 잡히지 않았다.
- **경과(DB 증거)**:
  1. 12-04 밤~12-05 00시대 수집 실행이 `report_processing_error`로 실패(처리 21·실패 3). 해당 3건의 00시대 청크는 **`attempts=2`**(재시도 1회)로 **`sent`**가 됐고, 00시대 `collection failed (fetch failed)` 이벤트가 남았다.
  2. 같은 날 15:40경 `scheduled` 수집이 같은 3건을 다시 처리(처리 3·스킵 28)해 **새 청크를 또 `sent`**로 만들었다(수집 `sent` 이벤트 1회).
  3. 두 청크 모두 `(접수, chunk_index=0)`·다른 메시지 ID·`sent` → **같은 논리 청크 이중 배달**.
- **원인 지목**: §4 RW-3(청크 재시도 성공이 공시 행을 닫지 못함) + §4 RW-2(모호한 전송 실패 뒤 재시도·재수집). 즉 C-08과 같은 "멱등키/상태 계약 부재" 계열의 다른 얼굴이다.
- **권고**: C-08 카운트는 브리프 정의(4건) 유지하되, 발송 안전 게이트(G7·EXT-RD-03)의 검증 표본에는 **이 3건을 포함**해 "동일 (접수, 청크) sent 청크 2개" 탐지 규칙을 추가해야 한다.

### 6.4 관리자 재처리 계열(참고)
- `admin_reprocess_success sent` **145**건(54접수에서 반복), `admin_reprocess_failure failed` **307**건.
- 같은 `(접수, chunk_index)` `sent` 청크 중복 65그룹 중 **60접수는 관리자 재발송 이력**이 있다 — 의도된 재발송으로 보이나 **세대(generation) 표시가 없어** 자동 경로의 중복과 구분할 수 없다. 세대 컬럼 도입(§5-1)의 직접 근거다.

---

## 7. 미검증·한계 (숨기지 않음)

1. **2026-11·25 당시 소스코드 원문 미확보**: `/workspace/dart` 이력은 2026-12-13 이후만 존재. 당시 코드 동작은 DB 증거(이벤트·청크·실행)와 현 HEAD 코드 구조로 추정했다. 특히 형태 ①의 "발송 후 insert"는 insert 실패 이벤트·NULL disclosure_id 청크로 강하게 지지되지만, 당시 소스 라인으로 직접 확인하지는 못했다.
2. **목적지(`chat_id`) 동일성 미입증**: 청크 테이블에 컬럼이 없다. 메시지 ID 재등장(68행)은 채팅이 시기별로 달라졌을 가능성을 시사한다.
3. **알림 종류 미입증**: 레거시 `message_type` NULL.
4. **전송 응답 유실형 중복은 데이터에서 분리 불가**: 이번 4건은 실행 겹침이 확인돼 경합으로 판정했으나, 응답 유실 재시도형 중복이 실데이터에서 있었는지는 청크 증거만으로 판정할 수 없다(합성 반례로 시험해야 함).
5. **실제 텔레그램 발송 0회**: 위 판정은 저장된 DB 증거에만 근거한다.

---

## 8. 참고 — 재현 질의(요약)
- C-08 탐지: `dart_events`에서 `event_type='collection' AND status='sent'`을 `receipt_no`로 묶어 `count(*)>=2` → 4건.
- 사본 대조: 해당 접수들의 `dart_events`(sent/failed 순서), `dart_telegram_chunks`(chunk_index·status·telegram_message_id·disclosure_id·attempts·created/updated), `dart_disclosures`(status·sent_at·created_at), `dart_collection_runs`(겹침 여부·processed/failed).
- 인접 3건: `dart_telegram_chunks`에서 `status='sent'`을 `(receipt_no, chunk_index)`로 묶어 `count(*)>=2`, `admin_reprocess_success sent` 이력이 없는 접수 7건 중 C-08 4건을 제외한 3건.
- 모든 조회는 로컬 격리 복원본(로컬 루프백 포트 55488)에서만 수행했고, 산출물에는 식별자를 남기지 않았다.

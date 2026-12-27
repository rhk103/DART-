/**
 * v2.2.6(U-R2a·v8.18 조건 ③) — **대상자 배정 판정 단일기**.
 *
 * 왜 —
 *   v2.2.5 는 "대상자 표가 이 공시의 배정 표가 아니다"를 세 곳에서 따로 판정·삭제했다:
 *   ① `structured-readers.ts` recipientTableMismatch — 합계가 조달금액의 1% 미만·3배 초과면
 *      **표 전체 삭제**(정상 행까지 사라짐),
 *   ② `funding.ts` recipientAllocationConflict — 같은 규칙을 한 번 더 적용하고 소비처 0(관측 불가),
 *   ③ `extracted-store-guards.ts` sanitizeRecipients — 저장 직전 비율 검사로 다시 전체 삭제.
 *   그리고 같은 대상자 표가 문서에 복제되면 표 블록이 동일하다는 사실만으로 "같은 원천의 반복"이라
 *   단정했다(복제 2~3회 → 같은 행이 2~3개로 늘고 합계가 2~3배).
 *
 * 판정 원칙(v8.18 조건 ③·P-2·P-4·P-7) —
 *   · 복제표는 `same-fact` / `distinct-facts` / `unresolved` 로 **구분**한다.
 *     - same-fact  : 공백을 제거한 표 블록이 같고 **같은 절 문맥**에서 반복 → 같은 사실의 복제 → 1벌만 남긴다.
 *     - distinct-facts: 행 구성·금액 분할이 다른 별도 배정(같은 이름·같은 금액이어도 다른 표·다른 서명) → 둘 다 보존한다.
 *     - unresolved : 같은 행 튜플이지만 블록이 다르거나(각주·공백 차이) 절 문맥이 다르다 → 병합·이중합산 금지
 *                    (행은 보존하되 `conflict` 로 남기고 합계를 근거로 쓰지 않는다).
 *   · 표 단위 전량 삭제 대신 **행별 판정**: 라벨·머리글 오염 행은 그 행만 제외하고 정상 행은 보존한다.
 *   · 합계 경합(1% 미만·3배 초과 — 임계는 `threshold-contracts.ts`, 값 불변)이면 정상으로 **입증된 행**
 *     (합계가 조달금액과 일치하는 부분집합)은 남기고 `conflict` 로 기록한다. 입증 부분집합이 없으면
 *     행을 지우지 않고 `conflict` 로 남긴다(빈 배열로 은폐하지 않는다).
 *   · 경합 상태는 **비공개 내부 판정**(`internalDecisions.recipientAllocation`)으로만 전달한다 — 공개
 *     `invariants`·새 공개 필드를 만들지 않는다(P-3).
 */
import { isRecipientHeaderLabel, isRecipientRoleLabel } from "./structured-readers";
import { PRICE_AMOUNT_TOL, RECIPIENT_SUM_MAX_MULTIPLE, RECIPIENT_SUM_MIN_RATIO } from "./threshold-contracts";

export type AllocationRowDisposition = "valid" | "duplicate" | "contaminated" | "conflict-excluded";

export interface AllocationInputRow {
  readonly index: number;
  readonly name: string;
  readonly amount: number | null;
  readonly shares: number | null;
  readonly tableId: number;
  readonly derivedAmount: boolean;
  readonly allocationProven: boolean;
}

export interface AllocationTableMeta {
  readonly tableId: number;
  /** 행 튜플 서명(순서 포함) — 이름·주식수·금액. */
  readonly signature: string;
  /** 원문 표 블록 서명(공백 제거). */
  readonly blockKey: string;
  /** 표 앞 절 문맥(마지막 제목 조각). */
  readonly section: string;
}

export interface AllocationRowDecision {
  readonly index: number;
  readonly name: string;
  readonly disposition: AllocationRowDisposition;
  readonly reason: string;
}

export interface DuplicateTableGroup {
  readonly signature: string;
  readonly tableIds: readonly number[];
  readonly occurrences: number;
  readonly classification: "same-fact" | "distinct-facts" | "unresolved";
  readonly reason: string;
  readonly keptTableId: number | null;
}

export interface RecipientAllocationDecision {
  readonly status: "resolved" | "absent" | "excluded" | "conflict";
  readonly reason: string;
  readonly rowDecisions: readonly AllocationRowDecision[];
  readonly keptIndexes: readonly number[];
  readonly excludedIndexes: readonly number[];
  readonly duplicateGroups: readonly DuplicateTableGroup[];
  readonly tableNormalized: boolean;
  readonly rejected: boolean;
  readonly totalAmount: number | null;
  readonly fundingReference: number | null;
  readonly conflictKind: "aggregate-sum" | "duplicate-table" | null;
  readonly evidenceIds: readonly string[];
}

const isPartialRecipientList = (documentText: string): boolean => {
  const plainDocument = String(documentText ?? "").replace(/<[^>]+>/g, " ").replace(/[\s\u00a0]+/g, " ");
  return /상위\s*\d+\s*(?:명|개사?|곳)[^0-9]{0,40}만\s*기재|전체\s*대상자는?\s*기재하지\s*않|일부(?:만|\s*대상자만)\s*기재|기재\s*외에[^.]{0,80}(?:다수|그\s*밖)|기재\s*부분은?[^.]{0,60}만\s*기재/.test(plainDocument);
};

/** 합계가 조달금액과 맞는 **가장 큰 부분집합**(행 인덱스 목록) — 없으면 null. */
function provenSubset(rows: readonly AllocationInputRow[], funding: number): number[] | null {
  const candidates = rows.filter((row) => typeof row.amount === "number" && row.amount > 0);
  if (candidates.length === 0 || candidates.length > 16) return null;
  const n = candidates.length;
  let best: number[] | null = null;
  let tie = false;
  for (let mask = 1; mask < (1 << n); mask += 1) {
    let sum = 0;
    let count = 0;
    for (let bit = 0; bit < n; bit += 1) {
      if (mask & (1 << bit)) { sum += candidates[bit]!.amount ?? 0; count += 1; }
    }
    if (Math.abs(sum - funding) / funding > PRICE_AMOUNT_TOL) continue;
    if (best === null || count > best.length) { best = candidates.filter((_, bit) => mask & (1 << bit)).map((row) => row.index); tie = false; }
    else if (count === best.length) tie = true;
  }
  return tie ? null : best;
}

export function resolveTargetAllocation(input: {
  rows: readonly AllocationInputRow[];
  tables: readonly AllocationTableMeta[];
  fundingAmount: number | null;
  documentText: string;
}): RecipientAllocationDecision {
  const rows = [...input.rows];
  const tableMeta = new Map(input.tables.map((meta) => [meta.tableId, meta]));
  const disposition = new Map<number, { disposition: AllocationRowDisposition; reason: string }>();
  const duplicateGroups: DuplicateTableGroup[] = [];
  let tableNormalized = false;

  if (rows.length === 0) {
    return {
      status: "absent", reason: "no-recipient-rows", rowDecisions: [], keptIndexes: [], excludedIndexes: [],
      duplicateGroups: [], tableNormalized: false, rejected: false, totalAmount: null,
      fundingReference: input.fundingAmount, conflictKind: null, evidenceIds: [],
    };
  }

  // ① 행별 오염(라벨·머리글) — 그 행만 제외한다(표 전체 삭제 금지).
  for (const row of rows) {
    if (isRecipientHeaderLabel(row.name) || isRecipientRoleLabel(row.name)) {
      disposition.set(row.index, { disposition: "contaminated", reason: "recipient-label-or-header-row" });
    }
  }

  // ② 복제표 분류 — 행 튜플 서명으로 묶고, 블록·절 문맥으로 same-fact/unresolved 를 가른다.
  const tableIds = [...new Set(rows.filter((row) => !disposition.has(row.index)).map((row) => row.tableId))];
  const bySignature = new Map<string, number[]>();
  for (const tableId of tableIds) {
    const signature = tableMeta.get(tableId)?.signature ?? "";
    if (!signature) continue;
    const list = bySignature.get(signature) ?? [];
    list.push(tableId);
    bySignature.set(signature, list);
  }
  const dropTableIds = new Set<number>();
  for (const [signature, ids] of bySignature) {
    if (ids.length < 2) continue;
    const metas = ids.map((id) => tableMeta.get(id)!);
    const blocks = new Set(metas.map((meta) => meta.blockKey));
    const sections = new Set(metas.map((meta) => meta.section));
    let classification: DuplicateTableGroup["classification"];
    let reason: string;
    if (blocks.size === 1 && sections.size === 1) {
      classification = "same-fact";
      reason = "identical-table-block-same-section";
    } else if (blocks.size === 1) {
      classification = "unresolved";
      reason = "identical-block-different-section";
    } else {
      classification = "unresolved";
      reason = "same-rows-different-block";
    }
    const keptTableId = classification === "same-fact" ? ids[0]! : null;
    duplicateGroups.push({ signature, tableIds: ids, occurrences: ids.length, classification, reason, keptTableId });
    if (classification === "same-fact") {
      tableNormalized = true;
      for (const id of ids) if (id !== keptTableId) dropTableIds.add(id);
    }
  }
  for (const row of rows) {
    if (disposition.has(row.index)) continue;
    if (dropTableIds.has(row.tableId)) {
      disposition.set(row.index, { disposition: "duplicate", reason: "duplicate-table-same-fact" });
    }
  }
  // 같은 (이름·금액)이 서명이 다른 표에 다시 나오는 경우 — 별도 배정으로 **보존**한다.
  const nameAmountTables = new Map<string, Set<number>>();
  for (const row of rows) {
    if (disposition.has(row.index) || row.amount === null) continue;
    const key = `${row.name.replace(/\s+/g, "")}|${row.amount}`;
    const set = nameAmountTables.get(key) ?? new Set<number>();
    set.add(row.tableId);
    nameAmountTables.set(key, set);
  }
  for (const [key, ids] of nameAmountTables) {
    if (ids.size < 2) continue;
    const list = [...ids];
    if (list.every((id) => tableMeta.get(id)?.signature && bySignature.get(tableMeta.get(id)!.signature)?.length && bySignature.get(tableMeta.get(id)!.signature)!.length > 1)) continue;
    const signature = `name-amount:${key}`;
    if (duplicateGroups.some((group) => group.signature === signature)) continue;
    duplicateGroups.push({ signature, tableIds: list, occurrences: list.length, classification: "distinct-facts", reason: "same-name-amount-different-table-signature", keptTableId: null });
  }
  for (const group of duplicateGroups) {
    if (group.classification === "distinct-facts") {
      duplicateGroups.splice(duplicateGroups.indexOf(group), 1);
      duplicateGroups.push({ ...group });
    }
  }

  const remaining = rows.filter((row) => !disposition.has(row.index));
  const unresolvedDuplicate = duplicateGroups.some((group) => group.classification === "unresolved");
  const recipientListPartial = isPartialRecipientList(input.documentText);
  const funding = input.fundingAmount;

  // ③ 집계 경합 — 합계가 조달금액과 자릿수부터 다르면 표 전체를 비우지 않는다.
  let conflictKind: RecipientAllocationDecision["conflictKind"] = unresolvedDuplicate ? "duplicate-table" : null;
  if (funding !== null && funding >= 100_000_000 && !recipientListPartial) {
    const amounts = remaining
      .map((row) => row.amount)
      .filter((value): value is number => typeof value === "number" && value > 0);
    if (amounts.length >= 3) {
      const sum = amounts.reduce((total, value) => total + value, 0);
      if (sum < funding * RECIPIENT_SUM_MIN_RATIO || sum > funding * RECIPIENT_SUM_MAX_MULTIPLE) {
        conflictKind = "aggregate-sum";
        const subset = provenSubset(remaining, funding);
        if (subset !== null) {
          const keep = new Set(subset);
          for (const row of remaining) {
            if (typeof row.amount === "number" && row.amount > 0 && !keep.has(row.index)) {
              disposition.set(row.index, { disposition: "conflict-excluded", reason: "aggregate-sum-not-corroborated" });
            }
          }
        }
      }
    }
  }

  const rowDecisions: AllocationRowDecision[] = rows.map((row) => {
    const decided = disposition.get(row.index);
    return { index: row.index, name: row.name, disposition: decided?.disposition ?? "valid", reason: decided?.reason ?? "valid-row" };
  });
  const keptIndexes = rowDecisions.filter((decision) => decision.disposition === "valid").map((decision) => decision.index);
  const excludedIndexes = rowDecisions.filter((decision) => decision.disposition !== "valid").map((decision) => decision.index);
  const totalAmount = keptIndexes.length > 0
    && rowDecisions.filter((decision) => decision.disposition === "valid").every((decision) => typeof rows.find((row) => row.index === decision.index)?.amount === "number")
    ? keptIndexes.reduce((total, index) => total + (rows.find((row) => row.index === index)?.amount ?? 0), 0)
    : null;
  const rejected = keptIndexes.length === 0;
  const status: RecipientAllocationDecision["status"] = conflictKind !== null
    ? "conflict"
    : rejected ? "excluded" : "resolved";
  const evidenceIds = keptIndexes.map((index) => `recipient:${index}:table:${rows.find((row) => row.index === index)?.tableId ?? -1}`);
  return {
    status,
    reason: conflictKind ?? (rejected ? "no-valid-recipient-rows" : "recipient-allocation-valid"),
    rowDecisions,
    keptIndexes,
    excludedIndexes,
    duplicateGroups,
    tableNormalized,
    rejected,
    totalAmount,
    fundingReference: funding,
    conflictKind,
    evidenceIds,
  };
}

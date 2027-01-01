/**
 * D-03 v2.2.3 — 강화 판정기 (EXT-V222-13·14·15·08·16·17·18).
 *
 * 기존 평가기(`indrev-v221-adv/adv-evaluate.mjs`, `indrev-v222-adv/adv-v222-evaluate.mjs`,
 * `v222-enhanced-eval/enhanced-eval.mjs`)는 한 바이트도 수정하지 않고, 그 위에 새 판본을 세운다.
 *
 * 이 판정기가 강화한 것 —
 *   ① 상태 5분류(observe-strict.mjs)로 키 없음·undefined·null·값·자료형 불일치를 구분한다.
 *   ② 기대 키 레지스트리(`KNOWN_KEYS`)에 없는 키는 **건너뛰지 않고 무효**로 만든다(미대체 레거시 키 차단).
 *   ③ 시험 종류를 양성(positive)·음성(negative)·혼합(mixed)으로 분리한다 — 금지 문자열만 있는
 *      시험은 "오염 배제"만 검증한 것이고 정상정보 보존을 검증한 것이 아니다.
 *   ④ 실제 수행된 유효 단언이 0건인 시험은 무효(INVALID)다.
 *   ⑤ 대상자 행을 이름뿐 아니라 주식 수·배정금액·역할·합계까지 객체 단위로 비교한다(EXT-V222-08).
 */
import { STATE, FIELD_PATHS, OPTIONAL_OMITTED_WHEN_NULL, readPath } from "./observe-strict.mjs";

export const KNOWN_KEYS = new Set([
  "id", "area", "goal", "kind", "doc", "fixtureZip", "receipt", "note",
  "expect", "requirePresent", "convIn", "exactReason", "forbidReasonSubstrings",
  "reasonIncludes", "reasonExcludes", "recipientsExact", "recipientsForbiddenSubstrings",
  "recipientRowsExact", "recipientRowCount", "recipientAmountSum", "consistency",
  // 관측 전용(판정 아님)
  "record",
]);

/** 레거시(적대 38·적대 41·강화 42) 기대 키 → v2.2.3 판정 키. 대응이 없으면 null(무효). */
export const LEGACY_KEY_MAP = Object.freeze({
  id: "id", area: "area", goal: "goal", doc: "doc", fixtureZip: "fixtureZip", note: "note", kind: "kind",
  expect: "expect",
  convIn: "convIn",
  withdrawalReasonIncludes: "reasonIncludes",
  withdrawalReasonExcludes: "reasonExcludes",
  withdrawalReasonExact: "exactReason",
  exactReason: "exactReason",
  forbidReasonSubstrings: "forbidReasonSubstrings",
  recipientsExact: "recipientsExact",
  recipientsExcludeContains: "recipientsForbiddenSubstrings",
  forbidRecipientSubstrings: "recipientsForbiddenSubstrings",
  consistency: "consistency",
  record: "record",
});

const isPlainObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const je = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const normalizeReason = (value) => String(value ?? "")
  .replace(/^[\s:：\-·•]+/, "").replace(/\s+/g, " ").replace(/[.。]+$/, "").trim();

const POSITIVE_KEYS = ["expect", "convIn", "exactReason", "recipientsExact", "recipientRowsExact", "recipientRowCount", "recipientAmountSum"];
const NEGATIVE_KEYS = ["forbidReasonSubstrings", "reasonExcludes", "recipientsForbiddenSubstrings"];

export function classifyKind(c) {
  if (c.kind === "observation") return "observation";
  const hasPos = POSITIVE_KEYS.some((k) => c[k] !== undefined && !(k === "expect" && Object.keys(c.expect ?? {}).length === 0));
  const hasNeg = NEGATIVE_KEYS.some((k) => Array.isArray(c[k]) && c[k].length > 0);
  if (c.kind === "positive" || c.kind === "negative" || c.kind === "mixed") return c.kind;
  if (hasPos && hasNeg) return "mixed";
  if (hasPos) return "positive";
  if (hasNeg) return "negative";
  return "invalid";
}

/**
 * 한 케이스를 판정한다.
 * @returns {{status: "pass"|"fail"|"invalid"|"observation", kind: string, fails: string[], invalid: string[], checks: string[], effectiveAssertions: number}}
 */
export function evaluateCaseV223(obs, c) {
  const kind = classifyKind(c);
  const unknownKeys = Object.keys(c).filter((k) => !KNOWN_KEYS.has(k) && !k.startsWith("__"));
  if (kind === "observation") {
    return { status: "observation", kind, fails: [], invalid: [], checks: [], effectiveAssertions: 0 };
  }
  if (unknownKeys.length > 0) {
    return { status: "invalid", kind, fails: [], invalid: [`알 수 없는 기대 키(미대체 레거시 키): ${unknownKeys.join(", ")}`], checks: [], effectiveAssertions: 0 };
  }
  if (kind === "invalid") {
    return { status: "invalid", kind, fails: [], invalid: ["빈 기대 — 유효한 단언이 하나도 없다"], checks: [], effectiveAssertions: 0 };
  }
  const fails = [];
  const invalid = [];
  const checks = [];
  let effective = 0;
  const fields = obs.fields;
  const root = obs.root;

  const fieldOf = (name) => {
    const f = fields[name];
    if (!f) return { state: STATE.MISSING, value: undefined, type: "unknown-field", path: "__unknown__" };
    return f;
  };

  // ── expect: 값·상태·자료형 ────────────────────────────────────────────
  for (const [key, expected] of Object.entries(c.expect ?? {})) {
    checks.push(`expect:${key}`);
    effective += 1;
    const f = fieldOf(key);
    if (f.path === "__unknown__") { invalid.push(`관측 경로 미정의 필드: ${key}`); continue; }
    const optionalOmitted = OPTIONAL_OMITTED_WHEN_NULL.has(f.path) && f.state === STATE.MISSING;
    if (isPlainObject(expected)) {
      if (f.state !== STATE.VALUE) { fails.push(`${key}: 기대 객체인데 상태 ${f.state}`); continue; }
      for (const [sub, subValue] of Object.entries(expected)) {
        const subPath = `${f.path}.${sub}`;
        const sf = readPath(root, subPath);
        checks.push(`expect:${key}.${sub}`);
        if (subValue === null) {
          if (sf.state !== STATE.NULL && !(OPTIONAL_OMITTED_WHEN_NULL.has(subPath) && sf.state === STATE.MISSING)) {
            fails.push(`${key}.${sub}: expected null 상태 PRESENT_NULL, got ${sf.state}(${JSON.stringify(sf.value)})`);
          }
          continue;
        }
        if (sf.state !== STATE.VALUE) { fails.push(`${key}.${sub}: 상태 ${sf.state}`); continue; }
        if (!je(sf.value, subValue)) fails.push(`${key}.${sub}: expected ${JSON.stringify(subValue)} got ${JSON.stringify(sf.value)}`);
      }
      continue;
    }
    if (expected === null) {
      if (f.state === STATE.NULL) continue;
      if (optionalOmitted) continue;
      fails.push(`${key}: expected null 상태 PRESENT_NULL, got ${f.state}(${JSON.stringify(f.value)})`);
      continue;
    }
    if (f.state !== STATE.VALUE) {
      fails.push(`${key}: 상태 ${f.state} (기대 ${JSON.stringify(expected)})`);
      continue;
    }
    const expectedType = Array.isArray(expected) ? "array" : typeof expected;
    if (f.type !== expectedType) {
      fails.push(`${key}: INVALID_TYPE 기대 ${expectedType} 관측 ${f.type}`);
      continue;
    }
    if (!je(f.value, expected)) fails.push(`${key}: expected ${JSON.stringify(expected)} got ${JSON.stringify(f.value)}`);
  }

  // ── requirePresent: 필수 필드 존재성 ─────────────────────────────────
  for (const name of [].concat(c.requirePresent ?? [])) {
    checks.push(`present:${name}`);
    effective += 1;
    const f = fieldOf(name);
    if (f.state === STATE.MISSING || f.state === STATE.UNDEFINED) fails.push(`${name}: 필수 필드 상태 ${f.state}`);
  }

  if (c.convIn !== undefined) {
    checks.push(`convIn:${JSON.stringify(c.convIn)}`);
    effective += 1;
    const f = fieldOf("conv");
    if (f.state === STATE.MISSING || f.state === STATE.UNDEFINED) {
      fails.push(`conv: 상태 ${f.state} (허용값 ${JSON.stringify(c.convIn)})`);
    } else if (!c.convIn.some((v) => je(f.value, v))) {
      fails.push(`conv: expected one of ${JSON.stringify(c.convIn)} got ${JSON.stringify(f.value)}`);
    }
  }

  if (c.exactReason !== undefined) {
    checks.push("exactReason");
    effective += 1;
    const f = fieldOf("withdrawalReason");
    if (f.state === STATE.MISSING || f.state === STATE.UNDEFINED || f.state === STATE.NULL) {
      fails.push(`withdrawalReason: 상태 ${f.state} — 전체 문자열 기대 ${JSON.stringify(c.exactReason)}`);
    } else if (normalizeReason(f.value) !== normalizeReason(c.exactReason)) {
      fails.push(`withdrawalReason: 정규화 전체 불일치 expected ${JSON.stringify(normalizeReason(c.exactReason))} got ${JSON.stringify(normalizeReason(f.value))}`);
    }
  }

  for (const s of [].concat(c.reasonIncludes ?? [])) {
    checks.push(`reasonIncludes:${s}`);
    effective += 1;
    const f = fieldOf("withdrawalReason");
    const text = f.state === STATE.VALUE ? String(f.value) : "";
    if (!text.includes(s)) fails.push(`withdrawalReason: missing ${JSON.stringify(s)} in ${JSON.stringify(f.state === STATE.VALUE ? f.value : null)}`);
  }
  for (const s of [].concat(c.reasonExcludes ?? [])) {
    checks.push(`reasonExcludes:${s}`);
    effective += 1;
    const f = fieldOf("withdrawalReason");
    const text = f.state === STATE.VALUE ? String(f.value) : "";
    if (text.includes(s)) fails.push(`withdrawalReason: contains forbidden ${JSON.stringify(s)}`);
  }
  for (const s of [].concat(c.forbidReasonSubstrings ?? [])) {
    checks.push(`forbidReasonSubstrings:${s}`);
    effective += 1;
    const f = fieldOf("withdrawalReason");
    const text = f.state === STATE.VALUE ? String(f.value) : "";
    if (text.includes(s)) fails.push(`withdrawalReason: 금지 문자열 혼입 ${JSON.stringify(s)} → ${JSON.stringify(f.value)}`);
  }

  // ── 대상자: 이름 배열 + 행 객체 단위(EXT-V222-08) ────────────────────
  const rows = obs.recipientRows;
  if (c.recipientsExact !== undefined) {
    checks.push("recipientsExact");
    effective += 1;
    if (rows.state !== STATE.VALUE) {
      fails.push(`recipientDetails: 상태 ${rows.state}`);
    } else {
      const names = rows.rows.map((r) => (r.name.state === STATE.VALUE ? r.name.value : null));
      if (!je(names, c.recipientsExact)) fails.push(`recipients: expected ${JSON.stringify(c.recipientsExact)} got ${JSON.stringify(names)}`);
    }
  }
  for (const bad of [].concat(c.recipientsForbiddenSubstrings ?? [])) {
    checks.push(`recipientsForbiddenSubstrings:${bad}`);
    effective += 1;
    if (rows.state === STATE.VALUE) {
      const hit = rows.rows.find((r) => r.name.state === STATE.VALUE && String(r.name.value).includes(bad));
      if (hit) fails.push(`recipients: 금지 부분문자열 ${JSON.stringify(bad)} → ${JSON.stringify(hit.name.value)}`);
    }
  }
  if (c.recipientRowCount !== undefined) {
    checks.push("recipientRowCount");
    effective += 1;
    const n = rows.state === STATE.VALUE ? rows.rows.length : -1;
    if (n !== c.recipientRowCount) fails.push(`recipientDetails: 기대 행 ${c.recipientRowCount} 관측 ${n}`);
  }
  if (c.recipientAmountSum !== undefined) {
    checks.push("recipientAmountSum");
    effective += 1;
    const sum = rows.state === STATE.VALUE
      ? rows.rows.reduce((t, r) => t + (r.investmentAmount.state === STATE.VALUE && typeof r.investmentAmount.value === "number" ? r.investmentAmount.value : 0), 0)
      : -1;
    if (sum !== c.recipientAmountSum) fails.push(`recipientAmountSum: 기대 ${c.recipientAmountSum} 관측 ${sum}`);
  }
  if (c.recipientRowsExact !== undefined) {
    checks.push("recipientRowsExact");
    effective += 1;
    if (rows.state !== STATE.VALUE) {
      fails.push(`recipientDetails: 상태 ${rows.state}`);
    } else if (rows.rows.length !== c.recipientRowsExact.length) {
      fails.push(`recipientRows: 기대 ${c.recipientRowsExact.length}행 관측 ${rows.rows.length}행`);
    } else {
      c.recipientRowsExact.forEach((want, i) => {
        const got = rows.rows[i];
        for (const [key, wantValue] of Object.entries(want)) {
          const cell = got[key];
          if (!cell) { fails.push(`recipient[${i}].${key}: 관측 경로 없음`); continue; }
          if (wantValue === null) {
            if (cell.state !== STATE.NULL && cell.state !== STATE.MISSING) fails.push(`recipient[${i}].${key}: expected null, got ${cell.state}(${JSON.stringify(cell.value)})`);
            continue;
          }
          if (cell.state !== STATE.VALUE) { fails.push(`recipient[${i}].${key}: 상태 ${cell.state} (기대 ${JSON.stringify(wantValue)})`); continue; }
          if (!je(cell.value, wantValue)) fails.push(`recipient[${i}].${key}: expected ${JSON.stringify(wantValue)} got ${JSON.stringify(cell.value)}`);
        }
        // 역할 라벨(머리글)이 이름으로 승격되지 않았는지 — 이름 셀이 비어 있으면 실패.
        if (got.name.state !== STATE.VALUE || String(got.name.value).trim().length === 0) fails.push(`recipient[${i}].name: 상태 ${got.name.state}`);
      });
    }
  }

  if (c.consistency !== undefined) {
    if (c.consistency === "mergerPublicNotApplied") {
      checks.push("consistency:mergerPublicNotApplied");
      effective += 1;
      const post = fieldOf("postMerger");
      const ma = fieldOf("mergerAdjustment");
      const notApplied = post.state === STATE.NULL || post.state === STATE.MISSING;
      const rowsVal = ma.state === STATE.VALUE ? readPath(root, "structured.mergerAdjustment.rows") : null;
      const rowCount = rowsVal && rowsVal.state === STATE.VALUE && Array.isArray(rowsVal.value) ? rowsVal.value.length : 0;
      if (notApplied && rowCount > 0) {
        fails.push(`consistency: postMergerAdjustment 미적용(${post.state})인데 공개 mergerAdjustment 가 ${rowCount}행 노출`);
      }
    } else {
      invalid.push(`unknown consistency check: ${c.consistency}`);
    }
  }

  if (effective === 0) {
    return { status: "invalid", kind, fails: [], invalid: ["실제 수행된 유효 단언 0건"], checks, effectiveAssertions: 0 };
  }
  if (invalid.length > 0) return { status: "invalid", kind, fails, invalid, checks, effectiveAssertions: effective };
  return { status: fails.length === 0 ? "pass" : "fail", kind, fails, invalid: [], checks, effectiveAssertions: effective };
}

/** 실패의 심각도 — FAIL→FAIL 비교에서 ‘악화’를 가르기 위한 분류(금융정보 손실 순). */
export function failureSeverity(failLine) {
  const line = String(failLine);
  if (/^consistency:/.test(line)) return 1;
  if (/(contains forbidden|금지 부분문자열|forbidden|혼입)/.test(line)) return 1;
  if (/(: 상태 (MISSING|PRESENT_UNDEFINED|PRESENT_NULL)|missing |상태 PRESENT_NULL|상태 MISSING|expected null)/.test(line)) return 2; // 기대값 손실
  if (/(expected .* got |불일치|expected one of)/.test(line)) return 3; // 다른 값(오확정·오환산)
  return 2;
}

export function maxSeverity(fails) {
  return (fails ?? []).reduce((m, f) => Math.max(m, failureSeverity(f)), 0);
}

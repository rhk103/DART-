/**
 * EXT-V2-07 + V2-E03·E04·E05·E06 — 실문서 3건의 형제 필드·복합 객체 오염 전수 감사.
 *
 * 입력: 설계 v2 `ext-g02-real3-fullfields.json`(v2.1 실측, 기존 증거) + 원문 zip 줄 검색(파싱 없이 unzip만).
 * 산출:
 *  - v2.1 출력 객체의 실제 키 이름과 오염 필드 전체 목록(`subsequentContext` vs `subsidiaryContext` 포함)
 *  - V2-E03 treasuryBondAcquisition 구성요소(issueRound·bondName) 출처 줄
 *  - V2-E04 conversionExercise.claimant · treasuryBondSale.buyers.name · corporateEntities 중복 키
 *  - V2-E05 isWithdrawal=false vs withdrawalReason, issuanceResult.status="청약초과" 근거
 *  - V2-E06 invariants=[] 범위
 *
 * 실행: node v2-07-sibling-audit.mjs [out.json]
 */
import { writeFileSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const FULLFIELDS = "/workspace/downloads/dart-main-d03-g1-g5-design-v2-20261225/probes/results/ext-g02-real3-fullfields.json";
const RAW_DIR = "/workspace/downloads/dart-constitution-audit-20261221/track-163003-b/raw-stage1";
const OUT = process.argv[2] ?? new URL("../results/ext-v2-07-e03-e06-sibling-audit.json", import.meta.url).pathname;

const lib = await import(pathToFileURL(IMMUTABLE).href);
const ff = JSON.parse(readFileSync(FULLFIELDS, "utf8"));

const KEY_AUDIT = {};
for (const [rcept, r] of Object.entries(ff.docs)) {
  const s = r.structured ?? {};
  const keys = Object.keys(s);
  const nonNull = keys.filter((k) => {
    const v = s[k];
    if (v === null || v === undefined) return false;
    if (Array.isArray(v)) return v.length > 0;
    if (typeof v === "object") return Object.keys(v).length > 0;
    return true;
  });
  KEY_AUDIT[rcept] = {
    keyCount: keys.length,
    keys,
    nonNullCount: nonNull.length,
    nonNullKeys: nonNull,
    hasSubsequentContextKey: Object.prototype.hasOwnProperty.call(s, "subsequentContext"),
    hasSubsidiaryContextKey: Object.prototype.hasOwnProperty.call(s, "subsidiaryContext"),
    subsidiaryContextValue: s.subsidiaryContext ?? null,
    subsequentContextValue: s.subsequentContext ?? null,
  };
}

const presentKeyCounts = {
  subsequentContext: Object.values(KEY_AUDIT).filter((k) => k.hasSubsequentContextKey).length,
  subsidiaryContext: Object.values(KEY_AUDIT).filter((k) => k.hasSubsidiaryContextKey).length,
};

// 알려진 오염 필드(EXT-G02 8종 + EXT-V2-07 추가 목록)의 값 요약
const CONTAMINATION_OBSERVED = {};
for (const [rcept, r] of Object.entries(ff.docs)) {
  const s = r.structured ?? {};
  const ce = s.conversionExercise ?? {};
  const tba = s.treasuryBondAcquisition ?? {};
  const tbs = s.treasuryBondSale ?? {};
  const corpKeys = Object.keys(s.corporateEntities ?? {});
  const punctuationDup = corpKeys.filter((k) => /[.,]$/.test(k) && corpKeys.includes(k.replace(/[.,]$/, "")));
  CONTAMINATION_OBSERVED[rcept] = {
    issuanceMethod: s.issuanceMethod ?? null,
    issueRound: s.issueRound ?? null,
    exactIssuanceName: s.exactIssuanceName ?? null,
    paymentDate: s.paymentDate ?? null,
    disposalDate: s.disposalDate ?? null,
    callOption: s.callOption ? {
      hasCallOption: s.callOption.hasCallOption ?? null,
      limitRate: s.callOption.limitRate ?? null,
      maxAmount: s.callOption.maxAmount ?? null,
      issuerCallOptionHead: String(s.callOption.issuerCallOption ?? "").slice(0, 80),
    } : null,
    corporateEntitiesCount: corpKeys.length,
    corporateEntitiesKeysSample: corpKeys.slice(0, 8),
    shareCancellation: s.shareCancellation ?? null,
    treasuryBondAcquisition: { issueRound: tba.issueRound ?? null, bondName: tba.bondName ?? null },
    treasuryBondSale: {
      issueRound: tbs.issueRound ?? null,
      bondName: tbs.bondName ?? null,
      buyers: (tbs.buyers ?? []).map((b) => ({ name: b?.name ?? null })),
      saleAmount: tbs.saleAmount ?? null,
      conversionPrice: tbs.conversionPrice ?? null,
    },
    underlyingIssue: s.underlyingIssue ?? null,
    subsidiaryContext: s.subsidiaryContext ?? null,
    withdrawalReasonHead: String(s.withdrawalReason ?? "").slice(0, 100),
    conversionExerciseClaimant: ce.claimant ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalTarget: s.withdrawalTarget ?? null,
    issuanceResultStatus: s.issuanceResult?.status ?? null,
    issuanceResultPlannedAmount: s.issuanceResult?.plannedAmount ?? null,
    issuanceResultSubscriptionRate: s.issuanceResult?.subscriptionRate ?? null,
    invariants: s.invariants ?? [],
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    fundingAmount: s.fundingAmount ?? null,
  };
}

// ── 원문 줄 검색(파싱 없이 unzip만 — 빠름, 잘림 없음) ──
const ORIGINAL_LINE_HITS = {};
for (const rcept of Object.keys(ff.docs)) {
  const txt = lib.parseDocumentZip(readFileSync(`${RAW_DIR}/${rcept}.zip`), rcept);
  const lines = String(txt).split(/\r?\n/);
  const hits = (needle, max = 3) => {
    const out = [];
    for (let i = 0; i < lines.length && out.length < max; i += 1) {
      if (lines[i].includes(needle)) out.push({ line: i, text: String(lines[i]).slice(0, 400) });
    }
    return { needle, shown: out.length, hits: out };
  };
  ORIGINAL_LINE_HITS[rcept] = {
    totalLines: lines.length,
    tba_bondName_EB: hits("제1회 무기명식 무보증 교환사채"),
    tba_bondName_CB: hits("제1회 무기명식 무보증 사모 전환사채"),
    round_317: hits("317회"),
    round_320: hits("320회"),
    claimant_sentence: hits("SK㈜의 책임입니다"),
    claimant_generic: hits("책임입니다"),
    buyer_phrase_1: hits("가 보장매도자에게 정산금액이"),
    buyer_phrase_2: hits("(SK(주))의 주식보유 현황"),
    strada_punct: hits("Strada Holdco L.P."),
    strada_nopunct: hits("Strada Holdco L.P"),
    jang_yongho: hits("장용호"),
    subscription_excess: hits("청약초과"),
    subscription_excess_generic: hits("청약 초과"),
    withdrawal_reason_phrase: hits("과태료"),
  };
}

const out = {
  note: "EXT-V2-07 + V2-E03·E04·E05·E06 실문서 3건 형제 필드·복합 객체 감사 (기존 fullfields JSON + 원문 줄 검색).",
  source: { fullfields: FULLFIELDS, rawDir: RAW_DIR },
  keyNames: {
    perDoc: KEY_AUDIT,
    presenceCounts: presentKeyCounts,
    conclusion: presentKeyCounts.subsidiaryContext === 3 && presentKeyCounts.subsequentContext === 0
      ? "실제 v2.1 출력 키는 subsidiaryContext 3/3, subsequentContext 0/3 — 00 요약의 subsequentContext 표기는 키 이름 오기다(11 보고서의 subsidiaryContext 가 맞다)."
      : "키 존재 수가 예상(3/0)과 다르다 — 재확인 필요",
  },
  contamination: CONTAMINATION_OBSERVED,
  originalLineHits: ORIGINAL_LINE_HITS,
  findings: {
    E03: Object.entries(CONTAMINATION_OBSERVED).map(([r, c]) => ({ rcept: r, issueRound: c.issueRound, treasuryBondAcquisition: c.treasuryBondAcquisition, mismatch: c.treasuryBondAcquisition.issueRound !== null && c.treasuryBondAcquisition.bondName !== null && !String(c.treasuryBondAcquisition.bondName).includes(String(c.treasuryBondAcquisition.issueRound).replace("회", "회")) })),
    E04: Object.entries(CONTAMINATION_OBSERVED).map(([r, c]) => ({
      rcept: r,
      claimant: c.conversionExerciseClaimant,
      buyerNames: c.treasuryBondSale.buyers.map((b) => b.name),
      corporateEntityPunctuationDup: (c.corporateEntitiesKeysSample ?? []),
      corporateEntitiesCount: c.corporateEntitiesCount,
    })),
    E05: Object.entries(CONTAMINATION_OBSERVED).map(([r, c]) => ({
      rcept: r, isWithdrawal: c.isWithdrawal, withdrawalTarget: c.withdrawalTarget,
      withdrawalReasonPresent: Boolean(c.withdrawalReasonHead), issuanceResultStatus: c.issuanceResultStatus,
      issuanceResultPlannedAmount: c.issuanceResultPlannedAmount, issuanceResultSubscriptionRate: c.issuanceResultSubscriptionRate,
    })),
    E06: Object.entries(CONTAMINATION_OBSERVED).map(([r, c]) => ({ rcept: r, invariants: c.invariants })),
  },
};
writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log("presenceCounts", JSON.stringify(presentKeyCounts));
console.log("findings.E03", JSON.stringify(out.findings.E03));
console.log("findings.E05", JSON.stringify(out.findings.E05));
console.log("written", OUT);

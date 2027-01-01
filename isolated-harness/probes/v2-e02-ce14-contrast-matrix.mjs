/**
 * V2-E02 — CE-14 금액 오염 최소 대조 행렬 (읽기 전용 + 하네스 입력).
 *
 * 차원: 현재 구조표 유무(있음/없음) × 현재 표지 위치(앞/뒤) × 과거 인용(있음/없음) = 6종.
 * 모든 경우에 다음이 유지되는지 검증:
 *   현재 사건 = 제10회 BW / issueRound=10회 / exactIssuanceName=제10회 …신주인수권부사채 /
 *   fundingAmount=100,000,000,000 / issuePrice=null / newShares=null
 * 추가: 과거 인용의 금액(50B→90B) 또는 회차(8회→9회)만 바꿔도 현재 결과가 변하지 않아야 한다(불변성).
 *
 * 실행: node v2-e02-ce14-contrast-matrix.mjs [out.json]
 */
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { mk, table, DEBT_TITLE, HOST_TAIL } from "../inputs/helpers.mjs";

const IMMUTABLE = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
const OUT = process.argv[2] ?? new URL("../results/ext-v2-e02-ce14-contrast-matrix.json", import.meta.url).pathname;
const lib = await import(pathToFileURL(IMMUTABLE).href);

const STRUCT = table([["사채의 종류", "제10회 무기명식 이권부 무보증 신주인수권부사채"], ["사채의 권면총액 (원)", "100,000,000,000"]]);
const HOST_COVER = "<P>모집 또는 매출 증권의 종류 및 수 : 제10회 무기명식 이권부 무보증 신주인수권부사채</P><P>모집 또는 매출총액 : 100,000,000,000</P>";
const cited = ({ round = 8, amount = "50,000,000,000" } = {}) => `<P>'증권신고서(지분증권)' (2023.05.08)</P><P>모집 또는 매출 증권의 종류 및 수 : 제${round}회 무기명식 이권부 무보증 전환사채</P><P>모집 또는 매출총액 : ${amount}</P>`;

const combos = [
  { id: "M1_struct_coverFront_cited", struct: true, coverPos: "앞", cited: true, doc: mk(`${DEBT_TITLE}${STRUCT}${HOST_COVER}${cited()}${HOST_TAIL}`) },
  { id: "M2_struct_coverBack_cited", struct: true, coverPos: "뒤", cited: true, doc: mk(`${DEBT_TITLE}${STRUCT}${cited()}${HOST_TAIL}${HOST_COVER}`) },
  { id: "M3_noStruct_coverFront_cited", struct: false, coverPos: "앞", cited: true, doc: mk(`${DEBT_TITLE}${HOST_COVER}${cited()}${HOST_TAIL}`) },
  { id: "M4_noStruct_coverBack_cited", struct: false, coverPos: "뒤", cited: true, doc: mk(`${DEBT_TITLE}${cited()}${HOST_TAIL}${HOST_COVER}`) },
  { id: "M5_struct_coverFront_noCited", struct: true, coverPos: "앞", cited: false, doc: mk(`${DEBT_TITLE}${STRUCT}${HOST_COVER}${HOST_TAIL}`) },
  { id: "M6_noStruct_coverFront_noCited", struct: false, coverPos: "앞", cited: false, doc: mk(`${DEBT_TITLE}${HOST_COVER}${HOST_TAIL}`) },
];

function obs(doc) {
  const parsed = lib.parseReportDocumentHtml(doc, "20261231000001");
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed.structured ?? {};
  const a = sem.attribution ?? {};
  return {
    form: a.declaredForm ?? null, B: a.currentBusinessEvent ?? null, C: a.targetSecurity ?? null, app: a.applicability ?? null,
    cover: a.coverSecuritiesText ?? null,
    state: sem.resolution?.state ?? null,
    issueRound: s.issueRound ?? null,
    exactIssuanceName: s.exactIssuanceName ?? null,
    funding: s.fundingAmount ?? null,
    issue: s.issuePrice ?? null,
    shares: s.newShares ?? null,
    spanCount: (a.forbiddenSpans ?? []).length,
  };
}

function isCurrentEventExpected(o) {
  return o.issueRound === "10회"
    && typeof o.exactIssuanceName === "string" && o.exactIssuanceName.includes("제10회") && o.exactIssuanceName.includes("신주인수권부사채")
    && o.funding === 100000000000 && o.issue === null && o.shares === null;
}

const out = {
  note: "V2-E02 — CE-14 금액 오염 최소 대조 행렬(6종) + 과거 인용 변경 불변성. v2.1 iso dist 실측.",
  distSha256: "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904",
  expectedCurrent: { issueRound: "10회", exactIssuanceName: "제10회 …신주인수권부사채", funding: 100000000000, issue: null, shares: null },
  matrix: {},
  invariance: {},
};

for (const c of combos) {
  const o = obs(c.doc);
  out.matrix[c.id] = { struct: c.struct, coverPos: c.coverPos, cited: c.cited, ...o, matchesCurrentEventExpected: isCurrentEventExpected(o) };
  console.log(c.id, JSON.stringify({ ...o, ok: isCurrentEventExpected(o) }));
}

// 불변성: 기준 M1(구조표 있음·표지 앞·인용 있음) 에서 과거 인용만 바꿈
const baseDoc = combos[0].doc;
const baseObs = out.matrix.M1_struct_coverFront_cited;
const mutations = [
  { id: "cited_amount_90B", doc: mk(`${DEBT_TITLE}${STRUCT}${HOST_COVER}${cited({ amount: "90,000,000,000" })}${HOST_TAIL}`) },
  { id: "cited_round_9", doc: mk(`${DEBT_TITLE}${STRUCT}${HOST_COVER}${cited({ round: 9 })}${HOST_TAIL}`) },
  { id: "cited_round_12_amount_120B", doc: mk(`${DEBT_TITLE}${STRUCT}${HOST_COVER}${cited({ round: 12, amount: "120,000,000,000" })}${HOST_TAIL}`) },
];
const compareFields = ["form", "B", "C", "app", "cover", "state", "issueRound", "exactIssuanceName", "funding", "issue", "shares", "spanCount"];
for (const m of mutations) {
  const o = obs(m.doc);
  const changed = compareFields.filter((f) => o[f] !== baseObs[f]);
  out.invariance[m.id] = { observed: o, changedFields: changed, invariantHolds: changed.length === 0 };
  console.log("invariance", m.id, "changed:", JSON.stringify(changed));
}

out.summary = {
  matrixMatches: combos.filter((c) => out.matrix[c.id].matchesCurrentEventExpected).map((c) => c.id),
  matrixFailures: combos.filter((c) => !out.matrix[c.id].matchesCurrentEventExpected).map((c) => c.id),
  invarianceHolds: Object.values(out.invariance).every((v) => v.invariantHolds),
};

writeFileSync(OUT, `${JSON.stringify(out, null, 1)}\n`);
console.log("summary", JSON.stringify(out.summary));
console.log("written", OUT);

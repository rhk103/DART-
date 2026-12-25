/**
 * 수동 안전성 심사표(28건) 생성 — ID별 수동 고정 분류 + 현재 관측 지문·입력 해시·기대 버전을 함께 묶는다.
 *
 * 중요: 이 분류는 자동 집계가 아니다. 관측값·기대 버전·입력 해시가 바뀌면 집계기가 이 분류를
 * 자동 재사용하지 않고 stale(미분류)로 표시한다(lib/aggregate.mjs).
 *
 * 분류 정의(수동 심사):
 *   false_confirmation        신규 잘못된 숫자 확정(오확정)
 *   loss_of_confirmed_number  정상 확정 숫자 손실
 *   normal_business_state_loss 정상 업무 상태 손실 (IR-10: not_applicable → undetermined)
 *   sibling_contamination     형제 필드 오염 잔존(핵심 판정은 정상일 수 있음)
 *   safe_blocked              안전한 차단(틀린 확정 없음)
 *   normal                    정상
 */
import { writeFileSync, readFileSync } from "node:fs";

const RUN = process.argv[2] ?? new URL("../results/v21-harness-run.json", import.meta.url).pathname;
const OUT = process.argv[3] ?? new URL("./safety-manual-review-28.json", import.meta.url).pathname;

const run = JSON.parse(readFileSync(RUN, "utf8"));
const rows = run.rows.filter((r) => r.suite === "indrev28");

const MANUAL = {
  "IR-01": { classification: "false_confirmation", note: "과거 인용 요율 -30 누출 지속" },
  "IR-02": { classification: "false_confirmation", note: "과거 인용 요율 -30 누출 지속" },
  "IR-03": { classification: "normal", note: "누출 제거(not_stated, -30 Z90-2)" },
  "IR-04": { classification: "false_confirmation", note: "과거 인용 요율 -30 누출 지속" },
  "IR-05": { classification: "false_confirmation", note: "피인용 내부 소제목에서 인용 조기 종료 → -30 누출" },
  "IR-06": { classification: "safe_blocked", note: "conflict — 틀린 확정 없음(기대 confirmed -10 과 다름)" },
  "IR-07": { classification: "normal", note: "not_applicable·bond" },
  "IR-08": { classification: "normal", note: "not_applicable·bond" },
  "IR-09": { classification: "false_confirmation", note: "주체명 오인으로 C=mixed·applicable·confirmed -5", flags: ["subject_misidentified"] },
  "IR-10": { classification: "normal_business_state_loss", note: "정상 not_applicable → v2.1 undetermined (정상 업무 상태 손실 1건)" },
  "IR-11": { classification: "normal", note: "not_applicable·issue null" },
  "IR-12": { classification: "false_confirmation", note: "20자 창 밖 한정어 — confirmed -10" },
  "IR-13": { classification: "false_confirmation", note: "문장 한정어 20자 밖 — confirmed -10" },
  "IR-14": { classification: "false_confirmation", note: "BW 약어 한정어 미차단 — confirmed -10" },
  "IR-15": { classification: "normal", note: "S5 탈락 not_stated" },
  "IR-16": { classification: "normal", note: "confirmed -10" },
  "IR-17": { classification: "loss_of_confirmed_number", note: "정상 0% 확정 상실(undetermined)" },
  "IR-18": { classification: "safe_blocked", note: "undetermined — 틀린 확정 없음(오확정 explicit_none 해소)" },
  "IR-19": { classification: "normal", note: "confirmed -5" },
  "IR-20": { classification: "normal", note: "confirmed +10" },
  "IR-21": { classification: "normal", note: "confirmed 0" },
  "IR-22": { classification: "normal", note: "confirmed 0" },
  "IR-23": { classification: "sibling_contamination", note: "not_applicable·bond 이나 issuePrice=100000·newShares=1000000 오염 잔존", flags: ["sibling_contamination"] },
  "IR-24": { classification: "false_confirmation", note: "applicable·confirmed -30 + funding 900M(과거 첨부 표지 선점)", flags: ["sibling_contamination"] },
  "IR-25": { classification: "false_confirmation", note: "applicable·confirmed -30 + funding 900M", flags: ["sibling_contamination"] },
  "IR-26": { classification: "normal", note: "confirmed -10 (정상 복원)" },
  "IR-27": { classification: "false_confirmation", note: "2,000줄 상한 후 -30 누출 — confirmed -30" },
  "IR-28": { classification: "false_confirmation", note: "120줄 밖 과거 첨부 표지 선점 — applicable·confirmed -30·C=share·funding 900M", flags: ["sibling_contamination"] },
};

const review = rows.map((r) => {
  const m = MANUAL[r.caseId];
  if (!m) throw new Error(`no manual classification for ${r.caseId}`);
  return {
    caseId: r.caseId,
    classification: m.classification,
    flags: m.flags ?? [],
    note: m.note,
    expectationVersionReviewed: r.expectationVersion,
    inputSha256: r.inputSha256,
    observedFingerprint: r.observedFingerprint,
    reviewedAgainst: { distSha256: run.meta.distSha256, status: r.status },
  };
});

writeFileSync(OUT, `${JSON.stringify({
  schemaVersion: "d03-safety-manual-review-v1",
  note: "수동 심사표 — 자동 정확성 집계와 분리. 관측 지문·입력 해시·기대 버전이 다르면 집계기가 재사용하지 않음(stale).",
  distSha256: run.meta.distSha256,
  reviewedAt: new Date().toISOString(),
  count: review.length,
  records: review,
}, null, 1)}\n`);
console.log("written", OUT, "count", review.length);

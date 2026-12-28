/**
 * D-03 v2.2.8-RC1 변이 정의 확장 (EXT-V228-07 · v8.23 §11.1).
 *
 * 기존 v228 변이 목록(기존 19 + M228-01~12)은 동결 원본
 *   /workspace/downloads/d03-v228-impl-20261227/tests/mutations-v228.mjs
 * 를 그대로 import 한다(무수정 보존). 이 파일은 그 위에 RC1 추가 변이만 정의한다.
 *
 * 구분(중요):
 *   - M228-12  : **제품 변이**(telegram.ts `messageChunks("")` → `[]`). 제품의 빈 문자열 청크 계약을 깨는 변이.
 *                PRF-07 의 제품 측 계약(u227: 빈 문자열도 길이 1 청크)을 검증한다.
 *                검수기가 `chunks.length > 0` 로 성공을 오인하는지와는 다른 의미다.
 *   - M228-12S : **검수기 의미 변이**. downstream_verifier_v228rc1.mjs `strictSummaryOutcome` 의 성공 판정
 *                단일 지점을 `chunks.length > 0` 로 바꾼다. 오류 문자열/빈 요약이 모두 청크 1개(길이>0)라
 *                정상 성공으로 오인된다 → 검수기 업무 단언이 FAIL 해야 killed.
 *                (v8.23 §11.1 이 요구한 “오류 문자열/빈 요약을 정상 성공으로 인정하는 검수기 의미 변이”)
 */
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const VERIFIER_PATH = path.join(HERE, "downstream_verifier_v228rc1.mjs");

export const M228_12_CLASSIFICATION = Object.freeze({
  "M228-12": {
    id: "M228-12",
    semanticClass: "product-chunk-contract",
    targetOwnership: "product (artifacts/api-server/src/dart-bot/telegram.ts)",
    mutationIntent: "빈 문자열을 빈 청크 배열로 처리하는 제품 청크 계약 변경",
    whatItProves: "제품 messageChunks(\"\") === [\"\"] 계약(PRF-07)이 변이로 깨질 때 대응 업무 단언이 FAIL",
    addressesAudit: "v8.23 §11.1 — v228 보고의 한계(원래 의도와 의미 불일치) 명시 대상",
  },
  "M228-12S": {
    id: "M228-12S",
    semanticClass: "verifier-success-gate",
    targetOwnership: "verifier (downstream_verifier_v228rc1.mjs strictSummaryOutcome)",
    mutationIntent: "검수기의 성공 판정을 strict 조건 대신 chunks.length > 0 로 바꿔 오류 문자열·빈 요약을 정상 성공으로 오인",
    whatItProves: "검수기 업무 단언이 오류 문자열·빈 요약을 성공으로 오인하지 않는다(PRF-07 판정측). 변이 시 단언이 FAIL 해야 killed",
    addressesAudit: "v8.23 §11.1 — 추가 변이(의미 변이) 필수 검증",
  },
  distinction: "M228-12 는 제품 계약(빈 문자열도 1청크) 변이, M228-12S 는 검수기 판정(chunks.length>0 성공 오인) 변이 — 대상·의도·검출 단언이 다르다. 중복 아님.",
});

/** 검수기 의미 변이 M228-12S — 변이 지점은 strictSummaryOutcome 성공 판정 한 줄. */
export const M228RC1_EXTRA_MUTATIONS = [
  {
    id: "M228-12S",
    kind: "verifier",
    semanticClass: "verifier-success-gate",
    addresses: "EXT-V228-07 · v8.23 §11.1",
    distinguishesFrom: "M228-12 (product-chunk-contract)",
    file: "downstream_verifier_v228rc1.mjs",
    find: "  const success = !nonString && !empty && !errorString && !noChunks && !emptyChunk && !errorChunk;",
    replace: "  const success = Array.isArray(chunks) && chunks.length > 0; // MUTATION M228-12S: 오류 문자열/빈 요약을 chunks.length > 0 으로 정상 성공 오인",
    note: "검수기 의미 변이 — strictSummaryOutcome 성공 판정을 chunks.length > 0 로 (오류 문자열·빈 요약을 정상 성공으로 오인)",
    check: async (ctx) => {
      const mod = ctx.verifierModule;
      if (!mod || typeof mod.strictSummaryOutcome !== "function") return "error:strictSummaryOutcome-missing";
      const chunks = ctx.messageChunks;
      const errorOutcome = mod.strictSummaryOutcome("SUMMARY_ERROR:forced summary failure", chunks);
      const errorOutcome2 = mod.strictSummaryOutcome("Error: forced summary failure", chunks);
      const emptyOutcome = mod.strictSummaryOutcome("", chunks);
      const normalOutcome = mod.strictSummaryOutcome("1. 정상 요약\n2. 정상 요약", chunks);
      return errorOutcome.success === false
        && errorOutcome2.success === false
        && emptyOutcome.success === false
        && normalOutcome.success === true;
    },
  },
];

/** v228 번들의 messageChunks 계약(빈 문자열도 길이 1 청크)과 동등한 기본 청크 함수. */
export const defaultMessageChunks = (text) => [String(text ?? "")];

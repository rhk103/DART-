// D-03 P2-R12-B — EXT-R11-08 시험 전용 preload.
// 가드 프로세스의 최종 결과 객체 직렬화(JSON.stringify)에서 예상하지 못한 예외를 1회 주입한다.
// (COMMIT 성공 응답 이후 결과 조립·직렬화 단계에서 발생하는 예외를 재현 — 가드 코드는 무수정.)
const originalStringify = JSON.stringify;
let thrown = false;
JSON.stringify = function patchedStringify(value, ...rest) {
  if (!thrown && value && typeof value === "object" && !Array.isArray(value)) {
    const isDowngradeFinal = value.mode === "downgrade"
      && value.commitOutcome === "COMMITTED"
      && Object.prototype.hasOwnProperty.call(value, "externalRecheckVerified")
      && Object.prototype.hasOwnProperty.call(value, "order");
    const isRestoreFinal = value.mode === "restore-backup"
      && value.commitOutcome === "COMMITTED"
      && Array.isArray(value.restoredIds)
      && Object.prototype.hasOwnProperty.call(value, "externalRecheck");
    if (isDowngradeFinal || isRestoreFinal) {
      thrown = true;
      const error = new Error("r12b injected unexpected exception while serializing the final result (after confirmed COMMIT)");
      error.code = "R12B_POST_COMMIT_SERIALIZE";
      throw error;
    }
  }
  return originalStringify.call(JSON, value, ...rest);
};

// D-03 P2-R5-G 테스트 하네스 전용 preload — --test-force-exit 미사용을 위해
// 장수명(대기 60초 이상) setTimeout/setInterval 핸들을 unref 한다.
// 이유: dist/app.mjs 가 모듈 로드 시 90초짜리 power-map 일일 자동병합 setTimeout(3524행)과
//       관리자 인증코드 캐시 만료(약 600초) setTimeout 을 생성해, 시험이 끝난 뒤에도
//       프로세스가 수분간 살아 남는다(R4-G 는 --test-force-exit 로 강제 종료했음).
// unref 는 "이 핸들이 이벤트 루프를 붙잡지 않는다"는 뜻일 뿐 타이머를 취소하거나
// 시험을 건너뛰지 않는다 — 프로세스가 60초 이상 살아 있으면 타이머는 그대로 발화한다.
import { appendFileSync } from "node:fs";
const LOG = process.env.R5G_TIMER_UNREF_LOG || "";
const origSetTimeout = global.setTimeout;
const origSetInterval = global.setInterval;
function record(kind, delay) {
  if (!LOG) return;
  try {
    const line = Array.from(new Error().stack.split("\n").slice(2, 6).join(" | ")).length ? new Error().stack.split("\n").slice(2, 5).map((s) => s.trim()).join(" << ") : "";
    appendFileSync(LOG, JSON.stringify({ pid: process.pid, kind, delay, at: new Date().toISOString(), stack: line }) + "\n");
  } catch {}
}
global.setTimeout = function (fn, delay, ...args) {
  const t = origSetTimeout.call(this, fn, delay, ...args);
  if (typeof delay === "number" && delay >= 60000 && t && typeof t.unref === "function") { t.unref(); record("setTimeout", delay); }
  return t;
};
global.setInterval = function (fn, delay, ...args) {
  const t = origSetInterval.call(this, fn, delay, ...args);
  if (typeof delay === "number" && delay >= 60000 && t && typeof t.unref === "function") { t.unref(); record("setInterval", delay); }
  return t;
};

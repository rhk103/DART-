/**
 * 증거 수집기 (잘림 방지 — steering #166279 X07 보완).
 *
 * 기존 설계 v1 `p07-x07-cover-funding.mjs` 는 앞 70줄만 모은 뒤 `slice(0, 60)` 으로 잘라
 * 60~69번째 줄과 70줄 밖의 금액 일치 줄이 사라졌다. 이 수집기는 **줄을 자르지 않는다**
 * (기본 상한도 결과에 `truncated: false` 를 남겨서 실제로 잘렸는지 표시한다).
 */
export function collectLines(lines, predicate, options = {}) {
  const limit = options.limit ?? Number.POSITIVE_INFINITY;
  const out = [];
  let sawMore = false;
  for (let i = 0; i < lines.length; i += 1) {
    const raw = lines[i];
    const text = typeof raw === "string" ? raw : String(raw?.text ?? "");
    if (!predicate(text, i)) continue;
    if (out.length >= limit) { sawMore = true; break; }
    out.push({ line: i, text }); // text 전체 — 자르지 않음
  }
  return { lines: out, truncated: sawMore, totalScanned: lines.length };
}

export function lineHits(lines, needle) {
  const res = collectLines(lines, (t) => t.includes(needle));
  return { needle, count: res.lines.length, hits: res.lines, truncated: res.truncated };
}

export function lineHitsRegex(lines, regex) {
  const res = collectLines(lines, (t) => regex.test(t));
  return { pattern: String(regex), count: res.lines.length, hits: res.lines, truncated: res.truncated };
}

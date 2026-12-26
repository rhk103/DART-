/**
 * 정정사항 표 파서 (dart-client에서 분리, 2026-12-02).
 *
 * 책임 — `정정 전/후` 표를 찾아 항목(field·before·after·reason)으로 만든다.
 * 값의 실존·각주 라벨·중복·무변경 판정은 `parse/guards.sanitizeCorrectionItems`가 맡는다.
 */
import { sanitizeCorrectionItems, type CorrectionItem } from "./guards";
import { stripMarkupText } from "./normalize";

export function cleanCorrectionReason(reason: string): string {
  let s = reason
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;|&#160;/gi, " ")
    .replace(/[\r\n\t]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  s = s.replace(/따른([가-힣])/g, "따른 $1");
  s = s.replace(/([가-힣]{2,})(추가|변경|수정|신설|삭제)/g, "$1 $2");
  s = s.replace(/최초\s*발행\s*가\s*액/g, "최초발행가액");
  s = s.replace(/발행\s*대상\s*자/g, "발행대상자");
  // DART 표 헤더가 셀 단위로 쪼개져 "정 정 전"처럼 들어오는 경우를 정상 표기로 되돌린다.
  s = s.replace(/정\s*정\s*(전|후)/g, "정정 $1");
  // 2026-12-01 지엔코 20261201000356: 표 머리행이 셀 단위로 쪼개져 사유 칸에
  // `정정 전`·`전`·`후` 같은 **머리글이 사유로** 들어왔다. 머리글은 사유가 아니므로 버린다.
  if (CORRECTION_HEADER_WORDS.test(s.replace(/\s+/g, ""))) return "";
  return s.replace(/\s+/g, " ").trim();
}

/** 사유 칸에 섞여 들어오는 표 머리글 — 사유가 아니다. */
export const CORRECTION_HEADER_WORDS = /^(?:정정)?(?:전|후)$|^(?:정정)?(?:항목|사항|구분)$/;

/**
 * 칸 안에 또 다른 표를 넣은 서식(정정사항 표의 `정정 전`·`정정 후` 칸 등)에서 안쪽 표를 평문으로 펀다.
 * 중첩 표의 `</TR>`이 바깥 행을 먼저 끝내 행·열이 밀려나는 것을 막는다(한주에이알티 20260731000458:
 * 정정 후 주식수 649,350 대신 정정 전 580,551이 정정 후 값으로 읽혔다).
 */
export function flattenNestedTables(html: string): string {
  let flattened = html;
  for (let pass = 0; pass < 3; pass += 1) {
    const next = flattened.replace(/<TABLE\b[^>]*>((?:(?!<TABLE\b)[\s\S])*?)<\/TABLE>/gi, (_match, inner: string) => {
      const text = String(inner).replace(/<[^>]+>/g, " ").replace(/&nbsp;|&#160;/gi, " ").replace(/\s+/g, " ").trim();
      return `<P>${text}</P>`;
    });
    if (next === flattened) break;
    flattened = next;
  }
  return flattened;
}

/**
 * 최상위 표의 내부 HTML 목록.
 *
 * 예전에는 `/<TABLE[^>]*>([\s\S]*?)<\/TABLE>/g`로 잘랐다. 정정사항 표가 정정 전·후 칸 안에
 * 또 다른 표를 넣는 서식(엑셀세라퓨틱스 20261124000227·판타지오 20261007000352)에서는
 * 안쪽 `</TABLE>`에서 먼저 끊겨 표가 반쪽만 잡혔다. 그래서 칸·행이 밀리고, 정정사유가
 * `정정 전` 칸 자리로 밀려 들어갔다(2026-12-03 1건 단위 대조 R5).
 * 여기서는 표 여닫는 횟수를 세어 **바깥 표의 경계**를 찾는다.
 */
function topLevelTableInnerHtmls(html: string): string[] {
  const out: string[] = [];
  const tags = /<TABLE\b[^>]*>|<\/TABLE>/gi;
  let depth = 0;
  let start = -1;
  for (let match = tags.exec(html); match; match = tags.exec(html)) {
    const opening = !/^<\s*\//.test(match[0]);
    if (opening) {
      if (depth === 0) start = match.index + match[0].length;
      depth += 1;
    } else if (depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        out.push(html.slice(start, match.index));
        start = -1;
      }
    }
  }
  return out;
}

export function extractCorrectionTableItems(document: string): CorrectionItem[] {
  return extractCorrectionTable(document).items;
}

/**
 * 정정사항 표에서 **사유만** 따로 얻는다.
 *
 * 왜 — 항목의 정정 전/후가 각주 라벨(`주1)`)뿐인 표는 `sanitizeCorrectionItems`가 항목을 버린다.
 * 그러면 그 안에 있던 정정사유까지 사라져 `correctionReason`이 비었다(에이프로젠 20260429800981:
 * `제3자배정 대상자 변경`이 사유 칸에 있다). 항목과 별개로 사유를 돌려줘 화면·감사가 근거를 갖게 한다.
 */
export function extractCorrectionTable(document: string): { items: CorrectionItem[]; reason: string | null } {
  let targetTableHtml: string | null = null;
  for (const tableHtml of topLevelTableInnerHtmls(document)) {
    const cleanSample = tableHtml
      .replace(/<[^>]+>/g, " ")
      .replace(/&nbsp;|&#160;/gi, " ")
      .replace(/\s+/g, "");
    if (
      /(?:정정|변경)?(?:항목|사항|구분)/.test(cleanSample)
      && /(?:정정)?전/.test(cleanSample)
      && /(?:정정)?후/.test(cleanSample)
    ) {
      targetTableHtml = tableHtml;
      break;
    }
  }

  const defaultReasonMatch = document.match(/정정\s*사유[\s\S]{0,100}?<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i)
    ?? document.match(/정정\s*사유\s*[:\s]*([^\n<]+)/i);
  const defaultReason = defaultReasonMatch
    ? cleanCorrectionReason(defaultReasonMatch[1])
    : undefined;

  const tableSource = flattenNestedTables(targetTableHtml ?? document);
  const cleanCellText = (raw: string) => raw
    .replace(/<br\s*\/?>/gi, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;|&#160;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&#x27;|&#39;|&apos;/gi, "'")
    .replace(/&quot;/gi, '"')
    .replace(/\s+/g, " ")
    .trim();

  // Parse footnotes from entire document
  const footnotes = new Map<string, { before?: string; after?: string }>();
  const fnPattern = /(주\s*\d+\))\s*(?:정정\s*)?([전후])/gi;
  const fnMatches = [...document.matchAll(fnPattern)];
  for (let i = 0; i < fnMatches.length; i++) {
    const fnKey = fnMatches[i][1].replace(/\s+/g, "");
    const fnType = fnMatches[i][2].includes("전") ? "before" : "after";
    const start = (fnMatches[i].index ?? 0) + fnMatches[i][0].length;
    const end = i + 1 < fnMatches.length ? (fnMatches[i + 1].index ?? document.length) : document.length;
    const block = document.slice(start, end);
    const existing = footnotes.get(fnKey) ?? {};
    existing[fnType] = block;
    footnotes.set(fnKey, existing);
  }

  // Pattern B: Standalone footnote blocks like (주1), (주2), (주3), (주4) following the main table
  const standaloneFootnotes = new Map<number, string>();
  const tableEndPos = targetTableHtml ? document.indexOf(targetTableHtml) + targetTableHtml.length : 0;
  const afterTableDoc = document.slice(tableEndPos);
  const fnBlockPositions: Array<{ num: number; index: number }> = [];
  for (const m of afterTableDoc.matchAll(/\(주\s*(\d+)\)/gi)) {
    const num = Number(m[1]);
    const idx = m.index ?? 0;
    if (!fnBlockPositions.some((p) => p.num === num)) {
      fnBlockPositions.push({ num, index: idx });
    }
  }
  fnBlockPositions.sort((a, b) => a.index - b.index);
  for (let i = 0; i < fnBlockPositions.length; i++) {
    const cur = fnBlockPositions[i];
    const nextIdx = i + 1 < fnBlockPositions.length ? fnBlockPositions[i + 1].index : afterTableDoc.length;
    standaloneFootnotes.set(cur.num, afterTableDoc.slice(cur.index, nextIdx));
  }

  const rows = [...tableSource.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)].map((row) =>
    [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
      .map((cell) => cleanCellText(cell[1])),
  );
  const headerIndex = rows.findIndex((cells) =>
    cells.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell.replace(/\s+/g, "")))
    && cells.some((cell) => /^(?:정정\s*)?전$/.test(cell.replace(/\s+/g, "")))
    && cells.some((cell) => /^(?:정정\s*)?후$/.test(cell.replace(/\s+/g, ""))),
  );
  if (headerIndex < 0) return { items: [], reason: defaultReason ?? null };
  const header = rows[headerIndex].map((cell) => cell.replace(/\s+/g, ""));
  const fieldIndex = header.findIndex((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell));
  const reasonIndex = header.findIndex((cell) => /^(?:(?:정정)?사유|이유|내용|근거)$/.test(cell));
  const beforeIndex = header.findIndex((cell) => /^(?:정정)?전$/.test(cell));
  const afterIndex = header.findIndex((cell) => /^(?:정정)?후$/.test(cell));
  if (fieldIndex < 0 || beforeIndex < 0 || afterIndex < 0) return { items: [], reason: defaultReason ?? null };

  const items: CorrectionItem[] = [];
  /**
   * ROWSPAN으로 사유 칸이 다음 행부터 생략된 표가 있다(판타지오 20261007000352:
   * 사유 `일정 변경에 따른 정정`이 4개 행을 덮는다). 예전에는 그 행들을 앞에서부터 채워
   * `정정 전`이 사유 자리로, `정정 후`가 정정 전 자리로 밀렸다. 짧은 행은 **오른쪽(정정 후)부터**
   * 맞추고, 사유는 바로 위 행의 사유를 이어받는다.
   */
  let carriedReason = "";
  for (const cells of rows.slice(headerIndex + 1)) {
    if (cells.every((cell) => !cell.trim())) continue;
    if (cells.some((cell) => /^(?:(?:정정|변경))?(?:항목|사항|구분)$/.test(cell.replace(/\s+/g, "")))) break;
    let field = "";
    let reason = "";
    let before = "";
    let after = "";
    if (cells.length === header.length) {
      field = cells[fieldIndex]?.trim() ?? "";
      reason = reasonIndex >= 0 ? cleanCorrectionReason(cells[reasonIndex]?.trim() ?? "") : (defaultReason || "");
      before = cells[beforeIndex]?.trim() ?? "";
      after = cells[afterIndex]?.trim() ?? "";
    } else if (cells.length >= 3 && beforeIndex >= 0 && afterIndex > beforeIndex) {
      // 사유 칸이 빠진 행 — 값 두 칸은 표 오른쪽 끝의 `정정 후`·`정정 전` 순서 그대로다.
      field = cells[fieldIndex >= 0 ? fieldIndex : 0]?.trim() ?? "";
      after = cells[cells.length - 1]?.trim() ?? "";
      before = cells[cells.length - 2]?.trim() ?? "";
      reason = carriedReason || defaultReason || "";
    } else {
      continue;
    }
    if (reason) carriedReason = reason;
    if (!field || (!before && !after && !reason)) continue;

    const fnMatch = before.match(/주\s*(\d+)\)?/) || after.match(/주\s*(\d+)\)?/);
    const bNumMatch = before.match(/주\s*(\d+)/);
    const aNumMatch = after.match(/주\s*(\d+)/);

    // Pattern B footnote expansion (e.g. AdBiotech footnotes 1 vs 2, 3 vs 4)
    if (bNumMatch && aNumMatch) {
      const bNum = Number(bNumMatch[1]);
      const aNum = Number(aNumMatch[1]);
      const bChunk = standaloneFootnotes.get(bNum);
      const aChunk = standaloneFootnotes.get(aNum);

      if (bChunk && aChunk && /전환\s*에\s*관한\s*사항/.test(field)) {
        const parseConvTable = (chunk: string) => {
          const res = new Map<string, string>();
          for (const row of chunk.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
            const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
              .map((c) => cleanCellText(c[1]));
            if (cells.length >= 2) {
              res.set(cells[0].replace(/\s+/g, ""), cells[1]);
              if (cells.length >= 3 && cells[0].includes("전환청구기간")) {
                res.set("전환청구기간_시작", cells[2]);
              }
            }
            if (cells.length >= 2 && cells[0].includes("종료일")) {
              res.set("전환청구기간_종료", cells[1]);
            }
          }
          return res;
        };

        const tB = parseConvTable(bChunk);
        const tA = parseConvTable(aChunk);

        const formatWithCommas = (valStr: string, unit: string) => {
          const num = Number(valStr.replace(/,/g, "").trim());
          return Number.isFinite(num) ? `${num.toLocaleString()}${unit}` : `${valStr}${unit}`;
        };

        const bPrice = tB.get("전환가액(원/주)");
        const aPrice = tA.get("전환가액(원/주)");
        if (bPrice && aPrice) {
          items.push({
            field: "9. 전환가액",
            before: formatWithCommas(bPrice, "원"),
            after: formatWithCommas(aPrice, "원"),
            ...(reason ? { reason } : {}),
          });
        }

        const bShares = tB.get("주식수");
        const aShares = tA.get("주식수");
        if (bShares && aShares) {
          items.push({
            field: "9. 전환가능 주식수",
            before: formatWithCommas(bShares, "주"),
            after: formatWithCommas(aShares, "주"),
            ...(reason ? { reason } : {}),
          });
        }

        const bRatio = tB.get("주식총수대비비율(%)");
        const aRatio = tA.get("주식총수대비비율(%)");
        if (bRatio && aRatio) {
          items.push({
            field: "9. 주식총수 대비 비율",
            before: `${bRatio}%`,
            after: `${aRatio}%`,
            ...(reason ? { reason } : {}),
          });
        }

        const bStart = tB.get("전환청구기간_시작");
        const bEnd = tB.get("전환청구기간_종료");
        const aStart = tA.get("전환청구기간_시작");
        const aEnd = tA.get("전환청구기간_종료");
        if (bStart && bEnd && aStart && aEnd) {
          items.push({
            field: "9. 전환청구기간",
            before: `${bStart} ~ ${bEnd}`,
            after: `${aStart} ~ ${aEnd}`,
            ...(reason ? { reason } : {}),
          });
        }
        continue;
      } else if (bChunk && aChunk && /기타\s*투자판단|옵션/.test(field)) {
        // Zero-Fallback: 각주 본문에서 **값을 뽑지 못하면 항목을 만들지 않는다**.
        // 예전에는 여기서 "옵션 세부조건 변경 및 담보제공 조항 신설"·"1개월 단축" 같은
        // 예시 문구를 넣어 원문에 없는 정정 이력을 만들었다(2026-12-02 전수 감사 C_HARDCODED 67건).
        continue;
      }
    }

    if (fnMatch) {
      const fnKey = `주${fnMatch[1]})`;
      const fn = footnotes.get(fnKey);
      if (fn) {
        if (/특정인|대상자/.test(field)) {
          const extractSubs = (h?: string) => {
            if (!h) return "";
            const subs: string[] = [];
            for (const r of h.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
              const c = [...r[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
                .map((x) => cleanCellText(x[1]));
              if (c.length >= 5 && /\d/.test(c[4])) {
                const name = c[0]
                  .replace(/\s*\([^)]*(?:신탁업자|수탁자|집합투자업자|투자일임업자|일임업자|투자업자|업무집행자|업무집행사원|지위에서|지위로|본건\s*펀드|대신하여|투자자를\s*대신)[^)]*\)/gi, "")
                  .trim();
                const amt = Number(c[4].replace(/[^\d.]/g, "")) / 100_000_000;
                subs.push(`${name}(${amt.toFixed(1)}억 원)`);
              }
            }
            return subs.join(" + ");
          };
          const bSub = extractSubs(fn.before);
          const aSub = extractSubs(fn.after);
          if (bSub && aSub) {
            before = bSub;
            after = aSub;
          }
        } else if (/미상환/.test(field)) {
          const extractPriceAndShares = (h?: string) => {
            if (!h) return "";
            const m = h.match(/(\d{1,3}(?:,\d{3})+)\s*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*\(B\)\s*<\/(?:TD|TH|TE|TU)>\s*<(?:TD|TH|TE|TU)[^>]*>\s*(\d{1,3}(?:,\d{3})+)/i);
            if (m) return `${m[1]}원 (${m[2]}주)`;
            return "";
          };
          const bPrice = extractPriceAndShares(fn.before);
          const aPrice = extractPriceAndShares(fn.after);
          if (bPrice && aPrice) {
            before = `최초 전환가액 ${bPrice}`;
            after = `${aPrice}`;
          }
        } else if (/옵션|기타\s*투자판단/.test(field)) {
          // 각주 본문을 그대로 값으로 쓰지 않는다 — 해석 문구(행사일·% 단축)를 고정 삽입하던
          // 분기를 삭제했다(인콘 20261029000541: 이자지급기일을 콜옵션 행사일로 둔갑).
          // 각주 참조만 있으면 항목을 비우고, 아래 sanitize가 원문 실존 항목만 남긴다.
          continue;
        }
      }
    }

    // DART 서식 노이즈 정리
    let cleanField = field
      .replace(/\s*\([^)]*기\s*신고된\s*주식수량[^)]*\)/gi, "")
      .replace(/\s*\(\s*주\s*\)/gi, "")
      .replace(/^[-\s]+/, "")
      .replace(/\s+/g, " ")
      .trim();
    if (cleanField.includes("-발행주식총수 대비(%)") || cleanField.includes("발행주식총수 대비(%)")) {
      cleanField = "1. 발행주식총수 대비 비율";
    }

    // 일별 전환청구 정정의 하드코딩 문구("1회차 청구분 (123,193주 · 3.75억 원)") 분기를 삭제했다.
    // 원문에 없는 수치를 정정 이력에 넣던 바로 그 지점이다(시선AI 20261002900875).

    // 사유 칸이 표 머리글(정정 전)이었거나 비면 문서의 정정사유를 쓴다(2026-12-01 지엔코).
    if (!reason.trim()) reason = defaultReason ?? "";
    items.push({ field: cleanField, before, after, ...(reason ? { reason } : {}) });
  }
  // Zero-Fallback 가드 — 원문에 없는 문구·각주 라벨·중복·무변경 항목을 버린다.
  const reasonFromTable = items.find((item) => item.reason && item.reason.trim())?.reason?.trim() ?? null;
  return {
    items: sanitizeCorrectionItems(items, stripMarkupText(document)).items,
    reason: reasonFromTable ?? defaultReason ?? null,
  };
}

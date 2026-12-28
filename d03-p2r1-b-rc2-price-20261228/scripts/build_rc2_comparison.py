#!/usr/bin/env python3
"""D-03 P2-R1-B — EXT-P2-02: RC2 동결 16건 P1-D vs P2-G 전수 분기 비교표 생성.
입력: results/rc2-branch-p1d.json, results/rc2-branch-p2g.json (확장 관측기 — 동결 관측기와 동일 입력/기대).
"""
import json
from pathlib import Path

OUT = Path("/workspace/downloads/d03-p2r1-b-rc2-price-20261228")
p1d = json.loads((OUT / "results/rc2-branch-p1d.json").read_text())
p2g = json.loads((OUT / "results/rc2-branch-p2g.json").read_text())
by1 = {r["id"]: r for r in p1d["results"]}
by2 = {r["id"]: r for r in p2g["results"]}

def vec_outcomes(obs):
    if isinstance(obs, list):
        return [o for o in obs if isinstance(o, dict) and "outcome" in o]
    if isinstance(obs, dict) and "outcome" in obs:
        return [{"variant": "single", **obs}]
    return []

rows = []
for tid in by1:
    r1, r2 = by1[tid], by2[tid]
    o1, o2 = r1.get("observed"), r2.get("observed")
    o1e, o2e = vec_outcomes(o1), vec_outcomes(o2)
    def out_summary(entries):
        return [
            {
                "variant": e.get("variant"),
                "relation": (e.get("outcome") or {}).get("relation"),
                "authorityMode": (e.get("outcome") or {}).get("authorityMode"),
                "reason": (e.get("outcome") or {}).get("reason"),
                "decision": (e.get("outcome") or {}).get("decision", e.get("outcomeDecision")),
                "replaced": (e.get("outcome") or {}).get("replaced"),
            }
            for e in entries
        ]
    def dim_amount(obs):
        if isinstance(obs, list):
            if obs and "rowStatuses" in obs[0]:
                return [{"variant": o.get("variant"), "rowStatuses": o.get("rowStatuses"), "rowAmounts": o.get("rowAmounts"), "candidates": [{k: c.get(k) for k in ("candidateAmount", "amountStatus", "allocationRowKey", "reasonCodes")} for c in (o.get("candidates") or [])]} for o in obs]
            if obs and "rows" in obs[0]:
                return [{"rows": o.get("rows"), "amountCandidates": o.get("amountCandidates")} for o in obs]
            if obs and "publicRow" in obs[0]:
                return [{"variant": o.get("variant"), "publicRow": o.get("publicRow"), "webAmount": o.get("webAmount"), "inputRow": o.get("inputRow")} for o in obs]
            return []
        if isinstance(obs, dict):
            if "rows" in obs:
                return {"rows": obs.get("rows"), "amountCandidates": obs.get("amountCandidates")}
            if "publicRow" in obs:
                return {"publicRow": obs.get("publicRow"), "web": obs.get("web"), "inputRow": obs.get("inputRow")}
            if "rowStatuses" in obs:
                return {"rowStatuses": obs.get("rowStatuses"), "rowAmounts": obs.get("rowAmounts"), "candidates": obs.get("candidates")}
            if "recipientNames" in obs:
                return {"recipientNames": obs.get("recipientNames"), "subscribers": obs.get("subscribers")}
        return None
    def dim_identity(obs):
        if isinstance(obs, dict):
            if "link" in obs:
                return {"link": obs.get("link"), "rows": [r.get("name") for r in (obs.get("rows") or [])]}
            if "recipientNames" in obs:
                return {"recipientNames": obs.get("recipientNames"), "markerMode": (obs.get("marker") or {}).get("mode") if isinstance(obs.get("marker"), dict) else None}
            if "publicRow" in obs:
                return {"publicRowName": (obs.get("publicRow") or {}).get("name")}
        if isinstance(obs, list):
            if obs and "link" in obs[0]: return None
            if obs and "decidedName" in obs[0]:
                return [{"id": o.get("id"), "decidedName": o.get("decidedName"), "basis": o.get("basis")} for o in obs]
            if obs and "rowNames" in obs[0]:
                return [{"variant": o.get("variant"), "rowNames": o.get("rowNames"), "existingNames": o.get("existingNames")} for o in obs]
        return None
    same_observed = json.dumps(o1, ensure_ascii=False, sort_keys=True) == json.dumps(o2, ensure_ascii=False, sort_keys=True)
    rows.append({
        "id": tid,
        "group": r1.get("group"),
        "kind": None,
        "p1d_status": r1["status"],
        "p2g_status": r2["status"],
        "p1d_failedChecks": r1.get("failedChecks", []),
        "p2g_failedChecks": r2.get("failedChecks", []),
        "p1d_outcomes": out_summary(o1e),
        "p2g_outcomes": out_summary(o2e),
        "p1d_amount": dim_amount(o1),
        "p2g_amount": dim_amount(o2),
        "p1d_rowIdentity": dim_identity(o1),
        "p2g_rowIdentity": dim_identity(o2),
        "observedIdentical": same_observed,
        "changed": (r1["status"] != r2["status"]) or (not same_observed),
    })

# Add titles from frozen spec (read-only)
spec = json.loads(Path("/workspace/downloads/d03-v228-rc2-impl-20261227/tests/spec/frozen-v228rc2-safety-spec.json").read_text())
titles = {t["id"]: t["title"] for t in spec["tests"]}
kinds = {t["id"]: t["kind"] for t in spec["tests"]}
for row in rows:
    row["title"] = titles[row["id"]]
    row["kind"] = kinds[row["id"]]

summary = {
    "schema": "d03-r1b-rc2-16-branch-comparison-v1",
    "spec": {
        "path": "/workspace/downloads/d03-v228-rc2-impl-20261227/tests/spec/frozen-v228rc2-safety-spec.json",
        "sha256": p1d["spec"]["sha256"],
        "bytes": p1d["spec"]["bytes"],
    },
    "p1d": {"total": p1d["total"], "pass": p1d["pass"], "fail": p1d["fail"], "bundles": p1d["bundles"]},
    "p2g": {"total": p2g["total"], "pass": p2g["pass"], "fail": p2g["fail"], "bundles": p2g["bundles"]},
    "changedTests": [r["id"] for r in rows if r["changed"]],
    "unchangedTests": [r["id"] for r in rows if not r["changed"]],
    "rows": rows,
}
(OUT / "results/rc2-16-branch-comparison.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")

# Markdown table (compact but full dimension columns)
lines = []
lines.append("# EXT-P2-02 — RC2 동결 16건 P1-D vs P2-G 전수 분기 비교표")
lines.append("")
lines.append(f"- 동결 스펙: `frozen-v228rc2-safety-spec.json` sha256 `{p1d['spec']['sha256']}` ({p1d['spec']['bytes']} B) — 무수정")
lines.append(f"- P1-D 기준선: **{p1d['pass']}/{p1d['total']} PASS** · P2-G 기준선: **{p2g['pass']}/{p2g['total']} PASS** (FAIL: {', '.join(r['id'] for r in rows if r['p2g_status']!='PASS')})")
lines.append(f"- 관측 변경 시험: **{len(summary['changedTests'])}건** — {', '.join(summary['changedTests'])}")
lines.append(f"- 관측 동일 시험: **{len(summary['unchangedTests'])}건** — {', '.join(summary['unchangedTests'])}")
lines.append("")
lines.append("| ID | P1-D | P2-G | authorityMode (P1-D → P2-G) | HOLD 사유 / outcome.reason (P1-D → P2-G) | 도달 분기 (P1-D → P2-G) | 금액 상태 | 행 신원 | 근거 연결 |")
lines.append("|---|---|---|---|---|---|---|---|---|")

def esc(v):
    return str(v).replace("|", "\\|").replace("\n", " ")

BRANCH = {
 "RC1-A01": ("UNIDENTIFIED → deriveProjectionAuthorityMode UNRESOLVED_HOLD(source-relation-unidentified) → 기존 3행 보존",)*2,
 "RC1-A02": ("UNIDENTIFIED → deriveProjectionAuthorityMode UNRESOLVED_HOLD(source-relation-unidentified) → 기존 3행 보존",)*2,
 "RC1-A03": ("independent: SAME_EVENT_FAMILY_UNCONFIRMED → SEPARATE_RECORD / positiveControl: SAME_EVENT_OTHER_DOCUMENT → REVISION_HOLD",)*2,
 "RC1-A04": ("SAME_DOCUMENT_OTHER_EVENT → deriveProjectionAuthorityMode UNRESOLVED_HOLD(no-reprojection-evidence:CONFIRMED_EMPTY) → 기존 3행 보존",)*2,
 "RC1-B01": ("authority SAME_EVENT_REFRESH 통과 → decideRecipientProjectionDetailed HOLD(coverage:PARTIAL) → subscribers 보존",
             "authority UNRESOLVED_HOLD(same-event-round-unproven) — coverage 분기 미도달 → subscribers 보존"),
 "RC1-B02": ("NEW_RECORD → deriveProjectionAuthorityMode UNRESOLVED_HOLD(new-record-coverage-not-confirmed:PARTIAL) → new-object-incomplete-hold",)*2,
 "RC1-B03": ("NEW_RECORD → deriveProjectionAuthorityMode UNRESOLVED_HOLD(new-record-coverage-not-confirmed:FAILED) → new-object-incomplete-hold",)*2,
 "RC1-B04": ("SEPARATE_RECORD → buildSeparateRecordFromSource → projectRecipientAmountStatus(공통 투영기) 7변형",)*2,
 "RC1-C01": ("authority SAME_EVENT_REFRESH → decideRecipientProjectionDetailed REPLACE(coverage-complete-nonempty) → linkRowDecision physical-key-mismatch → projectRecipientAmountStatus row-decision-link-unresolved → HELD",
             "authority UNRESOLVED_HOLD(same-event-round-unproven) — REPLACE·linkRowDecision·projectRecipientAmountStatus 미도달 → 기존 3행 보존"),
 "RC1-C02": ("authority SAME_EVENT_REFRESH → decideRecipientProjectionDetailed REPLACE(coverage-complete-nonempty) → linkRowDecision ambiguous-physical-key → projectRecipientAmountStatus row-decision-link-unresolved → HELD",
             "authority UNRESOLVED_HOLD(same-event-round-unproven) — REPLACE·linkRowDecision·projectRecipientAmountStatus 미도달 → 기존 3행 보존"),
 "RC1-C03": ("linkRowDecision/linkLegacyOnly 직접 호출: ambiguous-name·index-mismatch·decision-keyed-row-unkeyed·index-name(양성)",)*2,
 "RC1-D01": ("toPublicExtracted: HELD 행 investmentAmount=null (shares×issuePrice 재산출 금지)",)*2,
 "RC1-D02": ("toPublicExtracted: CONFLICT 행 investmentAmount=null (재산출 금지)",)*2,
 "RC1-D03": ("toPublicExtracted: CONFLICT + 입력 숫자 5억 → 공개 null, 원본 입력 불변",)*2,
 "RC1-D04": ("toPublicExtracted: GROUP_TOTAL/EVENT_TOTAL/미등록 → 공개 HELD + null",)*2,
 "RC1-D05": ("toPublicExtracted: 내부 키(amountCandidates·extractedEventId 등) 비노출 + 공개 CONFLICT null",)*2,
}

def out_text(outs):
    if not outs: return "—"
    parts = []
    for o in outs:
        v = "" if o.get("variant") in (None, "single") else f"{o['variant']}: "
        parts.append(f"{v}{o.get('authorityMode')} / {o.get('reason')} / {o.get('decision')}" + (f" / replaced={o.get('replaced')}" if o.get("replaced") is not None else ""))
    return " ; ".join(parts)

def amount_text(obs, row):
    if obs is None: return "—"
    if isinstance(obs, list):
        if obs and "rowStatuses" in obs[0]:
            return " ; ".join(f"{o['variant']}: status={o['rowStatuses']} amounts={o['rowAmounts']} cand={[(c['amountStatus'], c['candidateAmount'], c['reasonCodes']) for c in o['candidates']]}" for o in obs)
        if obs and "rows" in obs[0]:
            return " ; ".join(f"rows={[(r['name'], r['amountStatus'], r['investmentAmount']) for r in o['rows']]}" for o in obs)
        if obs and "publicRow" in obs[0]:
            return " ; ".join(f"{o.get('variant')}: public={o['publicRow'].get('amountStatus')}/{o['publicRow'].get('investmentAmount')} webAmount={o.get('webAmount')} input={o.get('inputRow')}" for o in obs)
        if obs and "candidates" in obs[0]:
            return " ; ".join(f"{o['variant']}: rows={o['rowNames']} status={o['rowStatuses']} amounts={o['rowAmounts']} cand={[(c['candidateAmount'], c['amountStatus'], c['reasonCodes']) for c in o['candidates']]}" for o in obs)
        return "—"
    if "rows" in obs:
        return f"rows={[(r['name'], r['amountStatus'], r['investmentAmount']) for r in obs['rows']]} cand={obs.get('amountCandidates')}"
    if "publicRow" in obs:
        return f"public={obs['publicRow'].get('amountStatus')}/{obs['publicRow'].get('investmentAmount')} web={obs.get('web')} inputRow={obs.get('inputRow')}"
    if "rowStatuses" in obs:
        return f"status={obs['rowStatuses']} amounts={obs['rowAmounts']} cand={obs['candidates']}"
    if "subscribers" in obs:
        return f"recipientDetails={obs['recipientNames']} subscribers={obs['subscribers']}"
    return "—"

def identity_text(obs):
    if obs is None: return "—"
    if isinstance(obs, list):
        if obs and "decidedName" in obs[0]:
            return " ; ".join(f"{o['id']}: decided={o['decidedName']} basis={o['basis']}" for o in obs)
        if obs and "rowNames" in obs[0]:
            return " ; ".join(f"{o['variant']}: sepRows={o['rowNames']} existing={o['existingNames']}" for o in obs)
        return "—"
    if "link" in obs:
        return f"link={obs['link']} rows={obs.get('rows')}"
    if "publicRow" in obs:
        return f"publicRow={obs['publicRow'].get('name')}"
    if "recipientNames" in obs:
        return f"names={obs['recipientNames']} marker={obs.get('markerMode')}"
    return "—"

def link_text(obs):
    if obs is None: return "—"
    if isinstance(obs, list):
        if obs and "candidates" in obs[0]:
            return " ; ".join(f"{o['variant']}: candKeys={[c.get('reasonCodes') and c.get('allocationRowKey') for c in o['candidates']]} reasons={[c.get('reasonCodes') for c in o['candidates']]}" for o in obs)
        if obs and "publicRow" in obs[0]:
            return " ; ".join(f"{o.get('variant')}: webAmount={o.get('webAmount')} inputRow={o.get('inputRow')}" for o in obs)
        if obs and "decision" in obs[0]:
            return " ; ".join(f"{o['variant']}: {o.get('decision')}/{o.get('reason')}" for o in obs)
        return "—"
    if "amountCandidates" in obs:
        return f"amountCandidates={obs.get('amountCandidates')}"
    if "publicRowKeys" in obs:
        return f"publicTopKeys={obs.get('publicTopKeys')} publicRowKeys={obs.get('publicRowKeys')} inputPreserved={obs.get('inputRowAfter')}"
    if "marker" in obs and obs.get("marker") is not None:
        m = obs["marker"]
        return f"marker.mode={m.get('mode')} reason={m.get('reason')} coverage={m.get('coverage')}"
    return "—"

for r in rows:
    tid = r["id"]
    p1o, p2o = r["p1d_outcomes"], r["p2g_outcomes"]
    am = out_text(p1o); bm = out_text(p2o)
    if am == bm:
        auth = p1o[0].get("authorityMode") if p1o else "—"
        hold = p1o[0].get("reason") if p1o else "—"
        amt = amount_text(r["p1d_amount"], r)
        ident = identity_text(r["p1d_rowIdentity"])
        link = link_text(r["p1d_amount"] if (tid.startswith("RC1-C") or tid == "RC1-B04") else r["p1d_rowIdentity"])
        if tid.startswith("RC1-D") or tid == "RC1-C03":
            # D/C03 have no outcome fields
            auth = "해당 없음"
            hold = "해당 없음"
        branch = BRANCH[tid][0]
    else:
        auth = f"{(p1o[0].get('authorityMode') if p1o else '—')} → {(p2o[0].get('authorityMode') if p2o else '—')}"
        hold = f"{(p1o[0].get('reason') if p1o else '—')} → {(p2o[0].get('reason') if p2o else '—')}"
        amt = f"P1-D {amount_text(r['p1d_amount'], r)} → P2-G {amount_text(r['p2g_amount'], r)}"
        ident = f"P1-D {identity_text(r['p1d_rowIdentity'])} → P2-G {identity_text(r['p2g_rowIdentity'])}"
        link = f"P1-D {link_text(r['p1d_amount'])} → P2-G {link_text(r['p2g_amount'])}"
        branch = f"P1-D: {BRANCH[tid][0]} ／ P2-G: {BRANCH[tid][1]}"
    lines.append("| " + " | ".join(esc(x) for x in [
        tid, r["p1d_status"], r["p2g_status"], auth, hold, branch, amt, ident, link
    ]) + " |")

lines.append("")
lines.append("## 시험별 입력·기대 요약")
lines.append("")
lines.append("| ID | 시험명 | 동결 기대 |")
lines.append("|---|---|---|")
for t in spec["tests"]:
    exp = t["expect"]
    exp_short = json.dumps({k: v for k, v in exp.items() if k != "forbidden"}, ensure_ascii=False)
    lines.append("| " + " | ".join(esc(x) for x in [t["id"], t["title"], exp_short[:600]]) + " |")
lines.append("")
(OUT / "results/rc2-16-branch-comparison.md").write_text("\n".join(lines) + "\n")
print("changed:", summary["changedTests"])
print("wrote", OUT / "results/rc2-16-branch-comparison.json", OUT / "results/rc2-16-branch-comparison.md")

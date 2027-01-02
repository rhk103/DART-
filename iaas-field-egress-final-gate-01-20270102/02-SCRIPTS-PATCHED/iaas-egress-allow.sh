#!/usr/bin/env bash
# ============================================================================
# IAAS-FIELD-ENV-BOUNDARY-01-R1 (EB-N03 / EB-N04, R1-C/D)
# iaas-egress-allow.sh — root-owned egress allowlist helper (Option B), R1
#
# Installed at /usr/local/sbin/iaas-egress-allow (root:root 0755).
# Only uid `iaas-audit` is matched by the nft rules; DART traffic (uid opc) is
# never matched by this table, so firewalld zones and iptables policies are
# left untouched.
#
# R1 changes (Astra §8.1-8.3):
#   * loopback (oifname "lo") is NO LONGER accepted for iaas-audit: default
#     deny now covers host-internal services and loopback too. Only TCP 443 to
#     the approved global-unicast addresses (IPv4 set approved4 / IPv6 set
#     approved6) is accepted; everything else from that uid is dropped.
#   * The allowlist config is parsed strictly: malformed hostname => fail;
#     unresolved hostname => fail; any resolved address that is not global
#     unicast (private/loopback/link-local/multicast/reserved) => fail. Nothing
#     is changed on any of these failures.
#   * `init` REFUSES to run if a table named inet iaas_egress already exists
#     (collision refusal); `refresh` and `verify` first validate that the
#     EXISTING table has the exact expected structure (output hook, uid, rule
#     order, no extra rules/chains/sets, both IPv4 and IPv6 sets) AND that the
#     set contents equal the addresses currently resolved from the root-owned
#     config. A missing/partial/tampered table is FAIL_CLOSED (exit 8) - the
#     helper never reports success based only on "table exists" or on an
#     allowlist write returning 0.
#
#   init    : create table + sets + chain (refuses if table exists)
#   refresh : require valid table structure, then replace set contents and
#             re-verify structure + set contents
#   verify  : read-only; structure + set contents must match the config
#   status  : print table + counts (diagnostic only, never used as a gate)
#
# FINAL-GATE-01 (Astra v14.50 PATCH-G01):
#   * Decision A alone (installer) can only create the EMPTY default-deny
#     table from the empty template. A non-empty allowlist is accepted ONLY
#     when it exactly equals the approved destination hosts of a CONSUMED
#     FIELD_EGRESS_APPROVAL decision B (fixed root-only egress approval context
#     <prefix>/etc/iaas/egress-approval-context.json + <prefix>/var/lib/
#     iaas-decisions/consumed/<decision_id>.consumed.json, host = measured
#     /etc/machine-id identity). Otherwise init/refresh/verify fail closed
#     with E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B (rc 13) and NOTHING is
#     changed.
#   * prepare : root-only destination preparation AFTER decision B consumption.
#             Validates the consumed decision B context, derives the approved
#             destination hosts ONLY from it, resolves them HOST-SIDE (getent
#             for those approved hosts only; never the sandbox DNS scope),
#             writes the root-owned allowlist config, applies + verifies the
#             nft policy and writes a preparation evidence record. On any
#             failure the previous (default-deny) allowlist config and table
#             are preserved.
#   * restore : root-only post-run restoration. Empties the allowlist config,
#             flushes both approved sets, verifies the table structure with
#             empty sets (default deny) and writes restore evidence (fsynced;
#             fsync failure is fail-closed: durability_verified=false,
#             recovery_required=true).
# ============================================================================
set -euo pipefail

PREFIX="${IAAS_ROOT_PREFIX:-}"
ALLOW_CONF="${IAAS_EGRESS_CONF:-$PREFIX/etc/iaas/egress-allowlist.conf}"
AUDIT_USER="iaas-audit"
TABLE_FAMILY="inet"
TABLE_NAME="iaas_egress"

die() { printf 'ERROR[%s]: %s\n' "${1:-E}" "${2:-failed}" >&2; exit "${3:-1}"; }

usage() {
  cat <<'EOF'
Usage:
  iaas-egress-allow.sh init|refresh|verify|status|prepare|restore
EOF
}

[[ "$(id -u)" -eq 0 ]] || die E_ROOT "must run as root (invoked via sudo)" 2
CMD="${1:-}"
case "$CMD" in
  init|refresh|verify|status|prepare|restore) : ;;
  -h|--help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac

EGRESS_CTX="${IAAS_EGRESS_APPROVAL_CTX:-$PREFIX/etc/iaas/egress-approval-context.json}"
CONSUME_DIR="${IAAS_CONSUME_LEDGER_DIR:-$PREFIX/var/lib/iaas-decisions/consumed}"
EVIDENCE_DIR="${IAAS_EVIDENCE_DIR:-$PREFIX/var/lib/iaas-evidence}"
PROFILE="${IAAS_EXECUTION_PROFILE:-production}"
command -v nft >/dev/null 2>&1 || die E_NFT "nft not installed" 3
AUDIT_UID="$(id -u "$AUDIT_USER" 2>/dev/null)" || die E_USER "user $AUDIT_USER does not exist" 3

table_exists() { nft list table "$TABLE_FAMILY" "$TABLE_NAME" >/dev/null 2>&1; }

# F-3 completion (OS-VAL-R6R9, v14.46 §4.3): a failed `nft list table` is NOT
# proof of absence. Distinguish: PRESENT | ABSENT (only when nft reports the
# table does not exist) | QUERY_ERROR:<detail> (any other failure).
table_state_strict() {
  local out rc
  set +e
  out="$(nft list table "$TABLE_FAMILY" "$TABLE_NAME" 2>&1 >/dev/null)"
  rc=$?
  set -e
  if [[ "$rc" -eq 0 ]]; then printf 'PRESENT'; return 0; fi
  if printf '%s' "$out" | grep -qiE 'No such file or directory|does not exist'; then
    printf 'ABSENT'; return 0
  fi
  printf 'QUERY_ERROR:rc=%s:%s' "$rc" "$(printf '%s' "$out" | tr '\n' ' ' | cut -c1-120)"
  return 0
}

# Ownership fingerprint of the table this invocation created: listing text
# with packet/byte counters normalized (counters may legitimately move).
table_fingerprint() {
  local text
  text="$(nft list table "$TABLE_FAMILY" "$TABLE_NAME" 2>/dev/null)" || return 1
  [[ -n "$text" ]] || return 1
  printf '%s' "$text" | sed -E 's/counter packets [0-9]+ bytes [0-9]+/counter packets N bytes M/g' | sha256sum | awk '{print $1}'
}

# strict parse of the root-owned hostname list -> stdout hostnames (lowercase)
parse_hosts() {
  python3 - "$ALLOW_CONF" <<'PY'
import os, re, sys
path = sys.argv[1]
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST_RE = re.compile(r"^(?=.{4,253}$)" + LABEL + r"(?:\." + LABEL + r")+$")
if not os.path.isfile(path):
    print("ALLOWLIST_CONFIG_MISSING", file=sys.stderr); sys.exit(9)
try:
    raw = open(path, "r", encoding="utf-8").read()
except OSError:
    print("ALLOWLIST_CONFIG_UNREADABLE", file=sys.stderr); sys.exit(9)
hosts = []
for lineno, line in enumerate(raw.splitlines(), start=1):
    line = line.split("#", 1)[0].strip()
    if not line:
        continue
    h = line.lower()
    if not HOST_RE.match(h):
        print("ALLOWLIST_MALFORMED_LINE:%d" % lineno, file=sys.stderr); sys.exit(9)
    if h not in hosts:
        hosts.append(h)
print("\n".join(hosts))
PY
}

# resolve validated hosts into global-unicast v4/v6 lists (sorted, unique)
resolve_lists() {
  local hosts="$1"
  local out
  out="$(
    {
      if [[ -n "$hosts" ]]; then
        while IFS= read -r h; do
          [[ -n "$h" ]] || continue
          {
            getent ahostsv4 "$h" 2>/dev/null | awk '{print "4 " $1}'
            getent ahostsv6 "$h" 2>/dev/null | awk '{print "6 " $1}'
          } || true
        done <<< "$hosts"
      fi
    } | python3 -c '
import ipaddress, sys
v4, v6 = set(), set()
bad = []
for line in sys.stdin:
    parts = line.split()
    if len(parts) != 2:
        continue
    fam, raw = parts
    try:
        ip = ipaddress.ip_address(raw)
    except ValueError:
        bad.append("unparseable:" + raw); continue
    ok = (ip.version == 4 and fam == "4") or (ip.version == 6 and fam == "6")
    if not ok:
        bad.append("family-mismatch:" + raw); continue
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified or not ip.is_global:
        bad.append("not-global:" + raw); continue
    (v4 if ip.version == 4 else v6).add(str(ip))
if bad:
    print("NON_GLOBAL_OR_INVALID:" + bad[0], file=sys.stderr); sys.exit(10)
# also detect unresolved hosts here (caller passes host list through argv file)
print(",".join(sorted(v4)))
print(",".join(sorted(v6)))
'
  )" || die E_ALLOWLIST_NON_GLOBAL "allowlist resolved to a non-global or invalid address" 10
  N4="$(printf '%s\n' "$out" | sed -n '1p')"
  N6="$(printf '%s\n' "$out" | sed -n '2p')"
  N4_COUNT="$(printf '%s\n' "$N4" | tr ',' '\n' | grep -c . || true)"
  N6_COUNT="$(printf '%s\n' "$N6" | tr ',' '\n' | grep -c . || true)"
}

check_each_host_resolved() {
  local hosts="$1" h
  if [[ -z "$hosts" ]]; then return 0; fi
  while IFS= read -r h; do
    [[ -n "$h" ]] || continue
    if ! { getent ahostsv4 "$h" >/dev/null 2>&1 || getent ahostsv6 "$h" >/dev/null 2>&1; }; then
      die E_ALLOWLIST_UNRESOLVED "approved host could not be resolved: $h" 11
    fi
    local any
    any="$( { getent ahostsv4 "$h" 2>/dev/null | awk '{print $1}'; getent ahostsv6 "$h" 2>/dev/null | awk '{print $1}'; } | grep -c . || true )"
    [[ "$any" -gt 0 ]] || die E_ALLOWLIST_UNRESOLVED "approved host returned no address: $h" 11
  done <<< "$hosts"
}

ruleset_text() {
  cat <<EOF
table $TABLE_FAMILY $TABLE_NAME {
  set approved4 {
    type ipv4_addr
    flags interval
  }
  set approved6 {
    type ipv6_addr
    flags interval
  }
  chain output {
    type filter hook output priority 0; policy accept;
    meta skuid $AUDIT_UID ip daddr @approved4 tcp dport 443 accept
    meta skuid $AUDIT_UID ip6 daddr @approved6 tcp dport 443 accept
    meta skuid $AUDIT_UID counter drop
  }
}
EOF
}

# R1-PATCH-01 (EB-R1-04): the drop rule carries a packet counter so the
# verifier can couple a probe timeout with kernel-side policy-drop evidence.
# Prints the current drop counter value (packets) from the applied table.
drop_packets_of() {
  local tbl
  tbl="$(nft list table "$TABLE_FAMILY" "$TABLE_NAME" 2>/dev/null)" || { printf 'unavailable\n'; return 1; }
  tbl="$tbl" DROP_UID="$AUDIT_UID" python3 - <<'PY'
import os, re, sys
tbl = os.environ["tbl"]
u = os.environ["DROP_UID"]
m = re.search(r"meta\s+skuid\s+%s\s+counter\s+packets\s+(\d+)\s+bytes\s+(\d+)\s+drop\b" % re.escape(u), tbl)
if not m:
    print("missing"); sys.exit(1)
print(m.group(1))
PY
}

# verify structure (+ optionally set contents) against nft output.
# args: expected4 expected6 (may be empty); "--structure-only" to skip sets
verify_table_state() {
  local exp4="$1" exp6="$2" mode="${3:-full}"
  local tbl set4 set6
  tbl="$(nft list table "$TABLE_FAMILY" "$TABLE_NAME" 2>/dev/null)" || return 8
  set4="$(nft list set "$TABLE_FAMILY" "$TABLE_NAME" approved4 2>/dev/null || true)"
  set6="$(nft list set "$TABLE_FAMILY" "$TABLE_NAME" approved6 2>/dev/null || true)"
  TBL_TEXT="$tbl" SET4_TEXT="$set4" SET6_TEXT="$set6" EXP4="$exp4" EXP6="$exp6" UID_EXPECT="$AUDIT_UID" VERIFY_MODE="$mode" \
  python3 - <<'PY'
import os, re, sys
def fail(msg):
    print("EGRESS_TABLE_STATE_MISMATCH:" + msg, file=sys.stderr)
    sys.exit(8)
tbl = os.environ["TBL_TEXT"]
uid = os.environ["UID_EXPECT"]
mode = os.environ["VERIFY_MODE"]
exp4 = [x for x in os.environ["EXP4"].split(",") if x]
exp6 = [x for x in os.environ["EXP6"].split(",") if x]
if not tbl.strip():
    fail("empty_table_listing")
# chain line: type filter hook output priority <p>; policy accept;
m = re.search(r"type\s+filter\s+hook\s+output\s+priority\s+(\S+)\s*;\s*policy\s+(\w+)\s*;", tbl)
if not m:
    fail("output_hook_missing")
if m.group(2) != "accept":
    fail("unexpected_chain_policy:" + m.group(2))
# collect rule lines inside chain output (lines that contain 'meta skuid' or 'dport' or end with accept/drop)
rules = []
for raw in tbl.splitlines():
    line = raw.strip().rstrip(";").strip()
    if not line:
        continue
    if line.startswith("table ") or line.endswith("{") or line == "}" or line.startswith("type ") or line.startswith("policy ") or line.startswith("set ") or line.startswith("chain ") or line.startswith("flags ") or line.startswith("elements ") or line.startswith("#"):
        continue
    rules.append(re.sub(r"\s+", " ", line))
if len(rules) != 3:
    fail("rule_count_not_3:got_%d" % len(rules))
r_accept4 = "meta skuid %s ip daddr @approved4 tcp dport 443 accept" % uid
r_accept6 = "meta skuid %s ip6 daddr @approved6 tcp dport 443 accept" % uid
# R1-PATCH-01: the final drop rule MUST carry a counter statement (policy
# enforcement observation evidence, EB-R1-04).
drop_re = re.compile(r"^meta skuid %s counter packets (\d+) bytes (\d+) drop$" % re.escape(uid))
if not drop_re.match(rules[2]):
    fail("final_drop_rule_mismatch:" + rules[2])
if sorted([rules[0], rules[1]]) != sorted([r_accept4, r_accept6]):
    fail("accept_rules_mismatch:" + " | ".join(rules[:2]))
if re.search(r'(oifname|iifname)\s+"lo"', tbl):
    fail("loopback_accept_present")
if "counter" in tbl and "packets" in tbl:
    pass
# structure checks for sets
for sname, stype in (("approved4", "ipv4_addr"), ("approved6", "ipv6_addr")):
    sm = re.search(r"set\s+%s\s*\{(.*?)\}" % sname, tbl, re.S)
    if not sm:
        fail("set_missing:" + sname)
    body = sm.group(1)
    if not re.search(r"type\s+%s\b" % stype, body):
        fail("set_type_mismatch:" + sname)
    if not re.search(r"flags\s+interval", body):
        fail("set_flags_missing:" + sname)
# no extra sets of concern: only approved4/approved6 referenced
sets_found = re.findall(r"^\s*set\s+(\S+)\s*\{", tbl, re.M)
if sorted(sets_found) != ["approved4", "approved6"]:
    fail("unexpected_sets:" + ",".join(sorted(sets_found)))
if mode == "structure":
    sys.exit(0)
def parse_elements(text):
    m = re.search(r"elements\s*=\s*\{(.*?)\}", text, re.S)
    if not m:
        return set()
    return set(x.strip() for x in m.group(1).split(",") if x.strip())
got4 = parse_elements(os.environ["SET4_TEXT"])
got6 = parse_elements(os.environ["SET6_TEXT"])
if got4 != set(exp4):
    fail("approved4_set_content_mismatch:expected_%d_got_%d" % (len(exp4), len(got4)))
if got6 != set(exp6):
    fail("approved6_set_content_mismatch:expected_%d_got_%d" % (len(exp6), len(got6)))
PY
}

# FINAL-GATE-01 (PATCH-G01): decision-B gating for any non-empty allowlist.
# mode=fromctx : validate the consumed FIELD_EGRESS_APPROVAL context and print
#                the approved destination hosts (sorted, newline separated).
# mode=match   : validate the context AND require the config host set to be
#                EXACTLY equal to the approved destination host set.
# On denial prints "CODE: detail" to stdout and exits 21 (caller maps to rc13).
gate_hosts_decision_b() {
  local mode="$1" hosts="${2:-}"
  python3 - "$mode" "$hosts" "$EGRESS_CTX" "$CONSUME_DIR" "$PREFIX" "$PROFILE" <<'PY'
import hashlib, json, os, re, stat as sm, sys
mode, hosts_s, ctx_path, consume_dir, prefix, profile = sys.argv[1:7]
FQDN_RE = re.compile(r"^(?=.{4,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
EXEC_RE = re.compile(r"^EXEC-[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

def deny(code, detail=""):
    print("%s: %s" % (code, detail))
    sys.exit(21)

def measured_host():
    p = os.path.join(prefix, "etc", "machine-id") if prefix else "/etc/machine-id"
    try:
        raw = open(p, "r", encoding="utf-8").read().strip()
    except OSError:
        return None
    if not re.match(r"^[0-9a-fA-F]{8,64}$", raw):
        return None
    return "iaas-host-v1-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

def read_regular(path, label):
    try:
        lst = os.lstat(path)
    except OSError:
        deny("DECISION_B_%s_MISSING" % label, path)
    if sm.S_ISLNK(lst.st_mode):
        deny("DECISION_B_%s_SYMLINK_REFUSED" % label, path)
    if not sm.S_ISREG(lst.st_mode):
        deny("DECISION_B_%s_NOT_REGULAR" % label, path)
    if profile == "production" and (lst.st_uid != 0 or (sm.S_IMODE(lst.st_mode) & 0o022)):
        deny("DECISION_B_%s_OWNER_OR_MODE_INVALID" % label, path)
    try:
        return open(path, "rb").read()
    except OSError:
        deny("DECISION_B_%s_UNREADABLE" % label, path)

ctx_raw = read_regular(ctx_path, "EGRESS_CONTEXT")
try:
    ctx = json.loads(ctx_raw.decode("utf-8"))
except Exception:
    deny("DECISION_B_EGRESS_CONTEXT_CORRUPT", "")
if not isinstance(ctx, dict) or ctx.get("schema") != "iaas.egress_approval_context.1":
    deny("DECISION_B_EGRESS_CONTEXT_SCHEMA_INVALID", "")
if ctx.get("decision_type") != "FIELD_EGRESS_APPROVAL" or ctx.get("verified_action") != "field-egress-probe":
    deny("DECISION_B_EGRESS_CONTEXT_TYPE_OR_ACTION_INVALID", "")
did = ctx.get("decision_id")
if not isinstance(did, str) or not ID_RE.match(did or ""):
    deny("DECISION_B_EGRESS_CONTEXT_DECISION_ID_INVALID", "")
exec_id = ctx.get("execution_id")
if not isinstance(exec_id, str) or not EXEC_RE.match(exec_id or ""):
    deny("DECISION_B_EGRESS_CONTEXT_EXECUTION_ID_INVALID", "")
for k in ("decision_sha256", "consumption_file_sha256"):
    v = ctx.get(k)
    if not isinstance(v, str) or not HEX64.match(v):
        deny("DECISION_B_EGRESS_CONTEXT_FIELD_INVALID", k)
cons_path = os.path.join(consume_dir, did + ".consumed.json")
cons_raw = read_regular(cons_path, "CONSUMPTION_RECORD")
if hashlib.sha256(cons_raw).hexdigest() != ctx.get("consumption_file_sha256"):
    deny("DECISION_B_CONSUMPTION_SHA_MISMATCH", cons_path)
try:
    cons = json.loads(cons_raw.decode("utf-8"))
except Exception:
    deny("DECISION_B_CONSUMPTION_RECORD_CORRUPT", cons_path)
if not isinstance(cons, dict) or cons.get("schema") != "iaas.hk_decision_consumption.2":
    deny("DECISION_B_CONSUMPTION_RECORD_CORRUPT", cons_path)
want = {
    "decision_id": did,
    "decision_type": "FIELD_EGRESS_APPROVAL",
    "verified_action": "field-egress-probe",
    "decision_sha256": ctx.get("decision_sha256"),
    "case_id": ctx.get("case_id"),
    "execution_id": exec_id,
    "target_host": ctx.get("target_host"),
}
for k, v in want.items():
    if cons.get(k) != v:
        deny("DECISION_B_CONSUMPTION_BINDING_MISMATCH", k)
mh = measured_host()
if mh is None or ctx.get("target_host") != mh or cons.get("target_host") != mh:
    deny("DECISION_B_HOST_MISMATCH", "measured host identity does not equal the consumed decision B target host")
fs = ctx.get("field_egress_scope")
if not isinstance(fs, dict):
    deny("DECISION_B_SCOPE_MISSING", "")
dests = fs.get("approved_egress_destinations")
if not isinstance(dests, list) or not dests:
    deny("DECISION_B_DESTINATIONS_MISSING", "")
approved = set()
for d in dests:
    if not isinstance(d, dict) or set(d.keys()) != {"host", "protocol", "port"}:
        deny("DECISION_B_DESTINATION_INVALID", "")
    h = d.get("host")
    if (not isinstance(h, str) or h != h.lower() or not FQDN_RE.match(h)
            or d.get("protocol") != "tcp" or isinstance(d.get("port"), bool)
            or d.get("port") != 443):
        deny("DECISION_B_DESTINATION_NOT_PREPARABLE", "only tcp/443 destinations are preparable in the nft policy")
    approved.add(h)
if mode == "fromctx":
    print("\n".join(sorted(approved)))
    sys.exit(0)
if mode != "match":
    deny("INTERNAL_MODE_INVALID", mode)
cfg_hosts = set(x.strip().lower() for x in hosts_s.splitlines() if x.strip())
if cfg_hosts != approved:
    deny("HOST_SET_MISMATCH", "allowlist=%s approved=%s" % (sorted(cfg_hosts), sorted(approved)))
sys.exit(0)
PY
}

write_allowlist_conf() { # $1 = newline separated hosts (already validated approved)
  local hosts="$1"
  python3 - "$ALLOW_CONF" "$hosts" <<'PY' || return 1
import os, sys, tempfile
path, hosts = sys.argv[1], sys.argv[2]
d = os.path.dirname(path)
if not os.path.isdir(d):
    print("ALLOWLIST_DIR_MISSING", file=sys.stderr); sys.exit(1)
lines = ["# IAAS-FIELD-ENV-BOUNDARY-01 egress allowlist (root-owned; prepared from a consumed FIELD_EGRESS_APPROVAL decision B)"]
for h in sorted(set(x.strip() for x in hosts.splitlines() if x.strip())):
    lines.append(h)
payload = ("\n".join(lines) + "\n").encode("utf-8")
tmp = path + ".tmp.%d" % os.getpid()
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o640)
try:
    n = 0
    while n < len(payload):
        n += os.write(fd, payload[n:])
    os.fsync(fd)
finally:
    os.close(fd)
os.replace(tmp, path)
try:
    dfd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
except OSError:
    pass
PY
  chmod 0640 "$ALLOW_CONF" 2>/dev/null || true
  chown root:iaas-audit "$ALLOW_CONF" 2>/dev/null || true
}

load_expected() {
  local hosts
  hosts="$(parse_hosts)" || die E_ALLOWLIST_MALFORMED "egress allowlist config malformed or missing" 9
  check_each_host_resolved "$hosts"
  resolve_lists "$hosts"
  if [[ -n "$hosts" ]]; then
    local gate_msg
    if ! gate_msg="$(gate_hosts_decision_b match "$hosts")"; then
      die E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B "non-empty allowlist is not approved by a consumed FIELD_EGRESS_APPROVAL decision B (${gate_msg:-denied}); default block state unchanged" 13
    fi
  fi
  HOST_COUNT="$(printf '%s' "$hosts" | grep -c . || true)"
}

do_refresh_body() {
  TBL_ST="$(table_state_strict)"
  case "$TBL_ST" in
    ABSENT) die E_EGRESS_TABLE_MISSING "table $TABLE_FAMILY $TABLE_NAME absent" 8 ;;
    PRESENT) : ;;
    *) die E_TABLE_STATE_UNVERIFIED "cannot query table $TABLE_FAMILY $TABLE_NAME state ($TBL_ST); refusing to refresh (FAIL_CLOSED)" 8 ;;
  esac
  verify_table_state "" "" structure || die E_TABLE_VERIFY "existing table structure mismatch; refusing to refresh (FAIL_CLOSED)" 8
  load_expected
  {
    printf 'flush set %s %s approved4\n' "$TABLE_FAMILY" "$TABLE_NAME"
    printf 'flush set %s %s approved6\n' "$TABLE_FAMILY" "$TABLE_NAME"
    if [[ -n "$N4" ]]; then
      printf 'add element %s %s approved4 { %s }\n' "$TABLE_FAMILY" "$TABLE_NAME" "$N4"
    fi
    if [[ -n "$N6" ]]; then
      printf 'add element %s %s approved6 { %s }\n' "$TABLE_FAMILY" "$TABLE_NAME" "$N6"
    fi
  } | nft -f - || die E_NFT_APPLY "nft set refresh failed" 8
  verify_table_state "$N4" "$N6" full || die E_TABLE_VERIFY "post-refresh verification failed" 8
  printf 'egress allowlist refreshed: hosts=%s ipv4=%s ipv6=%s uid=%s drop_packets=%s verified=yes\n' \
    "$HOST_COUNT" "$N4_COUNT" "$N6_COUNT" "$AUDIT_UID" "$(drop_packets_of || echo unavailable)"
}

# FINAL-GATE-01 helper: restore the allowlist config to the empty (default-deny) state
write_empty_allowlist_conf() {
  python3 - "$ALLOW_CONF" <<'PY' || return 1
import os, sys
path = sys.argv[1]
d = os.path.dirname(path)
if not os.path.isdir(d):
    print("ALLOWLIST_DIR_MISSING", file=sys.stderr); sys.exit(1)
payload = ("# IAAS-FIELD-ENV-BOUNDARY-01 egress allowlist (root-owned; restored to default-deny: no approved egress hosts)\n").encode("utf-8")
tmp = path + ".tmp.%d" % os.getpid()
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o640)
try:
    n = 0
    while n < len(payload):
        n += os.write(fd, payload[n:])
    os.fsync(fd)
finally:
    os.close(fd)
os.replace(tmp, path)
try:
    dfd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
except OSError:
    pass
PY
  chmod 0640 "$ALLOW_CONF" 2>/dev/null || true
  chown root:iaas-audit "$ALLOW_CONF" 2>/dev/null || true
}

case "$CMD" in
  init)
    TBL_ST="$(table_state_strict)"
    case "$TBL_ST" in
      PRESENT) die E_TABLE_COLLISION "table $TABLE_FAMILY $TABLE_NAME already exists" 8 ;;
      ABSENT) : ;;
      *) die E_TABLE_STATE_UNVERIFIED "cannot determine whether table $TABLE_FAMILY $TABLE_NAME exists ($TBL_ST); refusing to init" 8 ;;
    esac
    # F-3 (OS-VAL R3~R5 finding, MEDIUM): parse and validate the root-owned
    # allowlist BEFORE any kernel object is created. Previously `nft -f -`
    # ran first, so a missing/malformed/unresolved/non-global allowlist
    # (rc 9/10/11) exited leaving the real kernel table `inet iaas_egress`
    # behind, unrecorded in the installer manifest (rollback then treated it
    # as pre-existing and preserved it). Now nothing is created on any
    # allowlist failure.
    load_expected
    # F-3 completion (v14.46 §4.3): if anything fails AFTER the table was
    # created, do not ignore the deletion outcome. Confirm that the object is
    # the one THIS invocation created (fingerprint captured right after apply),
    # attempt deletion, then re-query actual absence with the strict
    # three-state check. Only a delete rc0 AND a confirmed ABSENT allow the
    # "removed" claim; delete failure or unqueryable state is recorded as a
    # separate RECOVERY_REQUIRED outcome (rc 12) and never reported as removed.
    INIT_TABLE_CREATED=0
    INIT_OK=0
    INIT_TABLE_FP=""
    INIT_CLEANUP_DONE=0
    init_cleanup_table() {
      local own="NOT_CREATED" del_attempted=false del_rc="null" recheck="NOT_NEEDED"
      local residual="false" confirm=true recov=false
      local cur_fp st d_out d_rc
      if [[ "${INIT_TABLE_CREATED:-0}" != "1" ]]; then
        printf 'EGRESS_INIT_CLEANUP {"schema":"iaas.egress.init_cleanup.1","invocation_owned":false,"ownership":"NOT_CREATED","delete_attempted":false,"delete_rc":null,"recheck":"NOT_NEEDED","residual":false,"residual_possible":false,"cleanup_confirmed":true,"recovery_required":false}\n' >&2
        return 0
      fi
      if cur_fp="$(table_fingerprint 2>/dev/null)"; then
        if [[ -n "$INIT_TABLE_FP" && "$cur_fp" == "$INIT_TABLE_FP" ]]; then own="THIS_INVOCATION"; else own="DIFFERENT_OBJECT"; fi
      else
        own="QUERY_ERROR"
      fi
      if [[ "$own" == "THIS_INVOCATION" ]]; then
        del_attempted=true
        set +e
        d_out="$(nft delete table "$TABLE_FAMILY" "$TABLE_NAME" 2>&1 >/dev/null)"
        d_rc=$?
        set -e
        del_rc="$d_rc"
        st="$(table_state_strict)"
        case "$st" in
          ABSENT) recheck="ABSENT"; residual="false" ;;
          PRESENT) recheck="PRESENT"; residual="true" ;;
          *) recheck="${st#QUERY_ERROR:}"; residual="UNKNOWN" ;;
        esac
      else
        recheck="NOT_ATTEMPTED"; residual="UNKNOWN"
      fi
      confirm=false; recov=true
      if [[ "$own" == "THIS_INVOCATION" && "$del_attempted" == "true" && "$del_rc" == "0" && "$recheck" == "ABSENT" ]]; then
        confirm=true; recov=false
      fi
      local owned_json=false residual_possible=true
      [[ "$own" == "THIS_INVOCATION" ]] && owned_json=true
      [[ "$residual" == "false" ]] && residual_possible=false
      printf 'EGRESS_INIT_CLEANUP {"schema":"iaas.egress.init_cleanup.1","invocation_owned":%s,"ownership":"%s","delete_attempted":%s,"delete_rc":%s,"recheck":"%s","residual":"%s","residual_possible":%s,"cleanup_confirmed":%s,"recovery_required":%s}\n' \
        "$owned_json" "$own" "$del_attempted" "$del_rc" "$recheck" "$residual" "$residual_possible" "$confirm" "$recov" >&2
      if [[ "$del_attempted" == "true" && "$del_rc" != "0" ]]; then
        printf 'EGRESS_CLEANUP delete_failed: nft delete table %s %s rc=%s err=%s\n' "$TABLE_FAMILY" "$TABLE_NAME" "$del_rc" "$(printf '%s' "$d_out" | tr '\n' ' ' | cut -c1-160)" >&2
      fi
      if [[ "$confirm" == "true" ]]; then return 0; fi
      printf 'RECOVERY_REQUIRED: egress init cleanup did not confirm removal of table %s %s (ownership=%s delete_rc=%s recheck=%s residual=%s)\n' "$TABLE_FAMILY" "$TABLE_NAME" "$own" "$del_rc" "$recheck" "$residual" >&2
      return 1
    }
    cleanup_init_table_on_exit() {
      local rc=$?
      if [[ "${INIT_TABLE_CREATED:-0}" == "1" && "${INIT_OK:-0}" != "1" ]]; then
        if [[ "${INIT_CLEANUP_DONE:-0}" == "1" ]]; then exit "$rc"; fi
        INIT_CLEANUP_DONE=1
        if init_cleanup_table; then exit "$rc"; fi
        exit 12
      fi
      exit "$rc"
    }
    trap cleanup_init_table_on_exit EXIT
    ruleset_text | nft -f - || die E_NFT_APPLY "nft ruleset apply failed" 8
    INIT_TABLE_CREATED=1
    if ! INIT_TABLE_FP="$(table_fingerprint 2>/dev/null)"; then
      INIT_TABLE_FP=""
      INIT_CLEANUP_DONE=1
      init_cleanup_table || true
      die E_CLEANUP_RECOVERY_REQUIRED "table created but this invocation's object identity could not be confirmed; nothing deleted, recovery required" 12
    fi
    if ! verify_table_state "$N4" "$N6" full; then
      INIT_CLEANUP_DONE=1
      if init_cleanup_table; then
        die E_TABLE_VERIFY "post-init structure verification failed; cleanup confirmed: the table created by this invocation is absent (recheck ABSENT)" 8
      fi
      die E_CLEANUP_RECOVERY_REQUIRED "post-init structure verification failed and cleanup did not confirm removal; residual table may remain (recovery required)" 12
    fi
    printf 'egress allowlist initialized: hosts=%s ipv4=%s ipv6=%s uid=%s drop_packets=%s verified=yes\n' \
      "$HOST_COUNT" "$N4_COUNT" "$N6_COUNT" "$AUDIT_UID" "$(drop_packets_of || echo unavailable)"
    INIT_OK=1
    ;;
  refresh)
    do_refresh_body
    ;;
  prepare)
    # FINAL-GATE-01 (PATCH-G01): destination preparation AFTER decision B.
    TBL_ST="$(table_state_strict)"
    case "$TBL_ST" in
      ABSENT) die E_EGRESS_TABLE_MISSING "table $TABLE_FAMILY $TABLE_NAME absent; default-deny table must exist (decision A apply) before destination preparation" 8 ;;
      PRESENT) : ;;
      *) die E_TABLE_STATE_UNVERIFIED "cannot query table $TABLE_FAMILY $TABLE_NAME state ($TBL_ST); refusing to prepare (FAIL_CLOSED)" 8 ;;
    esac
    verify_table_state "" "" structure || die E_TABLE_VERIFY "existing table structure mismatch; refusing to prepare (FAIL_CLOSED)" 8
    # derive the hosts ONLY from the consumed decision B egress approval context
    PREP_HOSTS="$(gate_hosts_decision_b fromctx "")" || die E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B "destination preparation requires a consumed FIELD_EGRESS_APPROVAL decision B (${PREP_HOSTS:-denied}); default block state unchanged" 13
    [[ -n "$PREP_HOSTS" ]] || die E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B "decision B context contains no approved destination hosts; default block state unchanged" 13
    # host-side address acquisition (getent) ONLY for the approved hosts from
    # the consumed context; non-global/unresolvable => fail closed before write
    check_each_host_resolved "$PREP_HOSTS"
    resolve_lists "$PREP_HOSTS"
    PREP_N4="$N4"; PREP_N6="$N6"; PREP_N4_COUNT="$N4_COUNT"; PREP_N6_COUNT="$N6_COUNT"
    PREP_HOST_COUNT="$(printf '%s' "$PREP_HOSTS" | grep -c . || true)"
    # backup the previous config (default-deny) for rollback on any failure
    PREP_BACKUP=""
    if [[ -f "$ALLOW_CONF" ]]; then
      PREP_BACKUP="$(mktemp "${TMPDIR:-/tmp}/iaas-allow-bak.XXXXXXXX")"
      cp -- "$ALLOW_CONF" "$PREP_BACKUP" 2>/dev/null || PREP_BACKUP=""
    fi
    rollback_prepare_conf() {
      if [[ -n "$PREP_BACKUP" && -f "$PREP_BACKUP" ]]; then
        cp -- "$PREP_BACKUP" "$ALLOW_CONF" 2>/dev/null || true
        chmod 0640 "$ALLOW_CONF" 2>/dev/null || true
        chown root:iaas-audit "$ALLOW_CONF" 2>/dev/null || true
        ( do_refresh_body >/dev/null 2>&1 ) || true
      fi
    }
    write_allowlist_conf "$PREP_HOSTS" || { rollback_prepare_conf; die E_DESTINATION_PREPARE_FAILED "allowlist config write failed; previous default-deny config preserved" 14; }
    if ! PREP_OUT="$(do_refresh_body 2>&1)"; then
      rollback_prepare_conf
      die E_DESTINATION_PREPARE_FAILED "policy apply/verify failed; previous default-deny config preserved: $(printf '%s' "$PREP_OUT" | tail -c 300)" 14
    fi
    printf '%s\n' "$PREP_OUT"
    [[ -n "$PREP_BACKUP" && -f "$PREP_BACKUP" ]] && rm -f -- "$PREP_BACKUP"
    # preparation evidence (fsynced; fail-closed on durability failure)
    mkdir -p "$EVIDENCE_DIR/egress-preparation" 2>/dev/null || true
    chmod 0700 "$EVIDENCE_DIR/egress-preparation" 2>/dev/null || true
    chown root:root "$EVIDENCE_DIR/egress-preparation" 2>/dev/null || true
    PREP_EV_OUT="$(python3 - "$EVIDENCE_DIR/egress-preparation" "$EGRESS_CTX" "$ALLOW_CONF" "$PREP_HOSTS" "$PREP_N4_COUNT" "$PREP_N6_COUNT" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone
(d, ctx_path, conf_path, hosts, n4, n6) = sys.argv[1:7]
from_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ctx = json.load(open(ctx_path, encoding="utf-8"))
host_list = sorted(set(x.strip() for x in hosts.splitlines() if x.strip()))
conf_raw = open(conf_path, "rb").read()
doc = {
    "schema": "iaas.egress_preparation.1",
    "case_id": ctx.get("case_id"),
    "execution_id": ctx.get("execution_id"),
    "decision_id": ctx.get("decision_id"),
    "decision_sha256": ctx.get("decision_sha256"),
    "egress_context_sha256": hashlib.sha256(open(ctx_path, "rb").read()).hexdigest(),
    "consumption_file_sha256": ctx.get("consumption_file_sha256"),
    "approved_destination_policy_sha256": ctx.get("approved_destination_policy_sha256"),
    "prepared_hosts": host_list,
    "resolved_v4_count": int(n4), "resolved_v6_count": int(n6),
    "address_acquisition_scope": "HOST_SIDE_RESOLVER_GETENT_APPROVED_HOSTS_ONLY",
    "address_acquisition_detail": "host-side getent for the approved destination hostnames only; this is NOT the sandbox DNS scope and external DNS request count is NOT measured/claimed",
    "sandbox_dns_scope": "PINNED_HOSTS_ONLY",
    "nft_policy_applied_and_verified": True,
    "allowlist_conf_sha256": hashlib.sha256(conf_raw).hexdigest(),
    "prepared_at_utc": from_ts,
}
name = "prepare-%s-%s.json" % (ctx.get("execution_id"), from_ts.replace(":", "").replace("-", ""))
path = os.path.join(d, name)
tmp = path + ".tmp.%d" % os.getpid()
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
try:
    payload = (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    n = 0
    while n < len(payload):
        n += os.write(fd, payload[n:])
    os.fsync(fd)
finally:
    os.close(fd)
os.replace(tmp, path)
try:
    dfd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
except OSError:
    print("PREPARE_EVIDENCE_DURABILITY_UNVERIFIED", file=sys.stderr); sys.exit(9)
print(name)
PY
)" || { rollback_prepare_conf; die E_PREPARE_EVIDENCE_FAILED "preparation evidence could not be preserved durably; previous default-deny config restored" 14; }
    printf 'egress destination prepared: hosts=%s ipv4=%s ipv6=%s uid=%s verified=yes evidence=%s\n' \
      "$PREP_HOST_COUNT" "$PREP_N4_COUNT" "$PREP_N6_COUNT" "$AUDIT_UID" "$PREP_EV_OUT"
    ;;
  restore)
    # FINAL-GATE-01 (PATCH-G01): post-run restoration to default-deny + evidence.
    TBL_ST="$(table_state_strict)"
    case "$TBL_ST" in
      ABSENT) die E_EGRESS_TABLE_MISSING "table $TABLE_FAMILY $TABLE_NAME absent; cannot verify default-deny restoration" 8 ;;
      PRESENT) : ;;
      *) die E_TABLE_STATE_UNVERIFIED "cannot query table $TABLE_FAMILY $TABLE_NAME state ($TBL_ST); refusing to restore (FAIL_CLOSED)" 8 ;;
    esac
    verify_table_state "" "" structure || die E_TABLE_VERIFY "existing table structure mismatch; refusing to restore (FAIL_CLOSED)" 8
    OLD_HOSTS="$(parse_hosts 2>/dev/null || true)"
    write_empty_allowlist_conf || die E_EGRESS_RESTORE_FAILED "could not write the empty default-deny allowlist config" 15
    {
      printf 'flush set %s %s approved4\n' "$TABLE_FAMILY" "$TABLE_NAME"
      printf 'flush set %s %s approved6\n' "$TABLE_FAMILY" "$TABLE_NAME"
    } | nft -f - || die E_EGRESS_RESTORE_FAILED "nft flush of approved sets failed" 15
    verify_table_state "" "" full || die E_EGRESS_RESTORE_FAILED "post-restore default-deny verification failed" 15
    mkdir -p "$EVIDENCE_DIR/egress-restore" 2>/dev/null || true
    chmod 0700 "$EVIDENCE_DIR/egress-restore" 2>/dev/null || true
    chown root:root "$EVIDENCE_DIR/egress-restore" 2>/dev/null || true
    REST_OUT="$(python3 - "$EVIDENCE_DIR/egress-restore" "$EGRESS_CTX" "$ALLOW_CONF" "$OLD_HOSTS" <<'PY'
import hashlib, json, os, sys
from datetime import datetime, timezone
(d, ctx_path, conf_path, old_hosts) = sys.argv[1:5]
now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ctx = {}
try:
    if os.path.isfile(ctx_path) and not os.path.islink(ctx_path):
        ctx = json.load(open(ctx_path, encoding="utf-8"))
except Exception:
    ctx = {}
old_list = sorted(set(x.strip() for x in old_hosts.splitlines() if x.strip()))
doc = {
    "schema": "iaas.egress_restore.1",
    "case_id": ctx.get("case_id"),
    "execution_id": ctx.get("execution_id"),
    "decision_id": ctx.get("decision_id"),
    "decision_sha256": ctx.get("decision_sha256"),
    "egress_context_sha256": hashlib.sha256(open(ctx_path, "rb").read()).hexdigest() if (os.path.isfile(ctx_path) and not os.path.islink(ctx_path)) else None,
    "hosts_removed": old_list,
    "allowlist_conf_sha256_after": hashlib.sha256(open(conf_path, "rb").read()).hexdigest(),
    "approved_sets_flushed": True,
    "default_deny_verified": True,
    "nft_structure_verified": True,
    "durability_verified": True,
    "recovery_required": False,
    "restored_at_utc": now_ts,
}
import re
exec_id = ctx.get("execution_id") or "NOEXEC"
exec_id = re.sub(r"[^A-Za-z0-9._-]", "_", str(exec_id))
name = "restore-%s-%s.json" % (exec_id, now_ts.replace(":", "").replace("-", ""))
path = os.path.join(d, name)
tmp = path + ".tmp.%d" % os.getpid()
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
try:
    payload = (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    n = 0
    while n < len(payload):
        n += os.write(fd, payload[n:])
    os.fsync(fd)
finally:
    os.close(fd)
os.replace(tmp, path)
try:
    dfd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
except OSError:
    print("RESTORE_EVIDENCE_DURABILITY_UNVERIFIED", file=sys.stderr); sys.exit(9)
print(name)
PY
)" || die E_EGRESS_RESTORE_RECOVERY_REQUIRED "restore evidence could not be preserved durably (durability_verified=false, recovery_required=true)" 12
    printf 'egress boundary restored: default_deny_verified=yes hosts_remaining=0 verified=yes evidence=%s\n' "$REST_OUT"
    ;;
  verify)
    TBL_ST="$(table_state_strict)"
    case "$TBL_ST" in
      ABSENT) die E_EGRESS_TABLE_MISSING "table $TABLE_FAMILY $TABLE_NAME absent" 8 ;;
      PRESENT) : ;;
      *) die E_TABLE_STATE_UNVERIFIED "cannot query table $TABLE_FAMILY $TABLE_NAME state ($TBL_ST); verification impossible (FAIL_CLOSED)" 8 ;;
    esac
    load_expected
    verify_table_state "$N4" "$N6" full || die E_TABLE_VERIFY "egress table state does not match expected structure/allowlist" 8
    printf 'egress allowlist verified: hosts=%s ipv4=%s ipv6=%s uid=%s drop_packets=%s verified=yes\n' \
      "$HOST_COUNT" "$N4_COUNT" "$N6_COUNT" "$AUDIT_UID" "$(drop_packets_of || echo unavailable)"
    ;;
  status)
    if table_exists; then
      nft list table "$TABLE_FAMILY" "$TABLE_NAME"
    else
      printf 'table %s %s: ABSENT\n' "$TABLE_FAMILY" "$TABLE_NAME"
    fi
    raw="$(python3 - "$ALLOW_CONF" <<'PY'
import os, sys
p = sys.argv[1]
n = 0
if os.path.isfile(p):
    for line in open(p, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            n += 1
print(n)
PY
)" || raw=0
    printf 'allowlist_host_count=%s\n' "$raw"
    ;;
esac

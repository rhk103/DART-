#!/usr/bin/env python3
"""Builds contracts/c1-approval-and-authority-boundary.json (R2-B)."""
import json
import os

ROOT = "/workspace"
OUT = os.path.join(ROOT, "downloads/iaas-c1-r2-b-auth-binding-20261231")
R1_PATH = os.path.join(ROOT, "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-approval-and-authority-boundary.json")
GEN = "2026-12-31T15:45:00+09:00"

r1_bytes = open(R1_PATH, "rb").read()
import hashlib
r1_sha = hashlib.sha256(r1_bytes).hexdigest()
assert r1_sha == "0c44154a4b859d4307fb2f64d654c821139f88eb3f0d6c72e1f0ac93544d4077"
r1 = json.loads(r1_bytes)

cred_table = [
    {
        "credential_id": "GITHUB_TOKEN",
        "kind": "github_actions_ephemeral_repository_scoped_token",
        "issued_by": "GitHub Actions platform (automatic per job)",
        "issued_where": "workflow job runtime; permissions fixed by workflow `permissions:` blocks in the pinned workflow SHA",
        "holder": "job steps (Phase-1 / Phase-2 job processes only; never candidate process)",
        "repository_scope": {"iaas-sim": "contents: read; actions: read (metadata fetch step only)"},
        "repositories_without_access": ["iaas-evidence", "iaas-approvals", "iaas-anchors"],
        "repository_permissions_single_set": True,
        "other_permissions": "none (no packages, secrets, administration, workflows, issues, pull-requests)",
        "expiry": "scoped to the job; invalid after job ends",
        "storage": "injected by Actions runtime; supervisor scrubs from candidate env",
        "allowed_operations": ["checkout iaas-sim at pinned commit", "read workflow run metadata via GET /repos/{owner}/{repo}/actions/runs/{run_id} (SRC-WF-API)"],
        "forbidden_operations": ["write any repository", "write actions/secrets/workflows", "access approvals/anchors/evidence"],
        "revocation": "automatic at job end",
    },
    {
        "credential_id": "CRED-EVIDENCE-WRITER",
        "kind": "fine_grained_pat (primary) | GitHub App installation token (alternative, separate HK decision)",
        "issued_by": "HK organization owner, manually in GitHub UI (offline); never minted by any execution process",
        "issued_where": "GitHub settings (fine-grained PAT creation) by HK only; registered as repository secret in iaas-sim by HK",
        "holder": "Phase-1 consume job (consumption commit + consumption receipt) and Phase-2 root supervisor ONLY (candidate receipts, evidence export, final acceptance)",
        "repository_scope": {"iaas-evidence": "contents: read and write (Metadata: read)"},
        "repositories_without_access": ["iaas-sim", "iaas-approvals", "iaas-anchors"],
        "repository_permissions_single_set": True,
        "other_permissions": "none (no actions, administration, secrets, workflows, org permissions; no classic PAT scopes)",
        "expiry": "fine-grained PAT expires_at_utc set at creation: <= min(valid_window.end_utc + 24h, 7 days from creation); preferred <= 24h; created only after HK-D7 approval issuance",
        "storage": "GitHub Actions repository secret in iaas-sim (only HK admin can create/update); masked in logs; supervisor may materialise to root-only file mode 0600; removed from candidate env before candidate starts",
        "allowed_operations": ["createCommitOnBranch(expectedHeadOid) on iaas-evidence ledger/v1", "write consumption/receipt/evidence/link/acceptance paths in iaas-evidence"],
        "forbidden_operations": ["any write to iaas-approvals or iaas-anchors", "any write to iaas-sim", "workflow/secret/org administration", "mint new tokens/credentials"],
        "revocation": "HK revokes immediately after final acceptance commit or any block/abort; revocation recorded in DG-6 closure evidence",
    },
    {
        "credential_id": "CRED-HK-READER",
        "kind": "fine_grained_pat (primary) | GitHub App installation token (alternative, separate HK decision)",
        "issued_by": "HK organization owner, manually in GitHub UI (offline); never minted by any execution process",
        "issued_where": "GitHub settings (fine-grained PAT creation) by HK only; registered as repository secret in iaas-sim by HK",
        "holder": "Phase-1 and Phase-2 verification steps executed by the workflow/root supervisor ONLY (PRE-B approval read, anchor read); never candidate process",
        "repository_scope": {"iaas-approvals": "contents: read (Metadata: read)", "iaas-anchors": "contents: read (Metadata: read)"},
        "repositories_without_access": ["iaas-sim", "iaas-evidence"],
        "repository_permissions_single_set": True,
        "other_permissions": "none",
        "expiry": "same window rule as CRED-EVIDENCE-WRITER (<= valid_window.end_utc + 24h, absolute <= 7 days)",
        "storage": "GitHub Actions repository secret in iaas-sim (HK admin only); masked; scrubbed from candidate env",
        "allowed_operations": ["read approvals repo at pinned commits", "read anchors repo at pinned commits/heads"],
        "forbidden_operations": ["any write (approvals, anchors, evidence, sim)", "workflow/secret/org administration"],
        "revocation": "HK revokes after final acceptance or block; recorded in DG-6 closure evidence",
    },
    {
        "credential_id": "CANDIDATE_CREDENTIAL",
        "kind": "none",
        "issued_by": "not applicable",
        "issued_where": "not applicable",
        "holder": "product candidate process (uid iaas_exec)",
        "repository_scope": {},
        "repositories_without_access": ["iaas-sim", "iaas-evidence", "iaas-approvals", "iaas-anchors"],
        "repository_permissions_single_set": True,
        "other_permissions": "none — no GitHub token, no PAT, no git credentials, no OIDC request env (ACTIONS_ID_TOKEN_REQUEST_URL/TOKEN removed), no Actions env files, no docker socket",
        "expiry": "not applicable",
        "storage": "none",
        "allowed_operations": ["read approved input files", "write only approved candidate output slots within write policy"],
        "forbidden_operations": ["anything with authentication credential"],
        "revocation": "not applicable",
    },
]

contract = {
    "record_type": "IAAS_C1_APPROVAL_AND_AUTHORITY_BOUNDARY",
    "schema": "iaas-c1.authority-boundary.2",
    "revision": "R2-B",
    "generated_at_kst": GEN,
    "status": "R2_DESIGN_ONLY_NOT_IMPLEMENTED",
    "approval_issued": False,
    "addressed_findings": ["C1R1-N04"],
    "supersedes": {
        "r1_contract": "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-approval-and-authority-boundary.json",
        "r1_contract_sha256": r1_sha,
        "r1_defect": "n06_enforcement.credential_required assumed ONE fine-grained App installation token or PAT carrying Contents write on iaas-evidence AND Contents read on iaas-approvals/iaas-anchors simultaneously. GitHub tokens carry one permission set for the repositories they can access; per-repository differing permission levels are not provided by a single token.",
        "r1_fields_replaced": ["n06_enforcement.credential_required", "job_structure_n07.oidc_claims_to_verify (moved to identity contract)"],
    },
    "review_reply_source": {
        "path": "iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2/reply-raw.txt",
        "sha256": "d5b11459eaf0ec70b0b11b3d63b8e426f694265731e0a9e3ee1efd19d24c9bbb",
        "handover_version": "v14.12",
    },
    "github_capability_facts": [
        {
            "fact_id": "GF-01",
            "statement": "A fine-grained PAT is limited to resources of a single user or organization, can be further limited to specific repositories, and is granted one specific set of fine-grained permissions.",
            "source": "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens",
            "retrieved_at_utc": "2026-12-31T06:42:24Z",
            "page_sha256": "9f7c0b0bbc2a4ddc5f5f85d86d2f73ff45696d23dc65977f40a073ab0efe3ded",
        },
        {
            "fact_id": "GF-02",
            "statement": "When creating a GitHub App installation access token, the `repositories`/`repository_ids` body parameters restrict which repositories the token can access and the `permissions` body parameter restricts the token's permissions; the response contains the permissions the token has and the repositories the token can access; the token expires after 1 hour.",
            "source": "https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app",
            "retrieved_at_utc": "2026-12-31T06:42:24Z",
            "page_sha256": "0fe7da809be08bfbeb0d7a3ab610a61b573986e70e2341ac760707fe436a1602",
        },
        {
            "fact_id": "GF-03",
            "statement": "Neither token type provides per-repository differing permission levels within one token: a token carries ONE permissions list for all repositories it can access. Separate permission levels across repositories therefore require separate credentials with disjoint repository scopes.",
            "source": "reasoning from GF-01/GF-02 API shape (single permissions set + repository list); consistent with the Round 2 review finding C1R1-N04",
            "retrieved_at_utc": "2026-12-31T06:42:24Z",
            "derived": True,
        },
        {
            "fact_id": "GF-04",
            "statement": "The workflow GITHUB_TOKEN is scoped to the repository running the workflow and its permissions are set by the workflow/job `permissions:` keys; it cannot be used on other repositories.",
            "source": "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions",
            "retrieved_at_utc": "2026-12-31T06:42:24Z",
            "page_sha256": "d88d524278d4d1c858fb658ed57144732141403cf6c308f2cafdf612c4e3aee1",
            "derived": False,
        },
    ],
    "design_principle": "One credential = one repository scope group = one uniform permission set. Write and read boundaries are separated by separate credentials, never by repository-specific permission levels inside one token. No single token is asked to be write on iaas-evidence and read on iaas-approvals/iaas-anchors.",
    "prior_policy_change_notice": "R1의 기계 자격 1개 방침을 권한 경계별 복수 자격(GITHUB_TOKEN + CRED-EVIDENCE-WRITER + CRED-HK-READER, 후보 0)으로 변경한다. 이 방침 변경과 신규 자격 발급·저장소 2개 생성·secret 등록은 HK의 명시 결정 사항이며 이 문서는 아무것도 발급하지 않는다.",
    "review_role_mapping": [
        {"logical_role": "실행 코드 읽기", "credential": "GITHUB_TOKEN", "repositories": {"iaas-sim": "contents: read"}},
        {"logical_role": "원장·증거 쓰기", "credential": "CRED-EVIDENCE-WRITER", "repositories": {"iaas-evidence": "contents: read+write"}},
        {"logical_role": "승인·앵커 읽기", "credential": "CRED-HK-READER", "repositories": {"iaas-approvals": "contents: read", "iaas-anchors": "contents: read"}},
        {"logical_role": "제품 후보", "credential": "CANDIDATE_CREDENTIAL", "repositories": {}},
        {"logical_role": "HK 승인 주체", "credential": "HK_OPERATOR_INTERACTIVE (human only)", "repositories": {"iaas-approvals": "HK ONLY write", "iaas-anchors": "HK ONLY write"}},
    ],
    "credential_permission_matrix": {
        "columns": ["iaas-sim", "iaas-evidence", "iaas-approvals", "iaas-anchors"],
        "rows": [
            {"credential_id": "GITHUB_TOKEN", "iaas-sim": "contents: read; actions: read", "iaas-evidence": "no access", "iaas-approvals": "no access", "iaas-anchors": "no access"},
            {"credential_id": "CRED-EVIDENCE-WRITER", "iaas-sim": "no access", "iaas-evidence": "contents: read+write", "iaas-approvals": "no access", "iaas-anchors": "no access"},
            {"credential_id": "CRED-HK-READER", "iaas-sim": "no access", "iaas-evidence": "no access", "iaas-approvals": "contents: read", "iaas-anchors": "contents: read"},
            {"credential_id": "CANDIDATE_CREDENTIAL", "iaas-sim": "none", "iaas-evidence": "none", "iaas-approvals": "none", "iaas-anchors": "none"},
            {"credential_id": "HK_OPERATOR_INTERACTIVE (human, not a machine credential)", "iaas-sim": "HK admin", "iaas-evidence": "HK admin", "iaas-approvals": "HK ONLY write (manual publication)", "iaas-anchors": "HK ONLY write (manual publication)"},
        ],
        "note": "HK_OPERATOR_INTERACTIVE is HK's own interactive GitHub session used only for manual approval/anchor publication; it is never stored in Actions secrets, never placed on a VM, and never used by workflows.",
    },
    "credential_definitions": cred_table,
    "workflow_permissions_v2": {
        "workflow_top_level": "permissions: {}",
        "phase1_consume_job": {"contents": "read", "actions": "read (metadata fetch step only; optional if metadata recorded by independent post-run read)", "id-token": "write (OIDC claim evidence)", "other": "none"},
        "phase2_execute_job": {"contents": "read", "actions": "read (metadata fetch step only)", "id-token": "write (OIDC claim evidence)", "other": "none"},
        "candidate_process": "no GitHub token, no OIDC request env, no git credentials, no Actions env files, no docker socket",
        "note": "R1 Phase-1/Phase-2 job split and global concurrency group are retained; sequencing/ownership is governed by the R2-A contract.",
    },
    "r1_job_structure_retained_by_reference": {
        "source_r1_path": "downloads/iaas-c1-remediation-design-r1-20261231/contracts/c1-approval-and-authority-boundary.json#job_structure_n07",
        "retained_keys": ["chosen_model", "rationale", "global_serialization", "single_vm_isolation_requirements", "fallback_if_isolation_not_confirmed"],
        "superseded_keys": ["permissions (replaced by workflow_permissions_v2)", "oidc_claims_to_verify (replaced by c1-approval-publication-and-identity-contract.json run_identity.required_oidc_claims_v2: 14 claims, triggering_actor removed)"],
    },
    "alternative_github_app_option": {
        "status": "ALTERNATIVE_REQUIRES_SEPARATE_HK_DECISION_NOT_DEFAULT",
        "requirement": "If GitHub App installation tokens are used instead of fine-grained PATs, TWO separate apps are required: (1) C1 Evidence Writer App installed on iaas-evidence only with Contents: Read and write; (2) C1 HK Reader App installed on iaas-approvals and iaas-anchors with Contents: Read only. One app/token with mixed per-repository permission levels is forbidden.",
        "constraints": [
            "App private keys never enter any execution VM or repository secret; token minting is an issuer action.",
            "Installation tokens expire after 1 hour; the two-phase flow has a human HK anchor step between phases, so HK mints/attaches a fresh token for each phase (or per job) from outside the VM.",
            "If the 1-hour window cannot cover a phase, the fine-grained PAT option (primary) is used instead.",
            "Any per-request permission override headers or experimental token features are NOT assumed or used.",
        ],
    },
    "issuer_execution_separation": {
        "roles": {
            "credential_issuer": "HK (organization owner), manual GitHub UI/offline only; sole creator of PATs, secrets, repositories",
            "credential_store": "GitHub Actions repository secrets in iaas-sim; only HK admin can create/update; secret values never written to repo, ledger, evidence, logs or approval payload",
            "credential_consumer": "Phase-1 job, Phase-2 root supervisor, verification steps (all act inside Actions jobs)",
            "execution_subject": "workflow run identity proven by signed OIDC claims + job; candidate process uid iaas_exec with zero credentials",
            "verification_observer": "HK/Astra independent read-only verifier (post-run API metadata, permission snapshots)",
        },
        "rules": [
            {"rule_id": "SEP-01", "rule": "Execution VMs hold NO credential-minting capability: no org owner token, no GitHub App private key, no admin:org, no secrets: write, no actions: write, no workflows: write, no classic PAT."},
            {"rule_id": "SEP-02", "rule": "GITHUB_TOKEN is minted by the GitHub Actions platform; its maximum permissions are declared in workflow `permissions:` blocks fixed at the pinned workflow SHA; a job cannot expand its own GITHUB_TOKEN permissions."},
            {"rule_id": "SEP-03", "rule": "OIDC id-token: write only permits requesting a run-identity JWT from the GitHub OIDC issuer; it cannot write repositories or mint repository credentials, and no trust policy exchanging it for credentials exists in C1."},
            {"rule_id": "SEP-04", "rule": "CRED-EVIDENCE-WRITER and CRED-HK-READER are created manually by HK only; no script in the repo or workflow can create, list or export them; token values never appear in repository files, approval payloads, ledger, evidence, or logs (masked)."},
            {"rule_id": "SEP-05", "rule": "Phase separation: Phase-1 holds CRED-EVIDENCE-WRITER + CRED-HK-READER for consumption and PRE-B; Phase-2 holds CRED-HK-READER for anchor/PRE-B verification and CRED-EVIDENCE-WRITER only in the root supervisor for receipt/evidence/final acceptance; neither is ever passed to a candidate."},
            {"rule_id": "SEP-06", "rule": "Supervisor materialises any credential to a root-only 0600 file only if necessary and launches the candidate with a whitelisted environment that excludes all token, OIDC and Actions variables; candidate ubuntu uid iaas_exec cannot read root files."},
            {"rule_id": "SEP-07", "rule": "After the job ends the ephemeral VM is destroyed; HK revokes both PATs immediately after final acceptance or any block/abort and records revocation; expired/revoked tokens are never reused."},
            {"rule_id": "SEP-08", "rule": "Credential set, scope, expiry, secrets and repository creation changes are HK decisions; this document requests them but issues none."},
            {"rule_id": "SEP-09", "rule": "No machine credential may write iaas-approvals or iaas-anchors; approval/anchor publication is HK interactive only. This is the technical basis of APPROVAL_CHANNEL_ISOLATION."},
        ],
    },
    "effective_permission_verification": [
        {"item": "ledger token scope", "requirement": "CRED-EVIDENCE-WRITER can write iaas-evidence only", "verification_method": "read-only GET /repos/{owner}/{repo} with each credential; record `permissions` object + status; GET contents metadata at a pinned path", "expected_evidence": "iaas-evidence 200 push=true; iaas-approvals/iaas-anchors/iaas-sim 404", "failure_result": "BLOCKED (EXECUTOR_INDEPENDENCE_VERIFIED=false)"},
        {"item": "approval/anchor token read-only", "requirement": "CRED-HK-READER read-only on iaas-approvals and iaas-anchors", "verification_method": "read-only GET /repos/{owner}/{repo} per repo; record permissions object (push=false, admin=false, pull=true)", "expected_evidence": "approvals 200 push=false; anchors 200 push=false; evidence/sim 404", "failure_result": "BLOCKED"},
        {"item": "token issuer separation", "requirement": "token issuer is distinct from execution VM", "verification_method": "inventory of creator metadata (fine-grained PAT settings/approval page, GitHub App installation owner) + check VM has no admin:org, no app private key, no secrets: write", "expected_evidence": "issuer = HK account only; workflow permissions show none of admin/secrets/actions:write", "failure_result": "BLOCKED"},
        {"item": "no credential-minting key exposure", "requirement": "issuer keys absent from product and general execution environment", "verification_method": "static workflow/secret scan + runtime supervisor env/file checks + candidate env dump (keys redacted) for ABSENCE of token/private-key patterns", "expected_evidence": "zero app private keys; zero admin tokens; zero mint endpoints configured", "failure_result": "BLOCKED"},
        {"item": "candidate credential zero", "requirement": "candidate process holds zero auth credentials", "verification_method": "candidate-context observation: env whitelist dump (no TOKEN/OIDC/Actions vars), no readable root-only credential file (EACCES), no git credential helper, no docker socket", "expected_evidence": "0 auth env vars; 0 readable credential files", "failure_result": "BLOCKED"},
        {"item": "effective permission evidence per target", "requirement": "actual effective permission recorded per repository target", "verification_method": "store each API response raw body + sha256 + retrieved_at + credential_id in PRE-B/DG-6 permission evidence", "expected_evidence": "matrix equals credential_permission_matrix; any difference -> mismatch", "failure_result": "BLOCKED"},
        {"item": "credential expiry and revocation", "requirement": "credential lifetime bounded to execution window and revocation policy explicit", "verification_method": "record PAT `expires_at` / App token `expires_at`; compare to valid_window.end_utc; record revocation confirmation with timestamp", "expected_evidence": "expires_at <= min(valid_window.end + 24h, 7 days); revocation recorded after final acceptance/block", "failure_result": "BLOCKED"},
    ],
    "trust_zones": {
        "iaas-sim": {"owner": "HK", "content": "C1 workflow + adapter code + approval-bound input manifest + pinned input bundle", "executor_credential_scope": "GITHUB_TOKEN contents: read + actions: read (job-level, workflow repo only)"},
        "iaas-evidence": {"owner": "HK (admin)", "content": "ledger/v1 + evidence outputs + approval link + receipts", "executor_credential_scope": "CRED-EVIDENCE-WRITER contents: read+write on this repository only (Phase-1 job; Phase-2 root supervisor only)"},
        "iaas-approvals": {"owner": "HK only", "content": "HK-D7 approval payload, publication receipt, revocation register", "executor_credential_scope": "CRED-HK-READER contents: read only; no machine write exists"},
        "iaas-anchors": {"owner": "HK only", "content": "independent freshness checkpoints (payload + publication receipt)", "executor_credential_scope": "CRED-HK-READER contents: read only; no machine write exists"},
        "candidate_process": {"owner": "none", "content": "isolated uid candidate execution", "executor_credential_scope": "no repository credential, no token, no git auth, no OIDC env, no Actions env files, no docker socket"},
    },
    "authority_table": r1["authority_table"],
    "hk_approval_authenticity_n10_pointer": "Signature policy, unsigned acceptance conditions, trust limits and OIDC/metadata source separation are specified in c1-approval-publication-and-identity-contract.json (same directory).",
    "dispatch_logic": r1["dispatch_logic"],
    "hk_decision_items_not_approved": [
        "create repository iaas-approvals",
        "create repository iaas-anchors",
        "issue fine-grained PAT CRED-EVIDENCE-WRITER (or two GitHub Apps)",
        "issue fine-grained PAT CRED-HK-READER (or two GitHub Apps)",
        "register repository secrets in iaas-sim",
        "enable Actions / set workflow permissions",
        "any credential issuance, secret registration or repository change",
    ],
    "if_not_approved": "APPROVAL_ANCHOR_INDEPENDENCE=NOT_ESTABLISHED; EXECUTOR_INDEPENDENCE_VERIFIED=false; DISPATCH_ELIGIBLE=false; EXECUTION=BLOCKED",
    "status_labels": {
        "C1_IMPLEMENTATION": "NOT_IMPLEMENTED",
        "APPROVAL_ISSUED": False,
        "REAL_EXECUTION_LAYER_READY": False,
        "EXECUTION": "BLOCKED",
        "PRE_A": "NOT_RUN",
        "REAL_663": "NOT_RUN",
        "D03_ISOLATED": True,
        "D03_MIXED": False,
    },
}

with open(os.path.join(OUT, "contracts/c1-approval-and-authority-boundary.json"), "w", encoding="utf-8") as f:
    json.dump(contract, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("wrote authority contract; addressed:", contract["addressed_findings"])

# PATCH-08 — R2-B 설계 문서 문구 정정 (C1R2-N04)

| 항목 | 값 |
|---|---|
| 대상 원본(읽기 전용, 무수정) | `downloads/iaas-c1-r2-b-auth-binding-20261231/00-R2-B-AUTH-BINDING-DESIGN.md` |
| 원본 sha256 | `8d3f56d0942f519a364a15e25ec4a0a135eb606d062a5edf83962c4eeba4f7c9` |
| 대상 행 | L125 |
| 연결 지적 | C1R2-N04 (Medium) |
| 성격 | 의미 정정(구조 변경 아님) — 물리 저장소 수와 저장소 범위 그룹을 혼동한 표현 1건 |

## 교체할 행 (정확한 원문)

L125 원문:

```text
- 각 기계 자격은 **하나의 저장소 범위 + 하나의 균일 권한 집합**만 가진다. `CRED-EVIDENCE-WRITER`는 `iaas-evidence` 외 3개 저장소에 **접근 자체가 없다**(404).
```

R2.1 교체문:

```text
- 각 기계 자격은 **하나의 명시적 저장소 범위 그룹(집합) + 그 집합 전체에 균일한 하나의 권한 집합**만 가진다. `CRED-EVIDENCE-WRITER`는 `iaas-evidence` 외 3개 저장소에 **접근 자체가 없다**(404). `CRED-HK-READER`의 범위 그룹은 `iaas-approvals`·`iaas-anchors` 2개 저장소의 집합이며 두 저장소 모두 `contents: read`로 권한이 균일하다.
```

## 함께 확인한 사실

- 계약 `c1-approval-and-authority-boundary.json` L56 `design_principle`은 R2에서 이미 "One credential = one repository scope group = one uniform permission set"으로 정확했다. R2.1은 여기에 한글 정본(`design_principle_ko`, PATCH-07)과 `repository_scope_groups`(저장소 범위 그룹 목록)를 추가해 문서·계약·요약 문구를 같은 문장으로 통일한다.
- L121 권한표(`CRED-HK-READER`의 approvals/anchors `contents: read`)는 수정하지 않는다(실제 정책이 맞다).
- L127 방침 변경 고지의 "저장소 2개 생성"은 신규 저장소 2개(approvals·anchors) 생성에 관한 내용으로 정상이므로 수정하지 않는다.

## 검증

- `verify_r2_1_integrated.py` V-N04-02: R2-B 원본 권한 행렬에서 `CRED-HK-READER`가 정확히 두 저장소에 동일 `contents: read`, 나머지 `no access`임을 기계 확인.
- V-N04-04: R2.1 활성 계약 문구에 금지 표현("토큰 1개당 저장소 1개" 등) 미사용 확인.

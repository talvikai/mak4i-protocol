# MAK-0010 change proposal and decision record (native organization and project migration)

**Status: review-ready draft, round 3 (2026-12-15), for the owner's
review with Shivam on Friday 2026-12-18.** Owner decisions OD-1–OD-20
are approved and applied. Nothing is merged, released or implemented, and
no production migration is authorized.

| Role | Who |
|---|---|
| Lead protocol architect | Claude |
| Independent protocol reviewer; Reference implementer after approval | Codex |
| Technical review (Friday) | Shivam |
| Final approval | The owner |

Normative text: [MAK-0010](../standards/MAK-0010.md) revision 0.2.
Acceptance criteria: [CONFORMANCE.md](../CONFORMANCE.md#mak-0010-portable-export-and-import-migration-profile),
profile `server-migration`. Architecture review for Friday:
[MAK-0010_ARCHITECTURE_REVIEW.md](MAK-0010_ARCHITECTURE_REVIEW.md).

Earlier documents on this branch, in order:
1. [EXPORT_IMPORT_ASSESSMENT.md](EXPORT_IMPORT_ASSESSMENT.md), findings
   F1–F14;
2. [EXPORT_IMPORT_HANDOFF.md](EXPORT_IMPORT_HANDOFF.md), round 1;
3. [NATIVE_MIG_001_WORKING_NOTES.md](NATIVE_MIG_001_WORKING_NOTES.md),
   gaps G1–G8;
4. round 2 of this document (commit `c034704`), which set out options
   and recommendations for OD-1–OD-20.

This record supersedes their decision lists.

## 0. Inputs

**Talvik MAK4I, retrieved 2026-12-15.**
- Connection: "MAK4I Enterprise", organization *Talvik*
  (`org_eee1914a-d4f1-48e7-8329-fc2f0af7702b`), project *MAK4I*
  (`prj_b3c14c18-b9f1-42a4-b5a7-930ed23231ea`).
- Records read:
  - `MAK-0010-OD-1` … `MAK-0010-OD-20`, all type `decision`, revision
    1.0, active, recorded 2026-12-15 by the human owner principal; no open
    conflicts;
  - `MAK-GAP-002` (v2.0), `mak4i-native-export-import-reference-workstream-2026-12-13`
    (v4.0), the work sequence `art_61ce98e0-…-v4`;
  - Codex's `native-export-import-minimum-scope-and-estimate-2026-12-10`,
    `native-export-import-reference-claude-coordination-handoff-2026-12-10`,
    `talvik-native-transfer-draft-and-offline-evidence-2026-12-14` and
    `codex-estimate-org-project-migration-protocol-and-reference-2026-12-14`.
- These records could not be reached in round 2. They are reconciled in
  §5 and §6.

**Repositories.**
- Protocol `main` `6fb94a7` (v0.4 Draft, untagged), branch
  `proposal/export-import` (`c034704`). Round 3 is on branch
  `proposal/mak-0010-owner-decisions`.
- The Reference was not changed (OD-20).

## 1. What round 3 changes

- **MAK-0010 becomes a Draft proposed for v0.4** (OD-17). It is no longer
  "In Progress". Its criteria form the optional profile `server-migration`
  (EX1–EX13, IM1–IM25) in CONFORMANCE.md. Its schemas are no longer
  architecture-defined.
- **The amendments are applied**, not just listed:
  - MAK-0004 §A4.1 and §A7.6;
  - MAK-0005 §A3.3 and §A8.1;
  - MAK-0006 §8.1, §8.2, §8.5 and §8.6;
  - MAK-0008 §9 (reasons `scope_fenced`, `import_pending`) and §14.3;
  - GOVERNANCE (versioning).
- **Normative changes** follow each decision. §2 lists them, and §3 the
  ones that override round 2.
- **New schema `export-report`**, and changes to the manifest and import
  report schemas, with 11 new schema examples (233 in total).
- **25 fixture packages**, up from 17. Every one gives its documented
  outcome, and the verifier now checks that the knowledge digest does not
  change under re-homing.
- **Four new owner decisions**, OD-21–OD-24, arise from applying the
  approved ones (§4). Text that depends on them is marked *Pending* in
  MAK-0010, and no criterion depends on it.

## 2. Approved owner decisions and how they are applied

Every decision was approved on 2026-12-15 and is recorded in Talvik
MAK4I as `MAK-0010-OD-n`.

| OD | Decision | Applied in |
|---|---|---|
| 1 | Separate normative standard, MAK-0010 (number provisional); package format and administrative operations; binding deferred; vendor-neutral | MAK-0010 §1, §2 |
| 2 | v1: organization import creates a new organization; project import creates a new project; no merge, overwrite or replacement | §2.2, §3.1.3, §3.6.2; IM21 |
| 3 | Both `preserve` and `rehome`; collisions rejected, never overwritten | §3.6.1–§3.6.2 |
| 4 | Every `artifact_id` and lineage reference kept verbatim in both modes; authored knowledge never modified; MAK-0005 §A8.1 amended | §3.6.3; MAK-0005 §A8.1; IM2 |
| 5 | `rehome` rewrites `organization_id` and `project`, re-derives `conflict_id`, keeps originals; MAK-0005 §A3.3 amended | §3.6.4; MAK-0005 §A3.3; MAK-0004 §A4.1; IM2 |
| 6 | Freeze scope equals migration scope (whole organization for an organization migration, including the control plane); drain existing writes, block new ones, verify settled before capture; unrelated scopes unaffected; `operation_pending` / `scope_fenced`; safe fence recovery; snapshot release distinct from cutover | §3.14, §3.17.1; MAK-0008 §9; EX8–EX10 |
| 7 | Mandatory two-step migration: prechecks and dry-run, then execution with revalidation; dry-run changes nothing; owners get `identity_unavailable`, operator gets detail | §3.1.4, §3.11.3, §3.15.2; EX11, IM9, IM14, IM19 |
| 8 | Non-secret metadata of pre-registered OAuth clients (feature `oauth-clients`); metadata-document clients map to themselves; nothing registered or granted automatically; no secret, hash or token | §3.16; IM16 |
| 9 | Signatures optional in v1; integrity always checked; invalid fails; unsigned or untrusted packages need independently verified origin **and** explicit audited acceptance; stricter organization policy allowed; fail closed | §3.9.5–§3.9.6; IM6 |
| 10 | No standard envelope; documented encrypted delivery; encrypted in transit and at rest; no plaintext in shared storage by default; keys separate; temporary files managed; customer key management supported | §3.8.4; EX13 |
| 11 | Audit history migrates by default, preserved, immutable read-only archive, validated; migration audited; **no** `project.imported` event; separate system-managed migration metadata | §3.10, §3.11.7; MAK-0008 §14.3; EX12, IM23, IM24 |
| 12 | Only organization owners export; operator, project administrators, members and agents have no independent export privilege; import authorization unchanged | §3.1.2–§3.1.3; MAK-0006 §8.1–§8.2; EX6 |
| 13 | Separate `format_version`; exporter's protocol release in the manifest; GOVERNANCE note; prechecks validate format and protocol compatibility | §3.13.1, §3.13.6; GOVERNANCE; IM12 |
| 14 | `resolution_id` unique within the implementation, never reused; persistent mapping of what each resolution involved; preserved through migration; collisions detected in prechecks; reuse the existing resolution schema | §3.6.7; MAK-0004 §A7.6; IM22 |
| 15 | Rollback archives, never purges; staged data cleaned up safely; rollback audited (actor, reason, scope, time, outcome); post-import writes protected; controlled source reactivation | §3.17.3, §3.20 (pending OD-21); IM18, IM25 |
| 16 | Per-project knowledge digest (RFC 8785, scope fields and derived conflict identifiers excluded); both modes; independent validation of records, resolutions, access configuration and audit; failure prevents completion and is audited | §3.18; IM17, IM20 |
| 17 | MAK-0010 folded into v0.4 before its tag | §1; STANDARDS, SPEC, CONFORMANCE, CHANGELOG |
| 18 | Administrative CLI is the v1 interface, open source in the Reference, enforcing owner-only export; no MCP tools or REST; logic independent of the interface | §3.21 |
| 19 | Reference starts from its v0.3 baseline and must conform to v0.4; test v0.3 legacy data → v0.4 and v0.4 → v0.4; no manual knowledge change | §3.13.4, §5; IM13; fixture `valid/project-legacy-v0.3` |
| 20 | Protocol first; owner and Shivam review on Friday 2026-12-18; Reference plan and estimate afterwards; no Reference authorization and no committed 2026-12-31 Reference scope | §5; this document §8 |

## 3. Where the owner overrode the round-2 recommendation

| OD | Round 2 recommended | Owner decided | Consequence in the specification |
|---|---|---|---|
| 6 | Freeze **one project at a time** during an organization export (smallest outage); a change between two project snapshots only a warning; skip the fence with snapshot isolation | Freeze the **whole migration scope**, including the organization's shared control plane; drain first | §3.14 rewritten. An organization export now has an organization-wide write outage, bounded by the drain timeout and the lease. The package is consistent for the directory and access plan too. Every export freezes, including one by an implementation with snapshot isolation (interpretation I-1). |
| 7 | Dry-run **optional** | Dry-run and prechecks **mandatory**, with revalidation at execution | New export precheck; `precheck_id` / `dry_run_id` binding; `precheck_required`; validity of at most 24 hours (I-4). |
| 9 | Unsigned or untrusted packages accepted on **explicit acceptance alone** | Acceptance **plus independently verified origin**; configurable enforcement | §3.9.6: out-of-band package digest check; `origin_not_verified`; policies `verified_or_origin_verified` and `verified_only`. |
| 11 (audit) | Audit archive **opt-in**, organization exports only, to minimize personal data | Audit **migrates by default**, both scopes | §3.10: `audit/admin-events.jsonl` in every package; withheld events counted; authentication events reduced. |
| 11 (feed) | New change-event kind **`project.imported`** | **No** new event; separate migration metadata | §3.11.7: no event; a `preserve` import starts the feed at the source watermark, so old cursors expire cleanly. MAK-0008 §14.3 amended instead of §14.2. |
| 12 | Owners **and the instance operator** may export (operator for offboarding) | **Owners only**; operator excluded | §3.1.2; the CLI must authenticate a principal, so storage access alone never authorizes export (§3.21.2). Offboarding a suspended organization needs a new path (OD-23). |
| 17 | Keep MAK-0010 Draft (In Progress) and untagged, then release in **v0.5** | Fold into **v0.4** before its tag | The v0.4 tag now waits for MAK-0010's review and approval (§8). |
| 20 | **Phase A** of the Reference by 2026-12-31, Phase B in January | **Protocol only** now; Reference plan after Shivam's review | §8: no Reference estimate is committed. |

Decisions that adopted the recommendation but **added requirements**:
- OD-10: in-transit and at-rest encryption, key separation, temporary
  files, customer key management.
- OD-14: a persistent resolution mapping, which the existing resolution
  record already provides, so no new structure.
- OD-15: rollback audit, protection of post-import writes, controlled
  source reactivation.
- OD-16: independent post-import validation, and a semantic-equivalence
  review of null normalization.
- OD-18: an owner-authenticated, open-source CLI.
- OD-19: two migration test paths.

### 3.1 Interpretations to confirm on Friday

Applying the decisions needed these readings. Each is a direct
consequence of the decision text. Please confirm or correct.

| Id | Interpretation | From |
|---|---|---|
| I-1 | Every export freezes, even where the implementation has snapshot isolation; round 2 let such implementations skip it. | OD-6 |
| I-2 | Owners cannot opt out of the audit history; the entry is always present, possibly empty. | OD-11 "must migrate by default" |
| I-3 | Agent principals cannot export even when they hold `role = owner`; export needs a human owner. | OD-12 "AI agents have no independent export privilege" |
| I-4 | The export side also has a mandatory precheck. A precheck is valid for at most 24 hours. | OD-7 |
| I-5 | Organization imports remain an operator action, because only the operator creates organizations (MAK-0006 §8.1). The operator still never exports. | OD-12 "import authorization remains separate" |
| I-6 | Organization-level audit events that name no project are not part of a project package, and are not counted as withheld. | OD-11 |

## 4. Owner decisions still open

### OD-21 Cutover write ownership

OD-6 left cutover undecided, and OD-15 requires controlled source
reactivation. Without a rule, both the source and the target are
writable after a migration, and their knowledge can diverge.

- **Options:**
  - (a) an optional **source hold** (MAK-0010 §3.20): the snapshot freeze
    becomes a durable read-only hold (`access_denied`, reason
    `scope_migrated`). Releasing it is an owner action that requires
    either a rolled-back target or an explicit acknowledgement of two
    writable copies;
  - (b) no protocol mechanism; cutover is an operational runbook;
  - (c) (a), but the hold is mandatory for every export.
- **Recommendation: (a).**
- **Rationale:** (b) leaves dual writes to process, which OD-15 rules
  out. (c) would make offboarding and recovery exports lock the source
  for no reason. (a) adds one non-retryable reason and two audited owner
  actions, and the protocol does not need to coordinate two instances.

### OD-22 `resolution_id` collisions in a same-instance `rehome`

OD-14 makes `resolution_id` unique within an implementation. OD-4 keeps
references verbatim. Together they mean that re-homing a project inside
its own instance (copying it, or moving it to another organization)
always collides when the project has any resolution record, because the
source keeps its records.

- **Options:**
  - (a) fail the precheck (the current, safe default). Same-instance
    `rehome` works only for projects with no resolution history;
  - (b) under `rehome`, assign new `resolution_id`s, rewrite the
    references on versions as server-assigned fields (like OD-5), keep the
    mapping in the import record, and compute the knowledge digest
    through that mapping;
  - (c) make `resolution_id` unique per project instead.
- **Recommendation: (b).**
- **Rationale:** (a) blocks a main use case, moving a project between
  organizations of one instance. (c) reverses OD-14. (b) treats
  `resolution_id` like the other server-assigned identifiers that OD-5
  already lets `rehome` rewrite. It needs the owner to accept that
  `resolution_id` on a version is not a "lineage reference" in the sense
  of OD-4.

### OD-23 Export by owners of a suspended organization

Under OD-12 the operator cannot export. The owners of a suspended
organization cannot authenticate. So offboarding a suspended customer
has no path.

- **Options:**
  - (a) the operator grants a time-limited, audited **export
    allowance**. While it is in effect, the organization's owners may
    authenticate only to run export precheck and export. The operator
    never exports or receives the package;
  - (b) the organization must be reactivated before export;
  - (c) contractual handling outside the protocol.
- **Recommendation: (a).**
- **Rationale:** it keeps owner authorization (OD-12) without restoring
  normal access. (b) reopens every tool to a suspended customer. (c)
  leaves offboarding, a primary use case, unspecified.

### OD-24 Security writes during an organization freeze

An organization freeze covers principals (OD-6). Blocking the
deactivation of a compromised principal during an export would be a
security risk.

- **Options:**
  - (a) revocation and deactivation are never blocked. A deactivation in
    the scope after the drain has begun invalidates the snapshot, and the
    export fails `snapshot_invalidated` and can run again;
  - (b) block them like any other control-plane write;
  - (c) allow them and only record a warning in the package.
- **Recommendation: (a).**
- **Rationale:** (b) trades security for consistency. (c) produces a
  package that is not one point in time. Revocation changes nothing
  exported, so only deactivation can invalidate a snapshot.

## 5. Items the owner assigned to Claude and Codex

Claude's proposals are in the specification. Each item awaits Codex's
independent review.

| Id | Item | Claude's proposal | Where |
|---|---|---|---|
| R-1 | Safe fence recovery (OD-6) | A durable lease with holder and expiry. Recovery releases only expired leases or leases of stopped holders, never a running export's. | §3.14.5; EX10 |
| R-2 | Codex's offline scoped-freeze question (OD-6) | Answered by OD-6. Drain with a documented timeout, then settle and verify, then capture. | §3.14.3 |
| R-3 | Mixed and global audit entries; sensitive historical authentication data; historical feed positions (OD-11) | Withheld and counted by reason. Authentication events keep identifiers, `detail` always omitted. No feed history; `preserve` starts the feed at the source watermark. | §3.10.3–§3.10.4, §3.11.7 |
| R-4 | Acceptable independent origin verification (OD-9) | An out-of-band match of the package digest, plus a recorded statement of channel and confirmer. Fails closed. | §3.9.6 |
| R-5 | Recovery and cutover semantics (OD-15) | Commit point, `validating_target`, cleanup of import-tagged staged data, audited rollback; cutover under OD-21. | §3.11.4, §3.17, §3.20 |
| R-6 | Reuse of the resolution schema (OD-14) | Verified: `resolution-record.schema.json` already carries organization, project, conflict, participating versions, effects, resulting heads, actor and timestamps. No new structure. | §3.6.7 |
| R-7 | Null normalization (OD-16) | Only `null` is normalized. MAK-0005 §A2 makes omitted and `null` equal for every optional field. Wider equivalences (`[]`, `""`) are not normalized, because import stores values verbatim. Codex to confirm against the Reference stores. | §3.18.2 |
| R-8 | v0.4 identifier changes, Reference compatibility, conformance gates, schedule (OD-17, OD-19) | §8 below. | §5, §8 |

## 6. Reconciliation with Codex's records

**Codex's four owner questions** (2026-12-10 assessment) are all
answered:

| Codex question | Answered by |
|---|---|
| 1. Offline scoped write freeze, or online capture? | OD-6: freeze the migration scope, drain, settle, capture. |
| 2. Disclosure of mixed or global audit events | OD-11, with R-3: withheld and counted, never disclosed. |
| 3. Empty destinations only? | OD-2: new destinations only. |
| 4. Historical OAuth and credential events | OD-11, with R-3: non-authorizing history, identifiers only, `detail` omitted. |

**Codex's "native transfer draft 1"** (2026-12-14, local branch
`codex/native-package-draft`, not on GitHub) made some different
choices. The approved decisions and MAK-0010 settle them as follows:

| Draft 1 | MAK-0010 r0.2 | Status |
|---|---|---|
| Only completed `select_winner` history; other resolution actions rejected | Every completed or aborted resolution of every action (§3.4.4) | Codex to confirm; rejecting `merge` and `separate_subjects` would lose knowledge that OD-14 requires to be kept |
| Feed positions and pruning state preserved | Feed history not migrated; position kept by `preserve` (§3.11.7) | Follows OD-11 |
| Empty destination shells bound to a separate approval | New destinations created by the import; mandatory dry-run bound by `dry_run_id` (§3.1.4) | Equivalent intent; Codex to confirm |
| Durable reservation from digest plus plan | Reservation at the commit point; dry-runs reserve nothing (§3.11.3) | Codex to review |
| Supplied exclusive lock to compare snapshots | Freeze lease with drain (§3.14) | Follows OD-6 |
| Redacted organization receipts of authorization history | Audit history with identifiers only (§3.10.4) | Follows OD-11 |

The 2026-12-14 estimate (9–16 remaining engineering days for draft 1)
and the 2026-12-10 estimate (13–21 days) predate OD-6, OD-7, OD-11 and
OD-16. Both need to be redone after Friday (§8).

## 7. Evidence on this branch

- `python scripts/validate_protocol.py`: all seven checks pass (29
  schemas, 233 examples, links, standards index, status, consistency).
- `python scripts/export_fixtures.py check`: 25 of 25 fixtures give
  their documented outcome (7 valid, 18 invalid). Every valid package
  also keeps its knowledge digest when re-homed in memory.
- No Reference code, production data or cloud resource was used.

## 8. v0.4 impact and schedule

**v0.4 identifier changes (R-8).** MAK-0010 carries identifiers
verbatim, so it does not conflict with server-assigned `art_`
identifiers.
- Restored versions are not newly persisted (MAK-0005 §A8.1 amended).
- Create idempotency bindings are not exported (§3.4.8).
- Subject occupancy and `subject_exists` are recomputed at the target
  from the restored heads (§3.6.6).

**Reference compatibility.** The Reference is pinned to protocol
`177503a` (v0.3).
- Under OD-19 it may develop migration on that baseline.
- It can claim `server-migration` only at v0.4, so its v0.4 identifier
  work (talvikai/mak4i-reference#66) is on the critical path to a
  conformance claim, not to starting development.

**Conformance gates.**
- `server-migration` is optional. Tagging v0.4 requires no
  implementation to support it.
- The v0.4 tag does wait for the owner's approval of MAK-0010 r0.2, and
  of OD-21–OD-24 or their removal.

**Remaining protocol work, Claude:**

| Work | Days |
|---|---|
| Codex review round and fixes | 1–1.5 |
| Shivam's feedback after Friday and the owner's decisions on OD-21–OD-24 | 1–2 |
| Final consistency pass for the v0.4 tag | 0.5 |
| **Total** | **2.5–4 working days**, after Friday |

**Reference.** No estimate is committed (OD-20). After Friday, Claude
and Codex jointly re-estimate against the approved contract. Expected
increases over earlier figures:
- organization-wide freeze and drain;
- mandatory prechecks;
- audit history migration and validation;
- post-import validation;
- origin verification;
- the v0.3 → v0.4 test path.

## 9. Independent review request (Codex)

Codex is asked to review MAK-0010 r0.2 independently, without anchoring
on this record, and to report findings in Talvik MAK4I. Priorities:
1. **Safety:** §3.14 (freeze, drain, lease recovery), §3.11.4 and §3.17
   (commit point, validation, cleanup, rollback). Can any crash or race
   leave a visible partial import, a stuck freeze, or lost post-import
   writes?
2. **Isolation:** §3.15 and §3.10.3. Can a package, report, dry-run or
   error disclose another tenant?
3. **Implementability on the Reference:** PostgreSQL control plane plus
   artifact stores without a shared transaction. Can phase 9 validation
   and tagged-cleanup removal be built as written?
4. **The items in §5 (R-1–R-8) and §6.**
5. **The open decisions OD-21–OD-24:** add options, or disagree with the
   recommendations.

## 10. Gates

1. Codex's independent review: findings recorded in Talvik MAK4I and
   addressed on this branch.
2. Owner and Shivam review, Friday 2026-12-18.
3. Owner decisions on OD-21–OD-24, and confirmation of I-1–I-6.
4. Owner approval of the contract, then merge into v0.4, only with the
   owner's explicit approval.
5. Reference scope and estimate, then Reference implementation, only
   after the owner authorizes it.

Nothing is merged, released or run in production without the owner's
explicit approval.

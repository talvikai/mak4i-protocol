# NATIVE-MIG-001: working notes (pre-reconciliation)

Superseded: §2 is now normative text in MAK-0010 §3.14–§3.19, revised by the approved owner
decisions of 2026-12-15, and §3 is folded into
[MAK-0010_CHANGE_PROPOSAL.md](MAK-0010_CHANGE_PROPOSAL.md) (OD-6, OD-7, OD-8, OD-14). Note that OD-6
replaced the one-project-at-a-time fence described here.

Status: **working notes. Not reconciled with Codex's assessment, and not
approved.**

- **Developer:** Claude.
- **Independent reviewer:** Codex.
- **Final approval:** the owner.

MIG-002 remains paused. No production change is proposed or authorized.

## 0. Blocker: the source material could not be retrieved

The assignment names
`native-export-import-minimum-scope-and-estimate-2026-12-10` in Talvik's
MAK4I project as the primary input. It also cites MIG-002 findings,
Codex's minimum safe scope and four outstanding owner decisions. None of
these could be read from this session:

- **MAK4I.** The only MAK4I connection available is "MAK4I Enterprise"
  (organization *WD Technology Solutions LLC*). It is a different trust
  boundary from Talvik's organization.
  - A lineage lookup of that identifier in all five of its projects
    returned nothing.
  - Nothing was written to that connection.
- **GitHub.** `talvikai/mak4i-protocol` and `talvikai/mak4i-reference`
  were fetched. Neither has a branch or file mentioning MIG-002, NATIVE-MIG
  or the assessment.
- **claude.ai artifacts.** No artifact of that name exists.

So this document does **not** restate Codex's four decisions. Section 3
lists the decisions this design needs as Claude sees them, so that they
can be matched to Codex's four once the assessment is available.

## 1. Coverage of the assignment by the existing draft

The baseline is the local proposal branch `proposal/export-import`
(commit `3dacf52`, not pushed). It contains:
- MAK-0010 (Draft, In Progress);
- four architecture-defined schemas;
- 16 fixtures;
- the handoff in `docs/EXPORT_IMPORT_HANDOFF.md`.

| Assignment topic | Draft coverage | Gap (addressed in §2) |
|---|---|---|
| Organization and project export/import semantics | MAK-0010 §3.1, §3.4, §3.5 | — |
| Scope-specific write fencing and consistency | §3.4.6 says "one point in time" but leaves the mechanism open | **G1** fence semantics and error contract |
| Portable package format and versioning | §3.2, §3.3, §3.13 | — |
| Identity and permission mapping | §3.6, §3.7 | **G4** same-instance auto-proposals |
| Lifecycle, lineage and provenance | §3.4.1–§3.4.3, §3.6.3–§3.6.5 | — |
| Conflict and governance history | §3.4.4, §3.6.4, §3.10 | — |
| Tenant isolation and disclosure prevention | Partial: §3.7.1 directory scope | **G2** collisions and dry-run as an existence oracle |
| OAuth and credential reconciliation | §3.8 excludes secrets; reconciliation is not specified | **G3** |
| Import validation and dry-run | §3.11 | — |
| Collision detection | §3.6.2, §3.11.6 | **G5** complete collision catalogue |
| Interrupted import recovery | §3.11.4 | **G6** explicit state machines (export and import) |
| Migration audit and security | §3.1.3 | **G7** package handling, report access, security events |
| Error contracts | §3.12.3 report codes only | **G8** mapping to the MAK-0008 error model |

## 2. Proposed additions (to be reconciled with Codex's minimum scope)

### G1. Scope-specific write fencing

- **Fence unit: one project.** An export of project P places a *fence* on
  P only. While P is fenced:
  - reads of P continue;
  - writes to P (create, supersede, resolve) fail without effect;
  - other projects, and organization administration outside P, are
    unaffected.

  An organization export fences each project for the duration of its own
  snapshot, one project at a time or all together. The choice is EI-D20
  below.
- **Writes refused by a fence.** They fail with the existing retryable code
  `operation_pending` and a new reason, `scope_fenced` (additive, MAK-0008
  §9). This matches its meaning: not settled yet, retry later. The error
  discloses nothing beyond what the caller can already see in P.
- **Fence lifetime.**
  - A fence is a lease with an implementation-defined maximum duration. It
    is visible to owners and operators.
  - It is released when the export reaches a terminal state, or when the
    lease expires. Expiry fails the export.
  - A fence never outlives its export.
  - Fence set, release and expiry are admin events.
- **Organization-level consistency.** The directory and access plan are
  read inside the same snapshot as the last project. A grant changed
  between two projects' snapshots is reported in `manifest.warnings`. The
  whole organization is never frozen.
- **Alternative without a fence.** An implementation with snapshot
  isolation may skip the fence, provided the package equals a single
  committed state. MAK-0010 already allows this. The fence is the
  conformance-safe default for stores without multi-object transactions,
  such as the Reference stores.
- **Import target.** During import, the target project is invisible until
  the commit, as MAK-0010 §3.11.4 already requires. Nothing can write to
  it, so it needs no fence.

### G2. Tenant isolation and disclosure prevention

- **Collision oracle.** In `preserve` mode, an `identity_collision` tells
  the caller that an identifier exists *somewhere on the instance*,
  possibly in another tenant. Dry-run would make this an unlimited probe.
  Proposal:
  - An owner may use `preserve` only for identifiers that are absent
    instance-wide. Any collision is reported to the owner as
    `identity_unavailable` ("cannot preserve identifiers; use rehome"),
    without saying where or why.
  - The detailed `identity_collision` (which identifier, same organization
    or another) is reported only to the instance operator.
  - Dry-runs are rate-limited and audited like imports.
- **Package contents.** A project package contains only:
  - its own organization's record;
  - the principals it references;
  - its own data.

  Never another organization's identifiers. Already stated in §3.7.1. Proposed criterion EX7: a project package
  contains no identifier of another organization.
- **Import report.** The report is readable only by the importing actor,
  the target organization's owners and the operator. It never contains
  target data outside the newly created projects.
- **Cross-organization import.** An import into organization B of a
  package from organization A is a legitimate transfer. Only owners of B,
  or the operator, can do it. The package's source identifiers become
  visible to B's owners through the mapping, which is acceptable because
  the package holder already had them.
- **Organization knowledge (MAK-0009).** A project import never brings in
  organization artifacts or rules of the source organization unless an
  owner of the target includes them explicitly. This is §3.7.5, unchanged.

### G3. OAuth and credential reconciliation

- **Nothing is transferred.** No credential, OAuth authorization, token,
  code or client secret leaves the source (§3.8). After any import:
  - every target principal authenticates only with target credentials;
  - no source token works at the target. Token resource binding already
    ensures this across deployments (MAK-0008 §6.6).
- **OAuth client registrations.**
  - *Pre-registered clients* are exported as non-secret metadata (client
    name, redirect URIs, grant types) in the access plan, never their
    secret. An owner may re-register them at the target, which yields a
    new `client_id` mapped in the import record.
  - *Client ID Metadata Document clients* are identified by an HTTPS URL
    and are portable as they are. A client policy naming one can be
    proposed for application without remapping.
  - *Dynamically registered clients* are not exported. No policy can name
    one (MAK-0006 §5.7.1).
- **Client policies.**
  - A `credential` policy can never be applied as-is, because the
    credential does not exist at the target. The owner re-targets it to a
    new credential of the mapped principal, or drops it.
  - An `oauth_client` policy is applied after its client is mapped.
  - Restriction mode `on` is preserved (§3.7.4). Until policies are
    applied, mapped principals have no access through any client: fail
    closed.
- **Same-instance recovery (`preserve` into the source instance).**
  - Principals and clients may still exist. The importer *proposes*
    identity mappings for principals and clients whose identifiers exist
    unchanged in the target organization.
  - The owner confirms them; they are never applied automatically.
  - Existing credentials and authorizations of those principals keep
    working for their *other* projects. They reach the restored project
    only once grants are applied. Nothing is revoked, unlike the
    Reference's physical restore, which revokes all OAuth.
- **Offboarding recipients** receive no credential material and need
  none to read the package.

### G4. Identity mapping proposals

Extends §3.7.3. An importer MAY generate mapping **proposals**:
- by identical `principal_id` within the same organization and instance;
- by identical `agent_id` within the target organization.

The importer MUST NOT propose mappings by display name or email. Every
proposal needs owner confirmation, and confirmation is an admin event
(`import.mapping.confirm`).

### G5. Collision catalogue

| Collision | Detected at | Outcome |
|---|---|---|
| Package digest already imported into the target organization | §3.11.6 | `already_imported` (`rehome` without confirmation); `identity_unavailable` (`preserve`) |
| Organization or project identifier exists (`preserve`) | Phase 6 | `identity_unavailable` to owners; `identity_collision` with detail to the operator (G2) |
| Duplicate `artifact_id` within a project of the package | Phase 5 | `package_invalid` |
| `resolution_id` duplicated in the package, or already used in the target instance (`preserve`) | Phases 5 and 6 | `package_invalid` / `identity_unavailable`. *Finding:* the protocol does not state the uniqueness scope of `resolution_id`. |
| `agent_id` of a principal to be created already used in the target organization | Mapping | Owner chooses another `agent_id` (§3.7.3); never reassigned |
| Source `principal_id` equal to an unrelated target `principal_id` | Mapping | Never treated as the same principal without confirmation (§3.6.5) |
| `conflict_id` after re-homing equal to an existing one | Impossible | It includes the new project identifier |
| Subject keys differing only in case (pre-v0.4 data into v0.4) | Recompute | Reported as recomputed open conflicts; never merged |
| Target organization's distributable artifact with the same identifier (MAK-0009) | Phase 6 | `identity_unavailable`; organization knowledge is never merged |

### G6. State machines

**Export**

```
requested ──authorize──▶ fencing ──fence held──▶ settling ──pending ops done──▶ snapshotting ──▶ packaging ──▶ completed
    │                      │                        │                              │                 │
    └──denied──▶ failed ◀──┴──── lease expiry / error / unsettleable op ───────────┴─────────────────┘
(fence released on entry to completed or failed)
```

**Import**

```
requested ─▶ validating (phases 1–6) ─▶ planned ─┬─(dry-run)──────────────▶ reported
                │                                └─(import)─▶ committed ─▶ staged ─▶ completed
                └──────────▶ failed (no governed data written)   │            │
                                                                 └────────────┴─▶ recovering ─▶ completed | abandoned
```

- `committed` is the commit point: the import record exists in state
  `pending` with every target identifier fixed.
- After the commit point, only `completed` or `abandoned` are terminal.
  `abandoned` is allowed only when the package is no longer available.
  Staged data is removed; it was never visible.
- Recovery runs at start-up and when a request meets a pending import.
  While an import is pending, its target identifiers are reserved, and
  another import that names them fails `operation_pending` with reason
  `import_pending`.
- The import record states map to the report's `outcome` as follows:
  `pending` → `pending`, `completed` → `succeeded`, `failed` or
  `abandoned` → `failed`.

### G7. Migration audit and security

- **Admin events** (MAK-0006 §8.5), each carrying the package digest and
  the correlation identifier:
  - `organization.export`, `project.export`, `export.fence.set`,
    `export.fence.release`, `export.fence.expire`;
  - `project.import_dry_run`, `project.import`, `organization.import`,
    `import.recover`, `import.abandon`;
  - `import.mapping.confirm`, `import.access_plan.apply`.

  Every denied attempt is also recorded.
- **Security events** (MAK-0006 §8.6): writes refused by a fence
  (`scope_fenced`), integrity or authenticity failures, and
  `secret_material_present`. They carry no content.
- **Package handling.** The exporter never keeps a package after delivery
  unless configured to. Package location and retention are deployment
  policy. A package is never written to a location readable by members.
- **Report access** is described in G2.
- **Offboarding record.** An admin event records which package
  (by digest) was delivered and when. Deletion after offboarding stays
  outside the protocol.

### G8. Error contracts (for the deferred binding)

Mapping from the MAK-0010 report codes to MAK-0008 §9 when the operations
are bound:

| Report code | MAK-0008 code (reason) |
|---|---|
| `access_denied` | `access_denied` |
| `identity_unavailable`, `already_imported` | `validation_error` (`identity_unavailable`, `already_imported`) |
| `container_invalid`, `package_invalid`, `integrity_failed`, `authenticity_failed`, `authenticity_not_accepted`, `unsupported_format_version`, `unsupported_feature`, `secret_material_present`, `limits_exceeded` | `validation_error` with the same `reason` |
| Fenced write | `operation_pending` (`scope_fenced`) |
| Pending import | `operation_pending` (`import_pending`) |
| `internal_error` | `internal_error`, only before the commit point; after it, `operation_pending` (`recovery_blocked`) |

New reasons only, no new codes. This is additive.

## 3. Decisions this design needs (Claude's list, to be matched with Codex's four)

These are **not** the four outstanding owner decisions from the
assessment, which could not be read. Each is stated so that it can be
merged with Codex's list. Earlier decisions EI-D1–D13 are in
`docs/EXPORT_IMPORT_HANDOFF.md` §3.2.

| Id | Decision | Alternatives | Recommendation |
|---|---|---|---|
| EI-D20 | Fence scope for organization exports | (a) one project at a time; (b) all projects for the whole export; (c) no fence, snapshot isolation required | **(a)**: the smallest write outage. Cross-project consistency is not a protocol invariant, because records never cross projects. |
| EI-D21 | How fenced writes fail | (a) `operation_pending` / `scope_fenced` (retryable); (b) new code `scope_fenced`; (c) queue the write | **(a)**: additive, and existing clients already retry `operation_pending`. (c) hides failure and complicates recovery. |
| EI-D22 | Disclosure on `preserve` collisions | (a) generic `identity_unavailable` to owners, detail to operator only; (b) full detail to owners; (c) `preserve` for operators only | **(a)**. (b) leaks cross-tenant existence. (c) blocks owner self-service recovery within their own organization. |
| EI-D23 | OAuth client portability | (a) export non-secret registration metadata; CIMD URLs portable; nothing auto-applied; (b) export nothing about clients | **(a)**: owners otherwise rebuild client policies blind. Still fails closed. |
| EI-D24 | Uniqueness scope of `resolution_id` | (a) state "unique within the implementation", like principals; (b) per project | **(a)**. A `preserve` import needs a defined collision rule, and the Reference already uses global `res_` UUIDs. |

## 4. Next steps (blocked on access)

1. Read the assessment, MIG-002 findings and Codex's minimum safe scope
   from Talvik's MAK4I project. Reconcile them with this document and with
   MAK-0010.
2. Present Codex's four owner decisions individually, merged with
   EI-D20–D24 where they overlap.
3. After owner approval: write the specification text, schemas, state
   transitions, error contracts and conformance criteria into MAK-0010,
   for Codex review.
4. Record decisions, progress and the implementation handoff in Talvik's
   MAK4I project.

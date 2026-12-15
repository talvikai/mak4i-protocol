# Protocol change proposal: native organization and project migration (MAK-0010)

**Status: proposal for owner review, round 2 (2026-12-15).** Nothing here
is approved, merged, released or implemented, and no production
migration is proposed.

| Role | Who |
|---|---|
| Lead protocol architect | Claude |
| Independent reviewer, then Reference implementer | Codex |
| Final approval | The owner |

The normative text is [MAK-0010](../standards/MAK-0010.md), §3.1–§3.19.
This document explains it, lists every decision the owner must make, and
gives the estimate.

Earlier documents on this branch, in order:
1. [EXPORT_IMPORT_ASSESSMENT.md](EXPORT_IMPORT_ASSESSMENT.md) (findings
   F1–F14);
2. [EXPORT_IMPORT_HANDOFF.md](EXPORT_IMPORT_HANDOFF.md) (round 1);
3. [NATIVE_MIG_001_WORKING_NOTES.md](NATIVE_MIG_001_WORKING_NOTES.md)
   (gaps G1–G8).

This proposal supersedes their decision lists.

## 0. Inputs and blockers

**Reviewed:**
- the protocol at `main` `6fb94a7` (v0.4 Draft, untagged): every standard,
  every schema, the conformance criteria and governance;
- the Reference at `main` `618ae8b` and `release/v2.1.0-rc.1`, read only.
  Neither has export or import code. Inventory: assessment §3, F9–F11.

**Not retrievable from this session**, so not reflected here:
- Talvik MAK4I records:
  - `MAK-GAP-002`;
  - `native-export-import-minimum-scope-and-estimate-2026-12-10`;
  - `native-export-import-reference-claude-coordination-handoff-2026-12-10`;
  - `mak4i-native-export-import-reference-workstream-2026-12-13`.
- Why: the only MAK4I connection here is "MAK4I Enterprise", organization
  *WD Technology Solutions LLC*. All five of its projects were checked by
  lineage identifier, and none holds these records.
- Consequences:
  - the MIG-002 findings, Codex's minimum safe scope and Codex's four
    outstanding decisions are **not** reconciled. §4.1 says how to
    reconcile them;
  - this proposal and its estimate are not yet recorded in Talvik MAK4I.
    [MAK4I_RECORD_DRAFTS.md](MAK4I_RECORD_DRAFTS.md) has the records ready
    to post.

**GitHub checkpoints.** Push access to `talvikai/mak4i-protocol` was
refused. The work is committed on the local feature branch
`proposal/export-import`, and a git bundle and patch series are produced
for handoff. Someone with access can push them unchanged.

## 1. What changes, by area

Every change is additive. No v0.4 tool, input, output or error code
changes. Amendments elsewhere are listed in MAK-0010 §6 and not applied
yet.

**1. Organization- and project-level export and import** (§3.1, §3.5,
§3.6)
- Owners export their organization or one of its projects. The operator
  can export any organization, including a suspended one (offboarding).
- Import always creates new projects, and for an organization import, a
  new organization. Merging into existing projects is deferred.
- Two identity modes: `preserve` keeps identifiers (recovery and
  migration); `rehome` assigns new organization and project identifiers.
- These are administrative operations. No MCP tool is added in v1.

**2. Package format, schema and version compatibility** (§3.2, §3.3,
§3.13; four schemas)
- The package is a ZIP of JSON Lines entries plus `manifest.json`. Paths
  never contain identifiers.
- Entries reuse the existing schemas: records, resolutions, principals,
  grants and client policies.
- `format_version` is MAJOR.MINOR. Named features, with
  `required_features`, let an importer refuse safely, or skip an optional
  feature as a whole.
- Data from older protocol releases is carried as stored.

**3. Context, governance, history, lineage and provenance** (§3.4, §3.6.3–6,
§3.7.5, §3.10)
- Every version is exported in every state, exactly as stored, including
  legacy identifiers and pre-v0.4 subject keys.
- Every completed or aborted resolution record is exported.
- Open conflicts and integrity errors are recomputed by the importer,
  never resolved or repaired.
- Rules and enforcement travel as records.
- The admin audit log can be included as a read-only archive.
- Provenance is never rewritten. Source principals are linked to target
  principals through a mapping.

**4. Identity, permissions and OAuth reconciliation** (§3.6, §3.7, §3.16)
- Imported grants, client policies, roles and restriction modes form an
  inert *access plan*. An owner applies it, one audited action at a time.
  Restriction mode `on` is preserved.
- Mapping proposals use identical identifiers only, never display names,
  and need owner confirmation.
- No credential or token crosses over.
- Pre-registered OAuth clients travel as non-secret metadata for
  re-registration. Metadata-document clients map to themselves.
- A `credential` client policy is never applied unchanged.

**5. Export consistency and scoped write fencing** (§3.4.6–3.4.7, §3.14)
- Each package is one point-in-time snapshot of settled state.
- Where stores lack transactions, the snapshot is protected by a fence on
  one project, held as a lease:
  - reads continue;
  - writes fail with the retryable `operation_pending` and reason
    `scope_fenced`;
  - other projects are untouched.
- Crash recovery never leaves a fence behind.

**6. Import validation, dry-run, integrity and conflicts** (§3.8, §3.9,
§3.11, §3.12, §3.18)
- Eight ordered phases: container safety and limits; SHA-256 per entry;
  optional JWS signature against configured trust anchors; compatibility;
  schema checks; package semantics; target checks; plan.
- A *knowledge digest* proves that the source and target knowledge are
  equal in either identity mode.
- A dry-run writes nothing except its audit event.
- A secret-material check, plus closed schemas, keep secrets out.
- Subject conflicts are reproduced, never auto-resolved.
- Collisions are catalogued in working notes G5.

**7. Interrupted migration, recovery and rollback** (§3.11.4, §3.17)
- Export and import state machines.
- Import has a commit point. Before it, failure leaves the target
  untouched. After it, the import is completed by retry or by recovery at
  start-up, or abandoned if the package is gone.
- Target identifiers are reserved while an import is pending.
- Rollback is non-destructive: the source is never changed by export, and
  a completed import is reversed by archiving its projects.

**8. Tenant isolation and security** (§3.15, §3.8, §3.17.4–5)
- A package holds one organization's data only.
- Owners get a generic `identity_unavailable`, so imports and dry-runs
  cannot probe other tenants. Collision detail goes to the operator only.
- Reports are visible only to the actor, the target's owners and the
  operator.
- Nothing about a target project is visible in tools, resources or feeds
  before the import completes.
- Every step is audited, and refusals are security events.
- Packages are confidential; delivery is recorded by digest.

**Error contract** (§3.19). The report codes map onto existing MAK-0008
codes with new *reasons* only: `scope_fenced`, `import_pending`, and the
`validation_error` reasons.

**Conformance** (Appendix C). Proposed criteria EX1–EX8 and IM1–IM18.
They move to CONFORMANCE.md as a new optional profile, `server-migration`,
on approval.

**Evidence** in this branch:
- 4 schemas with 22 examples;
- 17 fixture packages (5 valid, 12 invalid);
- a reference verifier, `scripts/export_fixtures.py check`. It passes on
  all 17 fixtures, and a test confirms that the knowledge digest does not
  change under re-homing;
- `scripts/validate_protocol.py` passes all seven checks.

## 2. Owner decisions

Each decision is self-contained, so they can be taken one at a time. The
order puts the decisions that unblock the most work first. Every one has
a recommendation, and none is final until the owner approves it. Earlier
identifiers are given in brackets.

### OD-1 Where the specification lives [EI-D1]
- **Options:**
  - (a) a new standard, MAK-0010: data format and two administrative
    operations, binding deferred;
  - (b) a section of MAK-0006 (identity and administration);
  - (c) Reference-only tooling, with no protocol change.
- **Recommendation: (a).**
- **Rationale:** it is one normative aspect with its own schemas, as
  STANDARDS.md expects. (c) would not be vendor-independent, which is the
  point of portability. The maintainer assigns the final number.

### OD-2 What an import may target in v1 [EI-D2]
- **Options:**
  - (a) new projects or organizations only;
  - (b) also additive import into existing projects (MAK-0010 Appendix B).
- **Recommendation: (a).**
- **Rationale:** (b) requires rules for divergent lineages and subject
  races, which is synchronization and outside the brief. (a) keeps every
  MAK-0004 and MAK-0005 invariant true by construction. Appendix B
  records (b) for later.

### OD-3 Identity modes [EI-D3]
- **Options:**
  - (a) both `preserve` and `rehome`;
  - (b) `rehome` only;
  - (c) `preserve` only.
- **Recommendation: (a).**
- **Rationale:** recovery and same-identifier migration need `preserve`.
  Moving a project to another organization or instance needs `rehome`.
  Both are cheap once re-homing is defined (OD-5).

### OD-4 Record identifiers on import [EI-D4]
- **Options:**
  - (a) keep every `artifact_id` and lineage reference verbatim, and amend
    MAK-0005 §A8.1: restored versions are not newly persisted;
  - (b) assign new identifiers and keep a mapping.
- **Recommendation: (a).**
- **Rationale:** (b) rewrites every lineage, supersession, merge and
  resolution reference. §A8.5 forbids that for legacy identifiers, and it
  would break every external reference to a record. Uniqueness holds
  because import always targets a new project.

### OD-5 Scope fields and derived identifiers under `rehome` [EI-D5]
- **Options:**
  - (a) rewrite `organization_id` and `project` on versions and resolution
    records, re-derive `conflict_id`, and keep the originals in the import
    record (amend MAK-0005 §A3.3);
  - (b) keep stored values and translate through the mapping on every
    read.
- **Recommendation: (a).**
- **Rationale:** with (b), stored data contradicts the `conflict_id`
  derivation (criterion C18), and every reader must know about imports.
  These are server-assigned scope fields and derived values, not authored
  content. The knowledge digest (OD-16) still proves nothing authored
  changed.

### OD-6 Write fencing during export [EI-D20, EI-D21]
- **Options:**
  - Scope:
    - (a) one project at a time;
    - (b) all projects for the whole organization export;
    - (c) no fence; require snapshot isolation.
  - How fenced writes fail:
    - (i) `operation_pending` / `scope_fenced`;
    - (ii) a new error code;
    - (iii) queue the writes.
- **Recommendation: (a) with (i).**
- **Rationale:**
  - (a) gives the smallest write outage. Records never cross projects, so
    cross-project atomicity protects no invariant.
  - (c) excludes the Reference's own stores.
  - (i) is additive, and conforming clients already retry
    `operation_pending`.
  - (iii) hides failures and complicates recovery.

### OD-7 What owners learn from identifier collisions [EI-D22]
- **Options:**
  - (a) a generic `identity_unavailable` to owners, with detail to the
    operator only;
  - (b) full detail to owners;
  - (c) `preserve` only for the operator.
- **Recommendation: (a).**
- **Rationale:** (b) lets any owner probe for identifiers in other
  tenants, repeatedly through dry-runs. (c) would stop an owner from
  recovering their own project without the operator. (a) keeps
  self-service with no disclosure.

### OD-8 OAuth client portability [EI-D23]
- **Options:**
  - (a) export non-secret registration metadata of pre-registered clients
    (optional feature `oauth-clients`); metadata-document clients map to
    themselves; nothing is registered automatically;
  - (b) export nothing about clients.
- **Recommendation: (a).**
- **Rationale:** without it, owners rebuild client policies blind, and a
  project imported with restriction mode `on` stays inaccessible longer.
  Nothing secret travels, and access still fails closed until an owner
  acts.

### OD-9 Package signatures [EI-D9]
- **Options:**
  - (a) optional; an unsigned or untrusted package needs explicit,
    recorded acceptance;
  - (b) mandatory for imports across instances;
  - (c) always mandatory.
- **Recommendation: (a) for v1.**
- **Rationale:** offboarding recipients and first migrations have no
  shared trust anchor yet. An invalid signature always fails. Revisit (b)
  when key distribution exists.

### OD-10 Encryption of packages [EI-D10]
- **Options:**
  - (a) no envelope standardized in v1; exporters must offer one
    documented encrypted delivery, and never write plaintext to shared
    storage by default;
  - (b) standardize JWE (RFC 7516);
  - (c) standardize OpenPGP (RFC 9580);
  - (d) age.
- **Recommendation: (a)** now, and (c) if a standard is wanted later.
- **Rationale:**
  - Content encryption is unscheduled scope F-17.
  - (b) needs a streaming profile for large packages.
  - (c) handles large files and offline recipients.
  - (d) is not an IETF standard.

### OD-11 Audit archive and change feed [EI-D11]
- **Options:**
  - Audit archive in organization exports:
    - (a) included by default;
    - (b) opt-in but always offered;
    - (c) never included.
  - Change feed:
    - (d) a new event kind `project.imported` starts the target's feed;
    - (e) no event.
- **Recommendation: (b) with (d).**
- **Rationale:**
  - The audit log contains personal data, so the minimum is to include it
    only when asked. Offboarding customers can still request it.
  - One `project.imported` event tells subscribers to re-read, without
    flooding the feed. It grows the closed `kind` enum, which clients that
    validate strictly must tolerate.

### OD-12 Who may export [EI-D12]
- **Options:**
  - (a) organization owners and the instance operator only;
  - (b) also members with `read`, knowledge only.
- **Recommendation: (a) for v1.**
- **Rationale:** a package holds the directory and the access plan, which
  members cannot see today. Members can already read every record through
  the tools. (b) stays open as EI-O5.

### OD-13 Package format version vs "one protocol release number" [EI-D13]
- **Options:**
  - (a) a separate `format_version`, plus the exporter's protocol release
    in the manifest, with a GOVERNANCE note listing the package format
    version among the "not protocol versions";
  - (b) the package version is the protocol release.
- **Recommendation: (a).**
- **Rationale:** packages outlive releases, and v0.x releases change often.
  Under (b), every MINOR release would force importers to treat packages
  as a new format.

### OD-14 Uniqueness scope of `resolution_id` [EI-D24]
- **Options:**
  - (a) unique within the implementation and never reused, like
    `principal_id`;
  - (b) unique per project.
- **Recommendation: (a).**
- **Rationale:** a `preserve` import needs a defined collision rule. The
  Reference already uses random `res_` identifiers, so (a) is free.

### OD-15 Rollback after a completed import
- **Options:**
  - (a) rollback archives the imported projects; there is no purge;
  - (b) add an operator-only "discard import" that deletes an import's
    projects if nothing was written after the import;
  - (c) no defined rollback.
- **Recommendation: (a).**
- **Rationale:** MAK-0006 §8.4 deliberately defines no purge, and (b)
  would introduce the protocol's first destructive operation. Dry-run and
  the knowledge digest make a mistaken import unlikely. An archived
  project has no effective access.

### OD-16 Knowledge digest
- **Options:**
  - (a) a required per-project digest (RFC 8785 canonical JSON; scope
    fields and conflict identifiers excluded; nulls dropped) in the
    manifest, checked on import;
  - (b) optional;
  - (c) none; rely on per-file hashes.
- **Recommendation: (a).**
- **Rationale:** per-file hashes prove that the package is intact, not
  that the target equals the source. Only a digest that is independent of
  identity mode can prove a migration in both modes. Computing it is
  cheap, and the fixture verifier implements it in about 15 lines.

### OD-17 Release vehicle
- **Options:**
  - (a) fold MAK-0010 into v0.4 before its tag;
  - (b) a v0.5 MINOR release after v0.4 is tagged;
  - (c) keep MAK-0010 Draft (In Progress) and untagged. The Reference
    implements it experimentally, pinned to a protocol commit
    (GOVERNANCE "Implementing Drafts"). Release as (b) once the
    conformance criteria land.
- **Recommendation: (c) then (b).**
- **Rationale:** v0.4 has its own unreleased identifier changes. Mixing
  them delays both. (c) lets Codex start without a release.

### OD-18 Interface for v1 [EI-O1]
- **Options:**
  - (a) an owner and operator CLI contract only;
  - (b) an MCP tool with a new scope;
  - (c) a REST binding (F-4).
- **Recommendation: (a).**
- **Rationale:** these are administrative operations on a whole
  organization's data. An MCP tool needs a new scope and abuse review.
  The CLI maps one-to-one to the semantics, and MAK-0008 §10.3 already
  covers equivalent interfaces.

### OD-19 Reference baseline
- **Options:**
  - (a) implement on the current Reference (protocol v0.3, client-supplied
    identifiers);
  - (b) wait for the Reference v0.4 identifier work.
- **Recommendation: (a).**
- **Rationale:** MAK-0010 carries identifiers verbatim, so it does not
  depend on v0.4. Production data today is v0.3 "legacy" data and must
  round-trip anyway. Waiting would serialize two workstreams.

### OD-20 Scope for 2026-12-31
- **Options:**
  - (a) everything;
  - (b) Phase A by 2026-12-31, Phase B in January;
  - (c) protocol only by 2026-12-31.
- **Recommendation: (b).** Phases and estimate in §3.
- **Rationale:** the full Reference scope is about 25 engineer-days.
  2026-12-15 to 2026-12-31 is about 11 working days, and protocol approval
  lands mid-way.

### 2.1 Decisions still to reconcile

- **Codex's four outstanding decisions** in the unreadable assessment
  record. When it is available, each one is either mapped onto OD-1–OD-20
  or added as OD-21 and later.
- **Settled within the workstream**, no owner decision needed: EI-D6–D8
  and EI-D14–D17 (handoff §3.1).
- **Open items EI-O2–O9** (MAK-0010 §4). None blocks v1.

## 3. Estimate and schedule

**Protocol (Claude), after decisions:**

| Work | Days |
|---|---|
| Apply decisions to MAK-0010, and the amendments to MAK-0004, 0005, 0006, 0008 and GOVERNANCE | 1.5 |
| Move criteria into CONFORMANCE.md (`server-migration` profile); finalize schemas, examples and fixtures, including a `rehome` fixture | 1.5 |
| Codex review round and fixes | 1.5 |
| **Total** | **≈ 4.5 working days** |

**Reference (Codex), in engineer-days, ±30%:**

| Work | Days |
|---|---|
| Package writer, manifest, knowledge digest, ZIP | 2 |
| Snapshot, fence lease, settling pending operations, fence recovery (LocalJSON and GCS stores, SQL control plane) | 3 |
| Organization export: directory and access plan from `admin inventory`; audit archive; OAuth client metadata | 1.5 |
| Import validation phases 1–7 (port of the fixture verifier) and dry-run | 3 |
| Apply: staging, commit point, visibility switch, recovery, abandon | 4 |
| Re-homing: scope rewrite, `conflict_id` and resolution-slot re-derivation | 1.5 |
| Import record and report, mapping proposals, access-plan apply commands | 2.5 |
| Disclosure rules, admin and security events | 1 |
| Signature verification and trust-anchor configuration | 1 |
| Tests: fixture harness, crash injection at every step, fence concurrency, criteria mapping | 4 |
| Documentation | 1 |
| **Total** | **≈ 24.5 engineer-days** |

**Calendar.** 2026-12-15 to 2026-12-31 has about 11 working days. That
counts 2026-12-24 and 2026-12-31 as full days and excludes 2026-12-25
and 2026-12-26.

**Phase A: target 2026-12-31.** Requires that OD-1–OD-7, OD-16 and
OD-17–OD-20 are decided by about 2026-12-18.
- Protocol proposal complete and Codex-reviewed, ready for approval, not
  merged.
- Reference:
  - project-level export with fence and knowledge digest;
  - validation and dry-run against all fixtures;
  - `preserve` import into a new project, with commit point and recovery;
  - tests.
- About 13–14 engineer-days of the Reference work. Feasible only if Codex
  starts the package writer and validator, which are uncontroversial, in
  parallel with the decision reviews.
- **Risk:** holidays and review latency.

**Phase B: January, about 2 weeks.**
- `rehome`;
- organization-level export and import;
- access-plan tooling;
- OAuth client metadata;
- signatures;
- the remaining conformance tests.

Full completion by 2026-12-31 is **not realistic**, and I do not recommend
committing to it. These figures should be checked against Codex's
estimate in the unreadable record.

## 4. Next steps

1. Owner reviews OD-1 onward, one at a time. Each answer is recorded as a
   dated decision row here, and in Talvik MAK4I once it is reachable.
2. When the Talvik MAK4I records are available:
   - reconcile Codex's minimum scope and four decisions (§2.1);
   - reconcile MIG-002 findings with assessment F1–F14;
   - adjust §3.
3. After approval of the relevant decisions:
   - finalize the specification, schemas, state transitions, error
     contract and conformance profile;
   - send them to Codex for independent review;
   - hand the approved contract to Codex for Reference implementation.
4. Nothing is merged, released or run in production without the owner's
   approval.

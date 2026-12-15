# Drafts for Talvik MAK4I (historical)

**Superseded 2026-12-15.** Talvik MAK4I is now reachable from this workstream. The owner
recorded OD-1–OD-20 directly (`MAK-0010-OD-1`…`20`), and round-3 progress is recorded there
(see [MAK-0010_CHANGE_PROPOSAL.md](MAK-0010_CHANGE_PROPOSAL.md)). Do not post these drafts.

These records could not be written from this session: its only MAK4I
connection is another organization (WD Technology Solutions LLC). Post
them in Talvik's MAK4I project, the same project as `MAK-GAP-002`, from a
connection whose identity `mak4i_whoami` confirms.

Field notes:
- `artifact_id` is a suggestion. It applies only to a v0.3 server; a v0.4
  server assigns the identifier itself.
- These are status and proposal records, not decisions. Each decision is
  recorded separately, with `subject_key = mak4i-migration-od-<n>`, only
  after the owner approves it.

---

## Record 1: protocol proposal and findings

- `artifact_id`: `mak4i-native-export-import-protocol-proposal-2026-12-15`
- `artifact_type`: `workstream-status`
- `title`: Native export/import: protocol proposal round 2 (MAK-0010, proposed)
- `subject_key`: `native-export-import-protocol-proposal`
- `tags`: `native-export-import`, `mak-0010`, `protocol`, `proposal`, `MAK-GAP-002`
- `content`:

> Lead protocol architect: Claude. Independent reviewer: Codex. Final
> approval: the owner. Status: proposal, not approved. Nothing is merged
> or released, and no production migration is proposed.
>
> **Branch.** `proposal/export-import` of `talvikai/mak4i-protocol`,
> based on `main` `6fb94a7`. Push access was refused, so the branch is
> held as a local commit plus a git bundle and patch series for someone
> with write access to push.
>
> **Contents.**
> - Draft standard MAK-0010, Portable Export and Import, sections
>   §3.1–§3.19. It covers:
>   - organization and project export and import;
>   - a ZIP plus JSON Lines package with SHA-256 per entry, an optional
>     JWS signature, and a knowledge digest;
>   - `preserve` and `rehome` identity modes;
>   - an inert access plan;
>   - credential and OAuth reconciliation;
>   - scoped write fencing;
>   - validation, dry-run and an atomic import with recovery;
>   - non-destructive rollback;
>   - tenant isolation;
>   - an error contract.
> - Four architecture-defined schemas with 22 examples.
> - 17 fixture packages, and a reference verifier that passes on all of
>   them.
> - Proposed criteria EX1–EX8 and IM1–IM18, for a new optional profile
>   `server-migration`.
> - No breaking change.
>
> **Key findings.**
> - F1: MAK-0005 §A8.1 literally forbids keeping record identifiers on
>   import, so an amendment is needed.
> - F2: `conflict_id` and resolution records are bound to the source
>   organization and project.
> - F3: principal identifiers are unique only within an implementation.
> - F6: re-created grants or policies would open access.
> - F9: the Reference physical backup contains secret material and covers
>   the whole instance; it is not an offboarding format.
> - F11: production Reference data is v0.3 legacy data and must be
>   carried verbatim.
> - New: the uniqueness scope of `resolution_id` is unspecified (OD-14).
> - New: `preserve` collisions could disclose other tenants' identifiers
>   (OD-7).
>
> **Not reconciled.** The following could not be read from Claude's
> session:
> - `MAK-GAP-002`;
> - `native-export-import-minimum-scope-and-estimate-2026-12-10`;
> - `native-export-import-reference-claude-coordination-handoff-2026-12-10`;
> - `mak4i-native-export-import-reference-workstream-2026-12-13`.
>
> Codex's four outstanding decisions must be mapped onto OD-1–OD-20.

## Record 2: owner decisions awaiting approval

- `artifact_id`: `mak4i-native-export-import-owner-decisions-pending-2026-12-15`
- `artifact_type`: `workstream-status`
- `title`: Native export/import: owner decisions awaiting approval (OD-1–OD-20)
- `subject_key`: `native-export-import-owner-decisions-pending`
- `tags`: `native-export-import`, `mak-0010`, `owner-decision`, `pending`
- `content`:

> Pending owner review, one at a time. The recommendation for each is in
> brackets. Details are in `docs/MAK-0010_CHANGE_PROPOSAL.md` §2.
> - OD-1 Placement [new standard MAK-0010, binding deferred].
> - OD-2 v1 import targets [new projects or organizations only].
> - OD-3 Identity modes [both `preserve` and `rehome`].
> - OD-4 Record identifiers [kept verbatim; amend MAK-0005 §A8.1].
> - OD-5 Re-homing [rewrite scope fields, re-derive `conflict_id`, keep
>   originals in the import record].
> - OD-6 Fencing [one project at a time; `operation_pending` with reason
>   `scope_fenced`].
> - OD-7 Collision disclosure [generic `identity_unavailable` to owners,
>   detail to the operator].
> - OD-8 OAuth clients [non-secret metadata of pre-registered clients;
>   metadata-document clients map to themselves; nothing automatic].
> - OD-9 Signatures [optional, with explicit recorded acceptance of
>   unsigned packages].
> - OD-10 Encryption [no standard envelope in v1; one documented
>   mechanism; OpenPGP later].
> - OD-11 Audit archive opt-in, and a `project.imported` change event
>   [yes to both].
> - OD-12 Export authority [owners and operator only].
> - OD-13 Package `format_version` separate from the protocol release
>   [yes, with a GOVERNANCE note].
> - OD-14 `resolution_id` unique within the implementation [yes].
> - OD-15 Rollback [archive imported projects; no purge].
> - OD-16 Knowledge digest [required, RFC 8785].
> - OD-17 Release vehicle [Draft pinned for experimental implementation,
>   then v0.5].
> - OD-18 v1 interface [owner and operator CLI only].
> - OD-19 Reference baseline [current v0.3 Reference; do not wait for
>   v0.4].
> - OD-20 2026-12-31 scope [Phase A by 2026-12-31, Phase B in January].
>
> Codex's four outstanding decisions are to be mapped onto these, or
> added as OD-21 and later.

## Record 3: development estimate

- `artifact_id`: `mak4i-native-export-import-estimate-2026-12-15`
- `artifact_type`: `estimate`
- `title`: Native export/import: protocol and Reference estimate (Claude, 2026-12-15)
- `subject_key`: `native-export-import-estimate-claude`
- `tags`: `native-export-import`, `estimate`, `schedule`
- `content`:

> **Protocol (Claude).** About 4.5 working days after decisions:
> - apply the decisions and amendments, 1.5 days;
> - conformance profile, schemas and fixtures, 1.5 days;
> - Codex review and fixes, 1.5 days.
>
> **Reference (Codex).** About 24.5 engineer-days, ±30%:
> - package writer, 2;
> - snapshot and fencing, 3;
> - organization export, 1.5;
> - validation and dry-run, 3;
> - apply, recovery and abandon, 4;
> - re-homing, 1.5;
> - import record, report and access-plan tooling, 2.5;
> - disclosure and audit, 1;
> - signatures, 1;
> - tests, 4;
> - documentation, 1.
>
> **Calendar.** 2026-12-15 to 2026-12-31 has about 11 working days.
> Full completion by 2026-12-31 is not realistic.
>
> **Phase A, target 2026-12-31.** Needs OD-1–OD-7, OD-16 and
> OD-17–OD-20 decided by about 2026-12-18, and Codex starting the package
> writer and validator in parallel.
> - Protocol proposal reviewed and ready for approval.
> - Reference:
>   - project-level export with fence and digest;
>   - validation and dry-run against all fixtures;
>   - `preserve` import into a new project, with recovery;
>   - tests.
>
> **Phase B, about two weeks in January.** `rehome`, organization-level
> export and import, access-plan tooling, OAuth client metadata,
> signatures, and the remaining conformance tests.
>
> Reconcile with Codex's estimate in
> `native-export-import-minimum-scope-and-estimate-2026-12-10`.

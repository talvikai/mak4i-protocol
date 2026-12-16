# Export/import: consolidated handoff (protocol workstream)

**For:** the specification owner, for decisions; ChatGPT or Codex, to
record in `talvikai/mak4i-protocol` and `talvikai/mak4i-reference`.
**Superseded for decisions by [MAK-0010_CHANGE_PROPOSAL.md](MAK-0010_CHANGE_PROPOSAL.md) (round 3: OD-1–OD-20 approved 2026-12-15).**
**State:** proposal. Nothing here is approved, merged, released or
implemented. These files were prepared on a local branch,
`proposal/export-import`, based on `main` `6fb94a7`. Neither repository has
been written to.

## 0. How to record this

| Item | Record as |
|---|---|
| This branch | One protocol pull request, titled "Proposed MAK-0010: Portable Export and Import (Draft, In Progress)". Its body is §1 and §3 of this file. The branch is attached to the handoff as a git bundle and a patch series. |
| §3 decisions that need the owner | One protocol issue per decision, or one issue with a checklist, labeled `proposal`. |
| §5 open questions | Comments on the protocol issue. |
| §6 implementation questions | One Reference issue, "Export/import: implementation questions for MAK-0010 (proposed)". |
| Owner answers | Revision rows in MAK-0010 and a dated section in this file, following the pattern of `docs/P1_ARTIFACT_ID_DRAFT.md`. |

## 1. Deliverables on the branch

| File | What |
|---|---|
| `standards/MAK-0010.md` | Draft (In Progress) standard. §3 is the proposed design; §4 has open items; §6 lists amendments needed elsewhere; Appendix C has proposed acceptance criteria. |
| `docs/EXPORT_IMPORT_ASSESSMENT.md` | Reuse inventory and findings F1–F14. |
| `docs/EXPORT_IMPORT_HANDOFF.md` | This file. |
| `schemas/export-manifest.schema.json` | Package manifest. |
| `schemas/export-organization.schema.json` | `organization.json` entry. |
| `schemas/export-project.schema.json` | `project.json` entry. |
| `schemas/import-report.schema.json` | Import and dry-run report. |
| `schemas/examples/{export-manifest,export-organization,export-project,import-report}/` | 21 valid and invalid examples. |
| `fixtures/export-import/` | 17 test packages (5 valid, 12 invalid) with expected outcomes, and a test trust anchor (count as of round 2). |
| `scripts/export_fixtures.py` | Deterministic fixture builder, and a small reference verifier for import phases 1–7. |
| `STANDARDS.md`, `SPEC.md`, `CHANGELOG.md` (Unreleased), `.gitignore` | Listing as "proposed", and the changelog entry. ZIP fixtures are un-ignored. |

All four new schemas are marked `x-mak4i-status: architecture`. CONFORMANCE.md
is unchanged. Both checks pass:
- `python scripts/validate_protocol.py`: all seven checks, including links,
  status and consistency;
- `python scripts/export_fixtures.py check`: every fixture (17 as of round 2) gives its
  expected outcome.

## 2. Proposed requirements (summary of MAK-0010 §3)

- **EI-R1 Scope.** Export a whole organization or one project; import
  into a new organization or a new project. No partial export, no merge
  into existing projects, no sync, no scheduling.
- **EI-R2 Completeness.** Every version of every lineage, in every state,
  exactly as stored, including legacy identifiers, pre-v0.4 keys, records
  without provenance, and vendor fields. Every completed or aborted
  resolution record. Open conflicts are recomputed by the importer, never
  exported as objects.
- **EI-R3 Consistency.** One point-in-time snapshot. Pending supersessions
  and resolutions are settled before export, or the export fails.
- **EI-R4 Identity.** Record identifiers and every relationship are kept.
  - `preserve` mode keeps the organization and project identifiers.
  - `rehome` mode assigns new ones and re-derives `conflict_id`s.
  - Every original value is kept in the import record.
- **EI-R5 Provenance.** Never rewritten or re-attributed. Source principals
  are linked to target principals only through an explicit mapping, never
  by display name.
- **EI-R6 Access.** Imported grants, client policies, roles and
  restriction modes form an inert access plan. Nothing grants access until
  an owner applies it, as ordinary audited actions. Restriction mode `on`
  is preserved.
- **EI-R7 Secrets.** No credential secret or hash, token, code, client
  secret, private key, password or deployment configuration, in any form.
  Entries are closed. Importers reject vendor fields that look like
  secrets.
- **EI-R8 Confidentiality.** The package is confidential by definition.
  Exporters offer at least one documented encrypted delivery and never
  write plaintext to shared storage by default.
- **EI-R9 Integrity and authenticity.**
  - SHA-256 per entry; the package digest is SHA-256 of `manifest.json`.
  - Optional detached JWS signature (Ed25519 or ES256), verified only
    against trust anchors configured out of band.
  - `invalid` always fails; `unsigned` and `untrusted` need explicit,
    recorded acceptance.
- **EI-R10 Compatibility.**
  - `format_version` MAJOR.MINOR.
  - `required_features` refuse safely.
  - Optional features are skipped whole and reported, never partly.
  - Older protocol data is imported as stored.
- **EI-R11 Validation and failure.**
  - Eight ordered phases.
  - Dry-run writes nothing but its audit event.
  - Import is atomic, with a commit point and recovery.
  - A failure writes no governed data.
  - A structured report with finding codes.
- **EI-R12 Authority and audit.** Owners for their own organization; the
  instance operator for any. Members may not. Every attempt is an admin
  event carrying the package digest.

## 3. Decisions

### 3.1 Settled within the workstream: no owner decision needed

These follow directly from existing standards or from the brief. They are
reversible in review.

| Id | Decision | Basis |
|---|---|---|
| EI-D6 | Imported provenance is never rewritten. A principal mapping links source and target principals. | MAK-0006 §7.4–7.5; brief |
| EI-D7 | The access plan is inert. New principals are created `deactivated`. Restriction mode `on` is preserved. | Brief ("must not automatically grant access"); MAK-0006 §5.3, §5.7 |
| EI-D8 | ZIP plus JSON Lines. SHA-256 on raw entry bytes, no JSON canonicalization. Paths never contain identifiers. | Vendor independence; finding F5 |
| EI-D14 | Packages hold only settled state. Pending operations are completed or the export fails. | MAK-0005 §A4.5; MAK-0004 §A8.2; F7 |
| EI-D15 | Archived projects are imported as archived. An import never changes an existing organization's status. | MAK-0006 §6.3 |
| EI-D16 | Open conflicts are recomputed, never exported or resolved by import. Integrity errors are reproduced, never repaired. | MAK-0004 §A3.2; MAK-0005 §A7 |
| EI-D17 | Create idempotency bindings, change-feed events and cursors, and security events are not exported. | F8 |

### 3.2 Significant: owner decision required

| Id | Question | Options | Recommendation |
|---|---|---|---|
| **EI-D1** | Where does this live? | (a) new standard MAK-0010, data format and admin operations, binding deferred; (b) a section of MAK-0006 or MAK-0007; (c) Reference-only tooling | **(a)**. It is one normative aspect with its own schemas. MAK-0007 is cross-organization publishing; MAK-0006 is identity. The maintainer assigns the number. |
| **EI-D2** | Import targets in the first version | (a) new projects or organizations only; (b) also additive import into existing projects (MAK-0010 Appendix B) | **(a)**. (b) is close to synchronization, which is out of scope. Keep Appendix B as a recorded future option (EI-O3). |
| **EI-D3** | Identity modes | (a) `preserve` and `rehome`; (b) `rehome` only; (c) `preserve` only | **(a)**. Recovery and same-identifier migration need `preserve`. Moving projects between organizations needs `rehome`. |
| **EI-D4** | Record identifiers on import | (a) kept verbatim, with amendment MAK-0005 §A8.1 (MAK-0010 §6.1); (b) newly assigned, keeping a mapping | **(a)**. (b) rewrites every lineage and resolution reference, which A8.5 forbids for legacy identifiers. |
| **EI-D5** | Scope fields and `conflict_id` in `rehome` mode | (a) re-home `organization_id`, `project` and resolution `conflict_id` in stored data, keeping originals in the import record (amendment §6.2); (b) keep stored values and make every reader translate through the mapping | **(a)**. (b) leaves stored data that contradicts the `conflict_id` derivation (CONFORMANCE C18) and breaks `mak4i_get_conflict` on resolved conflicts. |
| **EI-D9** | Signatures | (a) optional, with explicit recorded acceptance of unsigned input; (b) mandatory for cross-instance imports; (c) mandatory always | **(a)** for v1. Revisit with (b) once key distribution exists. Offboarding recipients often have no MAK4I trust anchor. |
| **EI-D10** | Encryption envelope | (a) none standardized; exporters must offer one documented mechanism (current text); (b) standardize JWE (RFC 7516); (c) OpenPGP (RFC 9580); (d) age (not an IETF standard) | **(a)** now, because F-17 is unscheduled. If a standard envelope is wanted, (c) suits large files and offline recipients best; (b) needs a streaming profile for large packages. |
| **EI-D11** | Audit archive and change feed | Include admin events by default in organization packages? Add change-event kind `project.imported`? | Audit archive **opt-in by default, always offered**, because it contains personal data. **Add** `project.imported`: one additive kind in the optional `server-change-feed` profile. It needs the closed `kind` enum to grow, so clients that validate strictly would see an unknown kind (EI-O6). |
| **EI-D12** | Who may export | (a) owners and operator only; (b) also members with `read`, knowledge-only | **(a)** for v1; (b) as EI-O5. |
| **EI-D13** | Format version vs "one protocol release number" (GOVERNANCE.md) | (a) separate `format_version` plus the exporter's protocol release in the manifest (current text); (b) the package version is the protocol release | **(a)**. Packages outlive releases, and v0.x releases change often. A GOVERNANCE note listing "package format version" among the "not protocol versions" items is then needed. |

## 4. Findings (detail in the assessment)

| Id | Finding |
|---|---|
| F1 | MAK-0005 §A8.1 literally forbids keeping identifiers on import → EI-D4. |
| F2 | `conflict_id` and resolution records are bound to organization and project identifiers → EI-D3, EI-D5. |
| F3 | Principal identifiers are unique only within an implementation, so provenance could be misattributed → principal mapping. |
| F4 | No organization or project schema exists → export-specific entry schemas (Q9). |
| F5 | Identifiers are not path-safe → numbered paths. |
| F6 | Re-created access definitions, or a dropped restriction mode, would open access → inert plan, required `client-policies`. |
| F7 | Pending operations make snapshots ambiguous → settle first. |
| F8 | Feed sequences and create keys are instance-local → not exported. |
| F9 | The Reference's physical backup contains secret material and is whole-instance only. It is complementary to MAK-0010, not portable. |
| F10 | The Reference already has export primitives (`ArtifactStore.all`, `admin inventory`, the migration-script pattern). |
| F11 | Reference data is v0.3 "legacy" (client identifiers, derived successors, non-lowercased keys) and must be carried verbatim. |
| F12 | Record content may contain secrets; the protocol cannot detect them (EI-O7). |
| F13 | Encryption is unscheduled scope F-17 → EI-D10. |
| F14 | Deletion after offboarding is outside the protocol (MAK-0006 §8.4). |

## 5. Open questions for the owner

1. **EI-D1–EI-D5 and EI-D9–EI-D13** (above).
2. **EI-O1 Binding.** Operator and owner CLI contract only, a REST
   binding (F-4), or an MCP tool with a new scope such as
   `mak4i:admin-export`? Recommendation: CLI contract first; any MCP tool
   later, under a scope no existing scope implies.
3. **EI-O2 Size.** Must implementations support a minimum package size,
   and is a multi-part package needed?
4. **EI-O4** Audit archive default (EI-D11).
5. **EI-O5** Reader-level knowledge-only export.
6. **EI-O7** Optional secret scanning of content at export.
7. **EI-O8** Whether to export unreferenced deactivated principals.
   Recommendation: yes in organization packages, no in project packages.
8. **EI-O9** Whether to standardize an instance identifier, so that
   `preserve` restores into the same instance can be detected.
9. **Q9** Should MAK-0006 gain general `organization` and `project`
   schemas, which the export entries would then reuse?
10. **Roadmap.** Should export/import be added to the approved future
    scope register (proposed id F-19) and given a target release? Nothing
    has been added to ROADMAP.md.
11. **Release.** The new schemas carry `x-mak4i-schema-version: 0.4.0` only
    because the validator requires one version across the repository.
    Before any release that includes them, the owner chooses the target
    version. No release is proposed.

## 6. Implementation questions and notes for Codex (Reference)

None of these asks for a change now. They are what the Reference team
would need to answer before implementing, and what the protocol may need
to clarify.

1. **Consistent snapshot without transactions.** The artifact stores
   (LocalJSON, GCS) have no multi-object transactions. Which mechanism
   would you use for MAK-0010 §3.4.6?
   - (a) A per-project write freeze through the instance lock.
   - (b) Read, then compare change-feed watermarks before and after, and
     retry when they differ. This requires `server-change-feed`.
   - (c) Something else.
2. **Identifier storage constraints.** The Reference checks
   `artifact_id` for path safety (`store/base.py` path checks) and uses it
   as the object name. MAK-0005 §A8.5 allows any non-empty string as a
   legacy identifier, and an import may carry one from another vendor that
   fails that check. Would you:
   - encode identifiers in the storage key; or
   - refuse such packages with a clear finding?

   The protocol may need to say which.
3. **Omitted versus `null` fields.** `dump_for_storage` omits five unset
   fields. MAK-0005 §A2 treats omitted and `null` alike. Should export
   emit stored bytes, or a normalized form, with `null` for omitted
   optional fields? The proposed criterion EX1 compares field values, not
   bytes. Confirm that this is workable.
4. **Hidden import staging.** MAK-0010 §3.11.4 needs a state in which
   imported data is invisible. The Reference `projects.status` is
   `active|archived`. Would an internal `importing` state, or a separate
   staging prefix, fit? Startup reconciliation already exists for feed
   events and resolutions; would pending imports join it?
5. **Re-homing.** `scripts/migrate_gcs_layout.py` already "stamps"
   `organization_id`/`project` and validates afterwards. Can it be the
   basis of the `rehome` writer? It would also need to re-derive
   `conflict_id` and the resolution slot (MAK-0010 §3.6.4).
6. **Control-plane view.** Can `mak4i admin inventory` produce the
   directory and the access plan directly? It already excludes secrets.
   Grants and client policies are hard-deleted on removal, so only
   current ones can be exported. That matches the proposal.
7. **v0.3 data into v0.4.** A package exported by a v0.3 Reference carries
   keys normalized as NFC plus trim, not lowercased. After import into a
   v0.4 server, case-only duplicates become conflicts (MAK-0005 §A5.2).
   The importer reports them as recomputed open conflicts and never merges
   them. Can you confirm that your v0.4 work treats imported versions as
   "earlier versions" under §A5.2?
8. **Fixture harness.** Can the Reference test suite run
   `fixtures/export-import/` against its importer, mapping
   `<name>.expected.json` to MAK-0010 §3.12.3 codes? The verifier in
   `scripts/export_fixtures.py` is a model for the checks, not a
   dependency.
9. **Physical backup.** Keep `mak4i-enterprise backup/restore` as it is.
   MAK-0010 does not replace it, and its `env` file and database dump
   must never be handed to customers as an offboarding export.

## 7. Guardrails observed

- **Technology-neutral.** The proposal names no database, cloud provider,
  identity provider or storage product. The Reference GCS and Postgres
  facts appear only in the assessment, as findings.
- **Backward compatible.** It makes no change to v0.4 behavior, tools,
  errors or conformance. Required amendments are additive and listed, not
  applied.
- **Repositories untouched.** Nothing was pushed to the protocol or
  Reference repositories, and no release or tag was made. The Reference
  was read only.
- **Scope held.** Synchronization, scheduled backups, partial exports and
  merge-import are explicit non-goals or open items.
- **Secrets and access.** No secrets are exported, and no imported
  definition grants access by itself.

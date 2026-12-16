# Export/import: architecture assessment

Related: proposed standard [MAK-0010](../standards/MAK-0010.md); review
record and open questions in [EXPORT_IMPORT_HANDOFF.md](EXPORT_IMPORT_HANDOFF.md).

**Status: assessment for owner review.** This document changes no
standard. It records:
- what the protocol already provides for export and import, at `main`
  `6fb94a7` (protocol v0.4 Draft, not tagged);
- what the Reference implementation has today (protocol pin `177503a`,
  v0.3), surveyed read-only;
- the gaps and risks that the proposal addresses.

## 1. Summary

- **No new protocol operation is required to export knowledge.**
  Every record version, its history, its provenance, conflicts and
  resolution records can already be read through the existing tools and
  schemas. What is missing:
  - a portable **container format** with integrity and authenticity;
  - rules that keep **identity, lineage and provenance** intact when the
    data lands in another implementation;
  - rules that keep **access definitions inert** on arrival;
  - **validation and failure semantics** for the import side.
- **Most entry formats can be reused unchanged.** These schemas describe
  stored data exactly, are closed, and already separate legacy data:
  `project-record`, `resolution-record`, `principal`, `grant`,
  `client-policy`, `admin-event`, and the MAK-0009 schemas for resources,
  groups, rules and pins.
- **New definitions are few:** a manifest, organization and project
  entries (no schema for either exists today), an import report, and the
  import semantics.
- **No breaking change is needed.** Import needs four small additive
  clarifications in other standards (MAK-0010 §6). The most important is
  that restored versions keep their identifiers. Without that,
  MAK-0005 §A8.1 ("the server MUST assign a new `artifact_id` to every
  record version it persists") forbids a faithful import.
- **Recommended form:** a new standard for the data format and the
  semantics of two administrative operations. Its interface binding is
  deferred, as was done for MAK-0009. No `mak4i_` tool is added now.

## 2. Reuse inventory

| Existing capability | Where | Reused for |
|---|---|---|
| Record version shape, closed, with legacy tolerance | `project-record.schema.json`, MAK-0005 §A2 | `records.jsonl` lines, verbatim |
| Versions never deleted; immutability list | MAK-0005 §A3.3–A3.4 | "every version" completeness; which fields may be re-homed |
| Lineage chain rules, lifecycle states | MAK-0005 §A3, §A6 | package semantic validation |
| Integrity kinds `zero_active`, `multiple_active`, `dangling_pointer` | MAK-0005 §A7 | exported as found, reproduced, never repaired |
| Legacy identifiers kept verbatim, exact-match resolution | MAK-0005 §A8.5–A8.6 | identifiers survive import unchanged |
| Pending-operation intent and recovery model | MAK-0005 §A4.5, MAK-0004 §A8.2 | "settled state only" export; import commit point and recovery |
| Conflicts are a pure function of heads and resolution records | MAK-0004 §A3.2 | open conflicts are not exported as objects, they are recomputed |
| Deterministic `conflict_id` | MAK-0004 §A4.1 | `preserve` mode gives identical ids; `rehome` mode re-derives |
| Resolution record, retained permanently | `resolution-record.schema.json`, MAK-0004 §A7.6 | `resolutions.jsonl` |
| `content_sha256` convention (SHA-256 of UTF-8 content, lowercase hex) | MAK-0004 §A5 | same hashing conventions for entries |
| Principal, grant, client policy shapes | MAK-0006 §2, §5 | directory and access plan |
| Provenance is immutable, never fabricated | MAK-0006 §7.4–7.5 | imported provenance kept, mapped instead of rewritten |
| Secrets shown once, stored unrecoverably, never in output | MAK-0006 §6.1 | exclusion list |
| Owner and operator authority; admin events | MAK-0006 §8 | who may export and import; audit actions |
| Grants are ceilings-intersected, live per request | MAK-0006 §5.3 | "imported definitions never grant" follows naturally |
| Change-feed watermark | MAK-0008 §14.3–14.4a | snapshot position |
| Closed inputs, vendor fields `x_<vendor>_` | SPEC.md Extensibility | closed entries; vendor-field handling |
| `x-mak4i-status: architecture` marker and validator | SPEC.md, `validate_protocol.py` | new schemas stay out of the contract until approved |

## 3. Findings

**F1. Import conflicts with mandatory identifier assignment.**
MAK-0005 §A8.1 requires a new `artifact_id` for every persisted version,
and §A2 forbids accepting server-assigned fields from writers. A literal
reading forces an import to rename every version. Renaming would break:
- every `lineage_id`, `supersedes`, `merged_from` and resolution
  reference;
- any external reference to a record.

*Proposal:* restored versions are not newly persisted versions
(MAK-0010 §3.6.3, amendment §6.1).

**F2. `conflict_id` and resolution records are bound to the source scope.**
`conflict_id` hashes `organization_id` and `project`. Resolution records
store it, and records store `organization_id` and `project`. Importing
into a new project identifier therefore leaves either:
- inconsistent derived identifiers, if the stored values are kept; or
- changed stored values, which the immutability rules do not foresee.

The Reference survey confirms that its resolution "slot" is derived the
same way. *Proposal:* two identity modes. `preserve` keeps everything.
`rehome` re-derives the values and keeps the original values in an import
mapping (MAK-0010 §3.6, owner decision EI-D5).

**F3. Principal identifiers are not globally unique by contract.**
MAK-0006 §2.1 says "unique within the implementation". Imported
provenance and `created_by` hold source principal identifiers, which could
coincide with an unrelated target principal. Provenance must not be
rewritten (§7.4). *Proposal:* an explicit principal mapping in the import
record; no identifier is ever taken to denote a target principal without
it (MAK-0010 §3.6.5).

**F4. No organization or project schema exists.** MAK-0006 §1 and §6.3
define their fields and states, and `mak4i_list_projects` returns a
partial view, but there is no `organization.schema.json` or
`project.schema.json`. *Proposal:* export-specific entry schemas now. A
general project and organization schema could replace them later
(handoff Q9).

**F5. Identifiers are not path-safe.** `artifactId`, `projectId` and
others are any non-empty string, and legacy identifiers may contain any
character. *Proposal:* package paths never contain identifiers; projects
are numbered `p0001`… (MAK-0010 §3.2.2).

**F6. Imported access definitions could silently open access.** Grants,
owner roles and client policies all refer to principals. If an import
re-created them, it would grant access to whoever controls those
principals in the target. Dropping a project's restriction mode `on` would
also open access through unrestricted clients. *Proposal:* an inert access
plan; restriction mode `on` preserved; `client-policies` becomes a
required feature whenever skipping it would open access (MAK-0010 §3.7,
§3.13.3).

**F7. Pending operations make a snapshot ambiguous.** A pending
supersession or resolution is committed but not completed. Exporting it
would carry half-applied state into another implementation's recovery,
which cannot complete it. *Proposal:* settle before export, otherwise
fail (MAK-0010 §3.4.7).

**F8. Change feed and create idempotency bindings are instance-local.**
Feed sequences are per instance and retained for 7 days. Create keys are
bound for 7 days. Exporting them would cause wrong cursor or replay
behavior in the target. *Proposal:* do not export them; start the target
feed with one `project.imported` event (EI-O6).

**F9. Today's backup is physical and holds a secret.** The Reference
`mak4i-enterprise backup` takes the whole instance:
- a `pg_dump` of the control plane, including credential and OAuth hashes;
- a raw copy of the artifact files;
- an `env` file containing the database password.

It restores only into the same release line, and afterwards revokes every
OAuth authorization. That suits disaster recovery of one deployment. It is
not portable, not per organization, and not suitable for offboarding,
because the dump contains secret material that MAK-0010 §3.8 excludes.
The two mechanisms are complementary: MAK-0010 does not replace physical
backups.

**F10. The Reference already has the export primitives.** It has:
- `ArtifactStore.all(org, project)`, documented for operator and migration
  tooling;
- the control-plane list methods;
- `mak4i admin inventory`, a control-plane view that excludes secrets;
- `scripts/migrate_gcs_layout.py`, a precedent for a dry-run-by-default,
  copy-then-validate migration that re-stamps only
  `organization_id`/`project`.

**F11. The Reference is behind the protocol on identifiers and keys.** It
is pinned to v0.3:
- `artifact_id` is client-supplied on create;
- successor identifiers are derived (`x-001` → `x-002`);
- subject keys are normalized as NFC plus trim, without lowercasing.

Its stored data is therefore exactly the "legacy" case the package must
carry verbatim. Packages exported from it must never be "upgraded" by
re-normalizing keys or renaming identifiers (MAK-0010 §3.4.1, §3.13.4).

**F12. Record content may contain secrets.** The protocol cannot
distinguish a secret a writer pasted into `content` from knowledge.
MAK-0010 exports content verbatim and treats the whole package as
confidential. Optional scanning is open item EI-O7.

**F13. Encryption of content is unscheduled scope (F-17).**
Confidentiality at rest and in transit for packages therefore needs either:
- an envelope chosen now; or
- an interim "exporters must offer one documented mechanism" rule, which
  is the current proposal (owner decision EI-D10).

**F14. Deletion after offboarding is outside the protocol.** MAK-0006 §8.4
defines no purge. Offboarding is "export, then the operator's contractual
deletion". The standard says so explicitly, and does not add a delete
operation.

## 4. What the proposal does not need

- No change to any MCP tool, input, output or error code in v0.4.
- No change to how records are created, superseded or resolved.
- No new permission. Export and import are owner and operator actions.
- No synchronization, scheduling or partial-export mechanism.
- No dependency on any database, object store, cloud provider or
  identity provider. The container is ZIP plus JSON Lines. Hashing is
  SHA-256 on raw bytes. The optional signature is a JWS (Ed25519 or
  ES256) with trust anchors configured out of band.

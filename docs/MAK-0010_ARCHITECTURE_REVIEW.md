# MAK-0010 architecture review: native organization and project migration

**For:** owner and Shivam, Friday 2026-12-18. **Status:** review draft,
2026-12-15. **Normative source:** [MAK-0010](../standards/MAK-0010.md)
r0.2, with criteria in [CONFORMANCE.md](../CONFORMANCE.md#mak-0010-portable-export-and-import-migration-profile).
**Decisions:** [MAK-0010_CHANGE_PROPOSAL.md](MAK-0010_CHANGE_PROPOSAL.md).

This document summarizes the design for discussion. Where it and MAK-0010
differ, MAK-0010 is authoritative. Nothing here authorizes
implementation, merge, release or a production migration.

## 1. Scope in one paragraph

An organization owner exports one project or a whole organization into a
portable, verifiable package. An importer recreates it as a **new**
project or organization (OD-2), keeping or replacing scope identifiers
(`preserve` / `rehome`, OD-3), but never changing record identifiers,
content, lineage or provenance (OD-4, OD-5). Access is never granted by
the import: grants and client policies arrive as an inert plan that an
owner applies (§3.7). The v1 interface is an administrative CLI (OD-18),
and MAK-0010 ships with protocol v0.4 as the optional profile
`server-migration` (OD-17).

## 2. Migration workflow

```
 SOURCE (owner only, OD-12)                          TARGET (owner: project; operator: organization)
 ─────────────────────────                          ─────────────────────────────────────────────
 1 export precheck  ── no writes ──┐                4 dry-run (phases 1–7) ── no writes ──┐
   authority, scope, pending ops,  │ precheck_id      container, integrity, signature      │ dry_run_id
   size, lease                     │ (≤ 24 h)         policy, origin, format/protocol,     │ (≤ 24 h)
                                   ▼                  schemas, semantics, collisions, plan ▼
 2 export run                                       5 import run
   revalidate ─▶ FREEZE scope ─▶ drain in-flight      revalidate 1–7 ─▶ commit point (ids fixed)
   ─▶ settle pending ─▶ capture ─▶ RELEASE            ─▶ stage (invisible, import-tagged)
   ─▶ package + digest (+ optional JWS)               ─▶ 6 post-import validation (phase 9)
                                   │                  ─▶ visible in one step ─▶ completed
 3 encrypted delivery ─────────────┘                7 owner maps principals/clients,
   (keys separate; digest sent out of band             applies access plan item by item
    if the package is unsigned)                     8 (optional) rollback = archive, audited
```

- **Two steps everywhere (OD-7).** Execution names its precheck and
  repeats it before it changes anything. Prechecks reserve nothing.
- **Freeze equals scope (OD-6).** A project export freezes that project.
  An organization export freezes every project and the shared control
  plane (principals, grants, policies, OAuth clients). Reads and
  authentication continue. Other tenants are untouched.
- **Cutover is separate (OD-6).** Releasing the snapshot freeze reopens
  the source. Keeping the source read-only afterwards is the proposed
  source hold (OD-21, pending).

## 3. Security

| Threat | Control | Ref |
|---|---|---|
| Exfiltration by a privileged insider | Only human owners export; the operator, members and agents cannot; the CLI must authenticate a principal, so storage access alone is not enough | OD-12; §3.1.2, §3.21.2 |
| Secrets in packages | Never exported (credential hashes, tokens, codes, client secrets, keys); closed schemas; a vendor-field name check; seeded-secret test EX3 | §3.8.1–§3.8.2 |
| Tampered or substituted package | SHA-256 per entry, always; optional Ed25519/ES256 JWS against configured trust anchors; unsigned packages need an out-of-band digest match **and** audited acceptance; `verified_only` policy available | OD-9; §3.9 |
| Package exposure in transit or storage | Encrypted in transit and at rest; no plaintext in shared storage by default; keys kept apart; temporary files cleaned up; customer KMS supported | OD-10; §3.8.4 |
| Malicious archive | Path traversal, symbolic-link, duplicate-name and zip-bomb limits, checked before extraction | §3.2 |
| Probing other tenants through imports | `identity_unavailable` to owners whatever the cause; detail to the operator only; dry-runs audited and rate limited | OD-7; §3.15.2 |
| Access escalation through import | Imported grants, policies and roles are inert; restriction mode `on` preserved; new principals created deactivated; no credential or token crosses | §3.7, §3.16 |
| Cross-tenant leakage through audit | Only scope-specific events; instance-level and cross-organization events withheld and counted; authentication events reduced to identifiers | OD-11; §3.10.3–§3.10.4 |

**Discussion point.** Origin verification relies on a person reading or
sending a digest over a second channel. That is social-engineering
exposure. For production migrations, such as the planned Talvik move to
WD Tech infrastructure, I recommend `verified_only` with a key exchanged
in advance.

## 4. Data integrity

- **Completeness:** every version of every lineage, every completed or
  aborted resolution record, the directory, the access definitions, and
  the scope's audit history (§3.4, §3.10). There are no partial or
  filtered exports.
- **Consistency:** one point in time, captured under the freeze after
  drain and settlement, with no pending operation inside (§3.4.6–§3.4.7).
- **Fidelity:** stored values are exported verbatim, including v0.3
  legacy identifiers and pre-v0.4 subject keys (OD-19). Derived state
  (heads, open conflicts, generations, integrity errors) is recomputed at
  the target, never copied or repaired (§3.6.6).
- **Proof:** the per-project knowledge digest (RFC 8785, scope fields and
  `conflict_id` excluded) is the same in both modes. It is checked before
  apply and after staging, and can be recomputed by anyone at any time
  (OD-16, §3.18).
- **Post-import validation (phase 9),** before the target becomes visible:
  records and version histories, resolution links, access configuration,
  audit history, and digest. Any failure means nothing becomes visible,
  and the failure is audited (§3.18.4).
- **Atomicity:** a commit point fixes every target identifier. Data is
  staged invisibly and tagged with the `import_id`, and becomes visible in
  one step. Recovery completes, fails or abandons the import, never
  leaving it half-visible (§3.11.4).

## 5. Rollback and recovery

| Situation | Behaviour | Ref |
|---|---|---|
| Export fails or crashes | No package; temporary files removed; the freeze is released by the export, by lease expiry, or by recovery (never while its export is still running) | §3.14.5, §3.17.1 |
| Import fails before the commit point | Nothing written | §3.11.4 |
| Import fails after the commit point, or validation fails | Staged data removed: only items tagged with that `import_id`; never visible | §3.17.3 |
| Completed import must be reversed | Owner (operator for an organization import) rolls back with a reason. The projects are archived, never purged. Post-import changes are counted and need confirmation. Audited with actor, reason, scope, time and outcome | OD-15; §3.17.3 |
| Source must take writes again after cutover | Proposed: release the hold only after the target is rolled back, or with an explicit acknowledgement of two writable copies | OD-21 (pending); §3.20 |

The source is never changed by an export, apart from the temporary freeze
(and the hold, if OD-21 is approved).

## 6. Identity mapping

| Identifier | `preserve` | `rehome` |
|---|---|---|
| Organization, project | Kept; precheck fails if either exists anywhere in the target instance | New, assigned by the target; originals kept in the import record |
| `artifact_id`, `lineage_id`, `supersedes`, `merged_from` | Kept | Kept (OD-4) |
| Record and resolution `organization_id` and `project` | Kept | Rewritten to the target; originals in the import record (OD-5) |
| `conflict_id` in resolution records | Kept | Re-derived from the target scope; mapping kept (OD-5) |
| `resolution_id` | Kept; collision fails the precheck | Kept; collision fails the precheck. In the same instance this always collides when resolutions exist (OD-22, pending) |
| Principals in provenance and audit | Kept, never rewritten; shown through an explicit owner-confirmed mapping only | Same |
| Principals for access | `unmapped` until an owner maps one to an existing principal or creates one deactivated; proposals only by identical `principal_id` (same instance) or `agent_id`, never by name or email | Same |
| OAuth clients | Metadata-document clients map to themselves; pre-registered clients are re-registered by an administrator; dynamic clients are not carried | Same |

## 7. Outstanding technical concerns

1. **Write outage of an organization export (OD-6).** The whole
   organization is read-only for drain + settle + capture. Its length is
   unmeasured for the Reference. We need numbers per organization size,
   and an operator-configurable drain timeout and lease, before agreeing
   an outage window for the Talvik move.
2. **Every writer path must honour the freeze.** The Reference has a
   PostgreSQL control plane and separate artifact stores, with no shared
   transaction. Any writer that bypasses the freeze breaks consistency:
   background recovery, change-feed reconciliation, admin CLI paths.
   Codex's writer-path inventory has to be complete before implementation.
3. **Cutover and dual writes (OD-21).** Without the source hold, nothing
   in the protocol stops writes to the source after a migration.
4. **Same-instance `rehome` (OD-22).** Under the current safe default,
   moving a project with any resolution history between organizations of
   one instance is impossible.
5. **Offboarding suspended organizations (OD-23).** Under owner-only
   export there is currently no path.
6. **Security writes during a freeze (OD-24).** Deactivating a principal
   must stay possible. The proposal fails and retries the export.
7. **Owner-authenticated CLI (§3.21.2).** The Reference's admin tooling
   today acts with operator storage access. Owner-only export needs a CLI
   that authenticates a principal, which is new work.
8. **Feed continuity (§3.11.7).** A `preserve` import must start the
   feed at a non-zero watermark (MAK-0008 §14.3 amended). The Reference
   feed must support that.
9. **Tagged staging in object stores.** Safe cleanup needs every staged
   object to be attributable to its `import_id`, which affects the
   storage layout.
10. **Personal data in audit history (OD-11).** Audit history now always
    travels. Recipients must treat packages as confidential personal
    data; retention after import is a deployment policy.
11. **Package size (EI-O2).** Packages cannot be split, and the maximum
    sizes are not standardized. Large projects may hit importer limits.
12. **Digest across implementations (R-7).** Only `null` is normalized,
    which is safe while imports store values verbatim. Codex is
    confirming against the Reference stores.
13. **v0.4 schedule (OD-17).** The v0.4 tag now waits on MAK-0010's
    review and OD-21–OD-24. The Reference needs v0.4 (identifier work,
    reference#66) before it can claim `server-migration`.

## 8. Asks for Friday

- Confirm or adjust interpretations I-1–I-6 (change proposal §3.1).
- Decide or discuss OD-21–OD-24 (change proposal §4).
- Shivam: review §2–§7 for implementability and risk. In particular, the
  freeze and drain, the commit point and validation, and the cleanup
  model on the Reference stores.
- Agree the inputs for the Reference re-estimate (OD-20). No Reference
  work starts before the owner authorizes it.

# MAK-0010 architecture review: native organization and project migration

**For:** the owner, Codex and Shivam. **Status:** protocol complete for
owner approval, 2026-12-15; round-5 and round-6 review corrections 2026-12-16. **Normative source:** [MAK-0010](../standards/MAK-0010.md)
r0.3, with criteria in [CONFORMANCE.md](../CONFORMANCE.md#mak-0010-portable-export-and-import-migration-profile).
**Decisions and review dispositions:** [MAK-0010_CHANGE_PROPOSAL.md](MAK-0010_CHANGE_PROPOSAL.md).

This document summarizes the design. Where it and MAK-0010 differ,
MAK-0010 is authoritative. All owner decisions (OD-1–OD-24, I-1–I-6) are
applied. Nothing here authorizes implementation, merge, release or a
production migration.

## 1. Scope in one paragraph

A human organization owner exports one project or a whole organization
into a portable, verifiable package, for one of two purposes (OD-21). A
**copy** is independent: both copies stay usable. A **transfer** moves
exclusive ownership: the source is held read-only, then **retired**
(no reads, no writes) before the target becomes writable. An importer
always creates a **new** project or organization (OD-2), keeping or
replacing scope identifiers (`preserve` / `rehome`, OD-3), but never
changing record identifiers, content, lineage or provenance (OD-4,
OD-5). A transfer keeps resolution identifiers; a copy assigns new ones
with a mapping (OD-22). Access is never granted by the import: grants
and client policies arrive as an inert plan that an owner applies
(§3.7). The v1 interface is an administrative CLI (OD-18), and MAK-0010
ships with protocol v0.4 as the optional profile `server-migration`
(OD-17).

## 2. Migration workflow

```
 SOURCE (human owner, OD-12, I-3)                     TARGET (human owner: project; human operator: organization, I-5)
 ────────────────────────────────                     ────────────────────────────────────────────────────────────────
 1 export precheck (purpose) ── no writes ─┐          4 dry-run (phases 1–7) ── no writes ──────────────┐
   authority, scope state, holds, pending  │ ≤24 h      integrity, signature policy, origin, purpose,   │ ≤24 h
                                           ▼            protocol, schemas, semantics, collisions, plan  ▼
 2 export run                                         5 import run
   revalidate ─▶ FREEZE (generation g) ─▶ drain         revalidate 1–7 ─▶ commit point ─▶ stage (invisible)
   ─▶ settle ─▶ capture (capture point = audit          ─▶ validate (phase 9)
   boundary) ─▶ finalize atomically on g:                 copy:     ─▶ visible + completed (one switch)
     copy:     release freeze                             transfer: ─▶ awaiting_cutover (invisible)
     transfer: freeze becomes HOLD (no expiry)
   ─▶ recheck owner ─▶ hand over package
 3 encrypted delivery (digest out of band if unsigned) ─────▶

 TRANSFER CUTOVER (OD-21)
 6 source owner retires the held source  ◀── target_ready receipt (digests, validation passed)
   hold ─▶ RETIRED: no reads, no writes  ──▶ source_retired receipt
 7 target authority activates            ◀── source_retired receipt
   awaiting_cutover ─▶ visible + completed; writable once grants are applied
   (within one instance, 6 + resolution ownership transfer + 7 are one transaction)

 BEFORE CUTOVER: source cancel releases the hold; target cancel removes staged data.
 AFTER CUTOVER:  reinstate the source only with target_cancelled, or target_retired with unchanged digests;
                 otherwise reconciliation_required ─▶ a new transfer from the target.
```

- **Two steps everywhere (OD-7, I-4).** Execution names its precheck and
  repeats it. Prechecks reserve nothing and are invalidated by security
  or eligibility changes.
- **Freeze equals scope (OD-6, I-1).** Every export freezes, even with
  snapshot isolation. Reads, authentication and security changes
  continue. Other tenants are untouched.
- **Ordered cutover.** The target can activate only with proof that the
  source is retired, so no moment has two writable copies. Across
  instances there is a short window in which neither is accessible.

## 3. Security

| Threat | Control | Ref |
|---|---|---|
| Exfiltration by a privileged insider | Only human owners export; the operator, members and agents (even with `owner`) cannot; the CLI authenticates a principal, so storage access is not enough; owner authority rechecked at hand-over | OD-12, I-3; §3.1.2, §3.14.3, §3.21.2 |
| Operator abuse of offboarding | The operator only grants a time-limited, revocable export exception; owners export; legal and security restrictions take precedence | OD-23; §3.22 |
| Secrets in packages | Never exported; closed schemas; vendor-field name check; seeded-secret test EX3 | §3.8.1–§3.8.2 |
| Tampered or substituted package | SHA-256 per entry; optional Ed25519/ES256 JWS against configured trust anchors; unsigned packages need a digest confirmed by the owner named in `exported_by` over an independent channel, plus audited acceptance; revalidated at execution | OD-9; §3.9 |
| Forged or replayed cutover step | Receipts bound to transfer, package digest, both instance identifiers, one `import_id` and the exact earlier receipt; signed or independently verified for the named instance; acceptance atomic with its effect, single use, lost responses replayed byte for byte | OD-21; §3.20.4, §3.20.9 |
| Wrong destination or stale attempt | Retirement records the one destination instance, attempt and ready receipt; another destination, or an older cancelled attempt, can neither activate nor reverse | Codex round 5; §3.20.6–§3.20.7 |
| Stale permissions after migration | A security change after the capture point invalidates the export or the held transfer; retirement refused, so the target cannot activate | OD-24; §3.14.2, §3.20.5 |
| Stale data from a retired source | No interface (tools, search, feed, resources, caches) serves a retired scope; `scope_retired` only to former access holders | OD-21; §3.20.8 |
| Stale writer after lease expiry | Freeze generation fences settlement, capture, finalization and hold; every write path checks the durable freeze | Codex R1/R2; §3.14.5 |
| Malicious archive | Path traversal, symbolic-link, duplicate-name and zip-bomb limits before extraction | §3.2 |
| Probing other tenants | `identity_unavailable` to owners; detail to the operator only; dry-runs audited and rate limited | OD-7; §3.15.2 |
| Access escalation through import | Imported grants, policies and roles inert; restriction mode `on` preserved; no credential or token crosses | §3.7, §3.16 |
| Cross-tenant leakage through audit | Only eligible events included or counted; unrelated tenant, instance and organization activity changes nothing in a package; `detail` omitted for authentication and project-relevant organization events | OD-11, I-6, Codex R3; §3.10 |

## 4. Data integrity

- **Completeness:** every version of every lineage, every completed or
  aborted resolution record of every action, the directory, the access
  definitions, and the scope's audit history (§3.4, §3.10).
- **Consistency:** one capture point under the freeze, after drain and
  settlement, finalized atomically against the freeze generation
  (§3.14.3).
- **Fidelity:** stored values exported verbatim, including v0.3 legacy
  identifiers and pre-v0.4 subject keys (OD-19). Derived state is
  recomputed, never copied or repaired (§3.6.6).
- **Proof:** the per-project knowledge digest (RFC 8785; top-level scope
  fields, `null` members and empty `tags`/`rationale` removed; nested
  values kept) is the same for both identity modes and both purposes
  (copies restore original resolution identifiers). Test vectors fix it
  across implementations (§3.18.2).
- **Post-import validation (phase 9)** before anything becomes visible;
  any failure leaves nothing visible and is audited (§3.18.4).
- **Atomicity:** one visibility switch that is also the completion;
  exclusive recovery lease; durable, import-tagged cleanup; continuation
  only by `import_id` (§3.11.4).

## 5. Rollback, cancellation and recovery

| Situation | Behaviour | Ref |
|---|---|---|
| Export fails, crashes or loses its lease | No package; temporary files removed; a stale holder cannot finish; the freeze is released by the export, expiry or recovery, never a hold | §3.14.5, §3.17.1 |
| Security change after capture | Copy export fails `snapshot_invalidated`; held transfer becomes `invalidated` and cannot retire | §3.14.2, §3.20.5 |
| Import fails before or after the commit point | Nothing visible; staged data tagged with the `import_id` removed | §3.11.4, §3.17.3 |
| Transfer cancelled before cutover | Source hold released; target staged data removed; target never activated | §3.20.6 |
| Completed copy must be reversed | Archived, never purged; post-import changes counted and confirmed; audited | OD-15; §3.17.3 |
| Activated transfer must be reversed | Target retired; source reinstated only with a receipt bound to the attempt it retired against, if the target never activated or is unchanged; equal digests are not enough: every target security change must be mapped with an unambiguous scope (unmapped count 0; a client-policy change names principal, project and typed OAuth client) and is applied to the source atomically as an intersection that never broadens access; otherwise a new transfer carries the later writes forward | OD-15, OD-21, OD-24; §3.20.7 |

## 6. Identity mapping

| Identifier | `preserve` | `rehome` |
|---|---|---|
| Organization, project | Kept; precheck fails if either exists anywhere in the target instance (including retired) | New; originals in the import record. Every same-instance transfer is `rehome` |
| `artifact_id`, `lineage_id`, `supersedes`, `merged_from` | Kept | Kept (OD-4) |
| Record and resolution `organization_id`, `project` | Kept | Rewritten; originals in the import record (OD-5) |
| `conflict_id` in resolution records | Kept | Re-derived from the target scope; mapping kept (OD-5) |
| `resolution_id`, transfer | Kept; across instances imported, within one instance ownership moves at cutover | Same (OD-22) |
| `resolution_id`, copy | New `res_` UUID v4; versions remapped; mapping in the import record; only the new identifiers are collision-checked, so a same-instance copy is valid | Same (OD-22) |
| Principals in provenance and audit | Kept; shown through an explicit owner-confirmed mapping only | Same |
| Principals for access | `unmapped` until an owner maps or creates one deactivated | Same |
| OAuth clients | Metadata-document clients map to themselves; pre-registered clients re-registered by an administrator | Same |

## 7. Outstanding technical concerns (none block protocol approval)

1. **Write outage of an organization export (OD-6).** The organization
   is read-only for drain, settle and capture, and for a transfer until
   cutover. It is unmeasured; any future implementation must measure it
   and make the drain timeout and lease configurable.
2. **Every writer path must honour the freeze** (§3.14.5). For a store
   layout without a shared transaction, this is the main implementation
   risk.
3. **Cross-instance cutover is manual** (receipts carried by people)
   until direct instance-to-instance migration exists (EI-O10).
4. **Transfer whose source is lost before cutover** cannot be activated
   (EI-O11). Recovery from loss relies on copy packages.
5. **Retired data retention** is a deployment and legal policy; the
   protocol only forbids serving it.
6. **Personal data in audit history** (OD-11): packages are confidential
   personal data.
7. **Package size** (EI-O2): no splitting, no standardized maximum.
8. **No operational evidence.** The checks cover documents, schemas and
   static packages. Running behaviour is specified by EX1–EX22 and
   IM1–IM41, which no implementation has been tested against.

## 8. Next steps

- Codex: re-verification of the round-6 corrections (client-policy key
  in reinstatement, copy-collision masking, complete receipt comparison,
  per-command CLI output), requested in Talvik MAK4I. Round 5 was
  verified with these four findings (NO-GO at 3ce58ce).
- Owner: accept MAK-0010 r0.3; merge and the v0.4 tag only on explicit
  approval.
- Reference implementation: deferred indefinitely; no work without a
  documented business need and owner authorization.

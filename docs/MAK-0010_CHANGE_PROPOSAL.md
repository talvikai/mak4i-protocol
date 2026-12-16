# MAK-0010 change proposal and decision record (native organization and project migration)

**Status: protocol complete for owner approval, round 4 (2026-12-15), with round-5 review corrections (2026-12-16).**
All owner decisions are approved and applied: OD-1–OD-24 and
interpretations I-1–I-6. Every finding of Codex's two independent reviews
of r0.2 is addressed. Nothing is merged, released, tagged or
implemented, and no production migration is authorized. The Friday
2026-12-18 meeting with Shivam is an engagement discussion. It is not an
approval dependency for this protocol.

| Role | Who |
|---|---|
| Lead protocol architect | Claude |
| Independent protocol reviewer | Codex |
| Final approval | The owner |

Normative text: [MAK-0010](../standards/MAK-0010.md) revision 0.3.
Acceptance criteria: [CONFORMANCE.md](../CONFORMANCE.md#mak-0010-portable-export-and-import-migration-profile),
profile `server-migration` (EX1–EX22, IM1–IM41). Architecture summary:
[MAK-0010_ARCHITECTURE_REVIEW.md](MAK-0010_ARCHITECTURE_REVIEW.md).

Earlier documents on this branch, in order:
1. [EXPORT_IMPORT_ASSESSMENT.md](EXPORT_IMPORT_ASSESSMENT.md), findings
   F1–F14;
2. [EXPORT_IMPORT_HANDOFF.md](EXPORT_IMPORT_HANDOFF.md), round 1;
3. [NATIVE_MIG_001_WORKING_NOTES.md](NATIVE_MIG_001_WORKING_NOTES.md),
   gaps G1–G8;
4. round 2 of this document (commit `c034704`), options for OD-1–OD-20;
5. round 3 (commit `fe6758d`, MAK-0010 r0.2), OD-1–OD-20 applied and
   OD-21–OD-24 proposed.

This record supersedes their decision lists.

## 0. Inputs

**Talvik MAK4I** (connection "MAK4I Enterprise", organization *Talvik*
`org_eee1914a-d4f1-48e7-8329-fc2f0af7702b`, project *MAK4I*
`prj_b3c14c18-b9f1-42a4-b5a7-930ed23231ea`), read 2026-12-15:
- `MAK-0010-OD-1` … `MAK-0010-OD-24` and `MAK-0010-I-1` …
  `MAK-0010-I-6`: type `decision`, revision 1.0, active, recorded by the
  human owner principal;
- Codex's reviews of `fe6758d`: `mak-0010-independent-review-fe6758d`
  and `codex-protocol-closeout-native-first-20261215` (findings R1–R8
  and four follow-ups);
- `WAAD-NATIVE-FIRST-2026-12-15`: WAAD Governance builds native-first;
  native export/import implementation stays deferred; Friday is an
  engagement discussion only.

**Repositories.** Protocol `main` `6fb94a7` (v0.4 Draft, untagged).
This round is on branch `proposal/mak-0010-owner-decisions`. The
Reference was not changed (OD-20).

## 1. What round 4 changes

- **OD-21–OD-24 and I-1–I-6 applied.** No text is marked *Pending* any
  more.
- **Transfer and copy** (OD-21, OD-22): purpose in the manifest; source
  hold; a cutover that retires the source before the target is
  activated; invalidation; cancellation; controlled reversal; retired
  scopes; migration receipts across instances (MAK-0010 §3.20, new
  schema `migration-receipt`).
- **Suspended organizations** (OD-23): export only under an
  operator-granted, time-limited, revocable export exception (§3.22).
- **Security changes** (OD-24): never frozen; a change after the capture
  point invalidates the export or the held transfer (§3.14.2, §3.20.5).
- **Codex findings** (§4): freeze-generation fencing and enforcement on
  every write path; audit boundary and eligible-only withheld counts;
  origin evidence bound to the exporting owner; one visibility switch,
  exclusive recovery and durable cleanup; retry recognition; digest
  normalization depth and RFC 8785 vectors; `server-migration` in the
  profile enumeration.
- **Criteria** EX14–EX22 and IM26–IM36 added; 13 existing criteria
  sharpened.
- **Schemas:** `migration-receipt` (new); `export-manifest`,
  `export-report`, `import-report`, `common` and `error` updated; 26 new
  examples (259 in total).
- **Fixtures:** 32 packages (8 valid, 24 invalid), up from 25; 27 digest
  vector checks; 7 audit selection checks.
- **Amendments** to MAK-0004 §A7.6, MAK-0005 §A3.3, MAK-0006 §1.2–§1.3,
  §8.1, §8.2 and §8.6, and MAK-0008 §9.2, §10.5 and §14.3.
- **Reference implementation deferred indefinitely** (§8), replacing the
  post-Friday implementation sequence of round 3.

## 2. Owner decisions and how they are applied

Every decision was approved on 2026-12-15 and is recorded in Talvik
MAK4I as `MAK-0010-OD-n`. Section references are to MAK-0010 r0.3.

| OD | Decision | Applied in |
|---|---|---|
| 1 | Separate normative standard, MAK-0010 (number provisional); package format and administrative operations; binding deferred; vendor-neutral | §1, §2 |
| 2 | v1: organization import creates a new organization; project import creates a new project; no merge, overwrite or replacement | §2.2, §3.1.3, §3.6.2; IM21 |
| 3 | Both `preserve` and `rehome`; collisions rejected, never overwritten | §3.6.1–§3.6.2 |
| 4 | Every `artifact_id` and lineage reference kept verbatim; authored knowledge never modified; MAK-0005 §A8.1 amended | §3.6.3; MAK-0005 §A8.1; IM2 |
| 5 | `rehome` rewrites `organization_id` and `project`, re-derives `conflict_id`, keeps originals; MAK-0005 §A3.3 amended | §3.6.4; MAK-0005 §A3.3; MAK-0004 §A4.1; IM2 |
| 6 | Freeze scope equals migration scope, including the control plane; drain, block new writes, settle before capture; unrelated scopes unaffected; `scope_fenced`; safe fence recovery; snapshot release distinct from cutover | §3.14, §3.17.1; EX8–EX10, EX16 |
| 7 | Mandatory two-step migration with revalidation; dry-run changes nothing; owners get `identity_unavailable`, the operator gets detail | §3.1.4, §3.11.3, §3.15.2; EX11, IM9, IM14, IM19 |
| 8 | Non-secret metadata of pre-registered OAuth clients; metadata-document clients map to themselves; nothing registered or granted automatically | §3.16; IM16 |
| 9 | Signatures optional; integrity always checked; invalid fails; unsigned or untrusted needs independently verified origin and audited acceptance; stricter organization policy; fail closed | §3.9.5–§3.9.6a; IM6, IM34 |
| 10 | Documented encrypted delivery; in transit and at rest; keys separate; temporary files managed; customer key management | §3.8.4; EX13 |
| 11 | Audit history migrates by default as an immutable archive, validated; no `project.imported` event; separate migration metadata | §3.10, §3.11.7; EX12, EX18, IM23, IM24 |
| 12 | Only organization owners export; operator, members and agents have no export privilege; import authority separate | §3.1.2–§3.1.3; MAK-0006 §8.1–§8.2; EX6 |
| 13 | Separate `format_version`; exporter's protocol release in the manifest; prechecks validate compatibility | §3.13.1, §3.13.6; GOVERNANCE; IM12 |
| 14 | `resolution_id` unique within the implementation, never reused; persistent resolution mapping; collisions detected in prechecks | §3.6.7; MAK-0004 §A7.6; IM22 |
| 15 | Rollback archives, never purges; safe staged cleanup; audited rollback; post-import writes protected; controlled source reactivation | §3.17.3, §3.20.7; IM18, IM25, EX20 |
| 16 | Per-project knowledge digest; independent post-import validation; failure prevents completion | §3.18; IM17, IM20, IM35 |
| 17 | MAK-0010 folded into v0.4 before its tag | §1; STANDARDS, SPEC, CONFORMANCE, CHANGELOG |
| 18 | Administrative CLI as the v1 interface; logic independent of the interface | §3.21 |
| 19 | v0.3 legacy data → v0.4 and v0.4 → v0.4, no manual knowledge change | §3.13.4, §5; IM13 |
| 20 | Protocol first; no Reference authorization or committed Reference scope | §5; this document §8 |
| 21 | Copy is distinct from migration with ownership transfer. A retired source allows neither reads nor writes and never serves stale data. Reads continue and writes are fenced during the freeze. The destination stays inaccessible while staged and validated. Cutover retires the source before the destination becomes writable. Cancellation before cutover restores the source and leaves the destination inactive. After cutover: controlled reconciliation, never automatic source reactivation or dual writable authority | §3.20 (purposes, hold, cutover, invalidation, cancellation, reversal, retired scopes, receipts), §3.11.4, §3.17; MAK-0006 §1.3; MAK-0008 §9.2, §14.3; EX14, EX19, EX20, IM26–IM28 |
| 22 | Migration keeps resolution identifiers, transferring record ownership within one instance; copies get new identifiers with explicit mappings; unexpected collisions rejected; cancellation keeps identifiers and ownership; UUID v4, no reuse; history, timestamps and provenance kept; ownership transfers audited | §3.6.7, §3.18.2, §3.12.1; MAK-0004 §A7.6; MAK-0005 §A3.3; IM22, IM29, IM30 |
| 23 | Suspended organization non-functional and archived; logged administrative audit access only; owner-only export through a time-limited, revocable, audited exception enabled by an instance administrator; no operator export privilege; no normal access restored; security and legal restrictions take precedence | §3.22; MAK-0006 §1.2, §8.1; EX21 |
| 24 | During a freeze, block creation, updates, conflict resolution and new grants; allow permission revocation, deactivation, credential and token revocation and audit logging. Security changes affecting the snapshot invalidate it, block activation with stale permissions, need new prechecks and a new export, and are audited. They stay effective after cancellation | §3.14.2, §3.20.5, §3.1.4; EX15, EX17, EX22 |

### 2.1 Interpretations confirmed by the owner

| Id | Confirmed reading | Applied in |
|---|---|---|
| I-1 | Every export freezes its scope, even with snapshot isolation; reads continue; security revocations stay permitted (OD-24); a retired source serves nothing (OD-21) | §3.14.1, §3.14.2 |
| I-2 | No opt-out of audit history; the entry is always present, possibly empty | §3.10.1; EX12 |
| I-3 | Only authenticated human owners export; agents cannot, even with `role = owner`; agents may help plan; enforced server-side for every interface; unauthorized attempts audited | §3.1.2, §3.21.2; EX6 |
| I-4 | Mandatory export and import prechecks; at most 24 hours, shorter if configured; revalidation at execution; invalidated by relevant security or eligibility changes | §3.1.4; EX11, EX22, IM19 |
| I-5 | Organization import by a human instance operator; project import by a human destination owner; export by a human source owner; the operator has no export privilege | §3.1.2–§3.1.3; IM36 |
| I-6 | Project packages exclude unrelated organization events, uncounted; they include organization events that directly affect the project's security, permissions or governance, with safe redaction; organization packages include organization-wide history | §3.10.1, §3.10.3–§3.10.4; EX18; audit selection checks |

## 3. Where the owner overrode a recommendation

**Round 2 → round 3** (OD-1–OD-20), unchanged from round 3:

| OD | Round 2 recommended | Owner decided |
|---|---|---|
| 6 | Freeze one project at a time | Freeze the whole migration scope, including the control plane |
| 7 | Dry-run optional | Prechecks and dry-run mandatory, with revalidation |
| 9 | Unsigned packages on acceptance alone | Acceptance plus independently verified origin; configurable policy |
| 11 | Audit archive opt-in; new `project.imported` event | Audit migrates by default; no new event |
| 12 | Owners and the operator export | Owners only |
| 17 | Release in v0.5 | Fold into v0.4 |
| 20 | Partial Reference by 2026-12-31 | Protocol only |

**Round 3 → round 4** (OD-21–OD-24, I-6):

| Decision | Claude recommended (r0.2) | Codex recommended | Owner decided | Consequence |
|---|---|---|---|---|
| OD-21 | Optional source hold; release on a rolled-back target **or an acknowledgement of two writable copies** | Optional durable hold for transfer; proof that target writes stopped and later edits reconciled before release; copies separate | **Transfer and copy are distinct.** A transfer always holds, then **retires** the source: no reads and no writes. Never two writable authorities, never reactivation on acknowledgement | §3.20 rewritten: mandatory hold for transfer, ordered cutover, retired scopes, receipts, reinstatement only with verified evidence and unchanged digests; otherwise `reconciliation_required` and a forward transfer. My acknowledgement path is removed |
| OD-22 | New `resolution_id`s on every `rehome`, with a mapping | Reject same-instance collisions; keep identifiers | **Transfer keeps identifiers and moves ownership within one instance; copy assigns new identifiers** | Overrides both recommendations. §3.6.7: ownership transfer at cutover in the same atomic step; copy remaps versions' `resolution_id`; the digest restores original identifiers; MAK-0005 §A3.3 amended for the copy remap |
| OD-23 | Operator-granted, time-limited export allowance | Same, default deny, tight scope, expiry and revocation tests | Adopted, **with** archive semantics, logged audit access, revocability, and the precedence of security and legal restrictions | §3.22 |
| OD-24 | Never block revocation and deactivation; deactivation after the drain fails the export | Never delay security changes; invalidate any affected capture or entitlement | Adopted and **widened**: permission revocation too; activation with stale permissions blocked; effects survive cancellation | §3.14.2 (capture point rule), §3.20.5 (invalidated transfers) |
| I-6 | Organization events that name no project are excluded from project packages | Omit no-project events from project counts | Confirmed **with a condition**: include the ones that affect the project's security, permissions or governance | §3.10.1 item 2: defined by action class and by naming a principal or client of the package; `detail` always omitted |

Consequences worth the owner's attention:
- **A transfer has a short window with neither copy accessible** across
  instances (between retirement and activation). This is the price of
  never having two writable copies. Within one instance the cutover is
  one transaction, with no window.
- **Recovery after loss uses copies.** A transfer package cannot be
  imported as a copy (§3.20.1). If a transfer's source is lost before
  cutover, the target cannot be activated (open item EI-O11). Owners who
  need recovery packages export with purpose `copy`, which assigns new
  resolution identifiers at import (OD-22).
- **Same-instance transfer is always `rehome`.** The source keeps its
  project identifier while retired, and identifiers are never reused.

## 4. Codex review findings and their disposition

Sources: `mak-0010-independent-review-fe6758d` (follow-ups 1–4) and
`codex-protocol-closeout-native-first-20261215` (R1–R8). Several overlap.

| Finding | Severity | Disposition | Where | Evidence |
|---|---|---|---|---|
| R1/R2: an expired lease holder can resume capture after writes restart; a lock or service stop does not protect scoped and background writers | High | Monotonic freeze generation; every step after the freeze fenced on it; atomic finalize that verifies the generation and releases or holds; every write path checks the durable freeze with its own commit | §3.14.3 steps 2 and 6, §3.14.5 | EX16 |
| R3 + follow-up 2: withheld counts can disclose unrelated activity; revocation both historical input and "no exported data"; no audit boundary | High | Audit boundary = capture point. Only eligible events counted (two reasons). Instance and unrelated events neither included nor counted. Security changes classified against the capture point | §3.10, §3.14.2 | EX12, EX15, EX18; 7 audit selection checks in `export_fixtures.py check`, including unchanged output under unrelated tenant, instance and same-organization activity |
| R3: preserve the cursor floor rule with old, equal and new cursors | — | Criterion extended | §3.11.7 | IM24 |
| R4: origin evidence bound to manifest, exporter and channel; never a packaged checksum; changed digest and revoked trust at execution | Medium | Manifest `exported_by`; statement names the exporting owner and the channel's authentication; packaged or same-channel checksums never count; revalidation at execution (§3.9.6a) | §3.3, §3.9.6–§3.9.6a | IM34; fixture `invalid/origin-confirmed-by-other-principal`, `invalid/exporter-not-human-owner` |
| R4 + follow-up 3: source operator denial versus destination import authority | Medium | §3.1.2 covers the source side and names the operator's only source roles; §3.1.3 covers destination authority separately | §3.1.2–§3.1.3 | IM36 |
| R5: recovery races cleanup; crash between visibility and completion; direct discovery; exclusive recovery; durable cleanup; retry by import ID; later edits kept; no reactivation on acknowledgement | High | One visibility switch that is also the completion; all readers including by-identifier lookup consult it; exclusive recovery lease with generation; durable cleanup status; continuation only by `import_id`; removal never touches a visible target; reactivation only under §3.20.7 | §3.11.4, §3.11.6, §3.20.7 | IM31, IM32, EX20 |
| R6: permanent resolution identity; same-instance retry versus new copy; every resolution action, pending and aborted histories, candidate joins | High | Retry only by `import_id`; transfer packages activated at most once; OD-22 semantics; new fixture covering `merge`, `separate_subjects` and an aborted record; verifier checks copy remapping and candidate links | §3.6.7, §3.11.6 | IM29, IM30, IM33; fixture `valid/project-all-resolution-actions` |
| R7 + follow-up 4: null removal depth; nested parameters; absent versus `[]` tags; mixed-case keys; non-ASCII names; serializer behaviour | Medium | Top-level only; nested values kept as stored; `tags: []` and `rationale: ""` treated as omitted (MAK-0005 equivalence, matching Reference defaults); subject keys never normalized; full RFC 8785 canonicalizer (UTF-16 member order, ECMAScript numbers); implementations compute from their own stored values | §3.18.2 | IM35; `fixtures/export-import/digest-vectors.json`: 5 hand-written RFC 8785 canonical vectors and 13 digests with 9 relations |
| R8 + follow-up 1: `server-migration` fails the closed profile enumeration | High | Added to `common.schema.json` profiles; MAK-0008 §10.5 amended; positive and negative whoami examples | `common.schema.json`; MAK-0008 §10.5 | `mak4i_whoami.output.valid-migration-profile.json`, `…invalid-unknown-profile.json` |
| Follow-up 3: §3.20.3 permits a second writable copy on acknowledgement | — | Removed; see OD-21 | §3.20.7 | EX20 |
| Proposal §8: replace post-Friday implementation planning with indefinite deferral | — | Done; MAK-0010 §5 too | §8 below; MAK-0010 §5 | — |
| Round 5, H1 (§3.20.4/§3.20.9, schema): `source_retired` requires only `export_id`; target and `import_id` optional; `issuer` informational. Two destinations can share package, preserved scope IDs and digests; receiver-local single use does not establish a unique destination; another cancelled staging could supply a reversal receipt (Codex, c55291e) | High | Every receipt requires `receipt_id`, `export_id`, `import_id`, source and target with `instance_id`; every receipt after `target_ready` names that exact receipt (`ready_receipt`); `target_retired` names its `source_retired` receipt. Retirement records the destination instance, attempt and ready receipt; activation, cancellation and reversal check them | §3.20.4, §3.20.6, §3.20.7, §3.20.9; `migration-receipt.schema.json` | IM27, IM28, IM37; `receipts:` scenarios (a)–(c); invalid examples `…-without-target-or-import`, `…-without-ready-receipt`, `…-target-without-instance`, `…-source-without-instance` |
| Round 5, H1 follow-up: A cancelled, B staged and retired against; A's older `target_cancelled` still matches package, scope and digest (Codex, Dec 16 recheck) | High | Reinstatement requires the recorded destination instance, `import_id` and ready receipt; a cancelled attempt never authorizes another | §3.20.6, §3.20.7 | IM37(a); `receipts: A cancelled, B activated` |
| Round 5, H1: persist acceptance atomically with its effect; identical durable receipt bytes after lost delivery without repeating the effect; serialize cancellation vs activation; durable terminal state after restart | High | Acceptance, effect and response stored atomically; same receipt returns recorded bytes; reused `receipt_id` with other bytes refused; activation and cancellation serialized, terminal state durable | §3.20.4, §3.20.9 | IM38; `receipts: lost response`, `cancel then activate … after restart` |
| Round 5, H2 (§3.20.7): digest equality cannot prove reconciliation; `grant_revoke` without `source_project_id`; client-policy narrowing not expressible | High | Equal digests declared insufficient. Six change kinds with required scope fields; `unmapped_security_changes` must be 0; changes outside the transfer or without mapping refuse with `reconciliation_required`; listed changes applied atomically | §3.20.7; schema `$defs/securityChange` | EX20, IM39; `receipts:` same digest + altered access (applied / unmapped / outside project / unmapped principal); example `invalid-grant-revoke-without-project.json`, `invalid-client-policy-narrow-without-client.json` |
| Round 5, M (§3.6.7): collision text contradicts "copy cannot collide" | Medium | Split by purpose: copy checks only generated identifiers; originals kept as `resolution_id_map` evidence; same-instance copy valid | §3.6.7 | IM40; `receipts:` copy scenarios |
| Round 5, advisory (§3.11.7, §3.4.8): same cursor does not establish same permissions or session | — | Stated: a cursor is a position, never permission evidence; reauthorize and cold-refresh after a change of installation or access context | §3.11.7 | IM24 (unchanged) |
| Round 6, H1 (§3.20.7, schema, IM39, scenario c6): `client_policy_narrow` accepted with project, `client_id` and permissions only; two principals sharing one OAuth client have separate ceilings, so reinstatement cannot tell whose access to narrow (Codex NO-GO at 3ce58ce) | High | `client_policy_narrow` requires the full MAK-0006 §5.7.2 key: source principal, source project, typed `client` (`kind` `oauth_client` only) and remaining permissions. Unmapped or ambiguous clients and `credential` policies (no source counterpart) count as unmapped. Restrictions applied as intersections with the current grant or ceiling (never broaden); one principal's change never alters another's policy; no credential crosses; a refusal leaves the source retired and unchanged | §3.20.7; schema `$defs/securityChange` | EX20, IM39; `receipts:` two principals sharing one client, intersection never broadens, unmapped client refused with no change, missing principal, credential client; examples `invalid-client-policy-narrow-without-principal.json`, `…-without-client-kind.json`, `…-credential-client.json`, `…-untyped-client-id.json` |
| Round 6, M1 (IM22 vs §3.6.7/IM40; §3.15.2): IM22 still rejected any existing package resolution ID except a same-instance transfer; generated-collision disclosure not masked | Medium | IM22 limited to transfers; copies check generated identifiers only. A generated collision follows §3.15.2: owner sees `identity_unavailable` (detail only inside the owner's own organization), operator sees `identity_collision` with identifier and organization | §3.6.7; CONFORMANCE IM22, IM40 | `receipts:` same-instance copy valid; forced generated collision as owner, as operator, inside the owner's own organization |
| Round 6, M2 (`export_fixtures.py` `TargetModel.activate`): single-field changes to `transfer_id`, `export_id` or `projects[0].knowledge_sha256` still activated | Medium | The model compares every binding field (expected issuer instance from the receiver's record, transfer, export, package digest, `import_id`, ready receipt, source and target scopes) and the exact project tuples (no missing or duplicate entries); refusal leaves state unchanged and the genuine receipt still activates. §3.20.9 states the complete comparison | §3.20.9; `scripts/export_fixtures.py` | IM28; nine single-field activation negatives plus a duplicate-entry retirement negative; mutation check: removing each comparison makes its scenarios fail |
| Round 6, M3 (§3.21.3): every operation must emit a schema report, but rollback, access application, mapping, exception administration, status and audit queries had no operation value | Medium | §3.21.3 names, per command, the schema and `operation`/`command` value. New schema `migration-admin-output` for queries (`export_freezes`, `audit_read`, `import_status`) and administrative operations (`exception_grant`, `exception_revoke`, `import_map`, `import_apply_access`, `import_rollback`), distinguished by `category`. Failures: same output with `outcome: failed` and an error finding, or `error.schema.json` before authentication; non-zero exit | §3.21.3; `migration-admin-output.schema.json` | IM41; `cli:` coverage check (every row names an existing value; every value produced); 8 valid and 7 invalid examples |
| Round 7, M3 residual (§3.12.2, §3.21.3): a dry-run that fails before the manifest is read had to emit `import-report`, whose required package digest, identifier, purpose and authenticity cannot yet be known (Codex NO-GO at 981dca8; H1, M1, M2 closed) | Medium | A report is written only when every required field is known truthfully. Earlier failures, even after authentication, return `error.schema.json` JSON with no placeholder values: malformed package (`validation_error`, reason `container_invalid`), unknown or inaccessible identifier (`not_found`, identical body, §3.15.2), access denied before report metadata exists (`access_denied`); non-zero exit. The §3.21.3 table gains a normative early-failure column | §3.12.2, §3.21.3 | IM41; `cli:` every row's early-failure path is `error`; malformed-package error example conforms; unknown and inaccessible responses byte-identical; dry-run report without package metadata rejected (`invalid-failed-dry-run-without-package-metadata.json`); normal failed report after the manifest is read (`valid-failed-integrity.json`). Mutation checks: differing unknown/inaccessible bodies and a row without `error` each fail |
| Round 5 narrowings (cancellation before readiness issues no receipt; reports reference receipts by SHA-256) | — | Accepted by Codex (`mak-0010-pr20-round5-response-3ce58ce`) | §3.20.6, §3.12.2 | — |
| Keep optional profile, preserve legacy IDs, test fresh assignment separately, no dependency on Reference migration | — | Unchanged and confirmed: profile optional; legacy fixture `valid/project-legacy-v0.3`; MAK-0010 adds no tool | §1, §3.13.4 | IM13 |

## 5. Items assigned to Claude and Codex (R-1–R-8 of round 3)

| Id | Item | Status |
|---|---|---|
| R-1 | Safe fence recovery | Closed: lease plus generation fencing (§3.14.5) |
| R-2 | Offline scoped freeze | Closed by OD-6 and I-1 |
| R-3 | Mixed and global audit; authentication history; feed positions | Closed by I-6 and Codex R3 (§3.10) |
| R-4 | Independent origin verification | Closed: bound to `exported_by`, revalidated (§3.9.6a) |
| R-5 | Recovery and cutover | Closed by OD-21 and Codex R5 (§3.11.4, §3.20) |
| R-6 | Reuse of the resolution schema | Closed: no new structure; copy mapping in the import record |
| R-7 | Null normalization | Closed: top-level normalization plus the `tags` and `rationale` empties, with vectors |
| R-8 | v0.4 identifiers, compatibility, gates | Closed: §8 |

## 6. Reconciliation with Codex's records

- Codex's four owner questions of 2026-12-10 remain answered (OD-2,
  OD-6, OD-11).
- Codex's local "native transfer draft 1" (2026-12-14) supported only
  completed `select_winner` history. MAK-0010 keeps every action and
  settled state (OD-14, OD-22); any later implementation must follow
  MAK-0010.
- Codex's OD-22 recommendation (reject same-instance collisions) is
  superseded by the owner's decision. Codex is asked to verify the
  ownership-transfer semantics, as OD-22 requires.
- Codex's estimates of 2026-12-10 and 2026-12-14 are void: native
  export and import implementation is deferred indefinitely.

## 7. Evidence on this branch

- `python scripts/validate_protocol.py`: all seven checks pass (31
  schemas, 290 examples, 13 artifacts, 43 Markdown files, 10 standards,
  status, 15 consistency checks).
- `python scripts/export_fixtures.py check`: 116 of 116 pass, namely
  32 fixtures (8 valid, 24 invalid), 5 RFC 8785 canonical vectors,
  13 digest vectors, 9 digest relations, 7 audit selection checks,
  30 receipt/collision scenarios (rounds 5 and 6) and 24 CLI output
  coverage checks (rounds 6 and 7). Each new invalid example fails on its
  intended field. Mutation checks: removing the binding-field
  comparison, the project-tuple comparison, the duplicate-entry check,
  the client-mapping check, the intersection, or the application of
  restrictions each makes its scenarios fail (round 6); likewise the
  binding, unmapped-count, replay and activation checks (round 5).
  Every valid package keeps its knowledge digest when re-homed, and when
  copied and restored. `build` is deterministic (two builds are
  byte-identical).
- These checks verify documents, schemas and static packages. No
  running migration was exercised: no implementation exists, and none
  is authorized.
- No Reference code, production data or cloud resource was used.

## 8. v0.4 impact and schedule

**v0.4.** MAK-0010 carries identifiers verbatim and adds no tool, so it
is compatible with server-assigned `art_` identifiers. Restored versions
are not newly persisted (MAK-0005 §A8.1), create idempotency bindings
are not exported, and subject occupancy is recomputed at the target.
`server-migration` is optional: tagging v0.4 requires no implementation
to support it.

**Remaining protocol work:**

| Work | Who | Days |
|---|---|---|
| Final independent verification of the r0.3 deltas | Codex | done: changes requested (c55291e) |
| Round-5 corrections | Claude | done (3ce58ce) |
| Re-verification of the round-5 corrections | Codex | done: NO-GO, H1 and M1–M3 (3ce58ce) |
| Round-6 corrections | Claude | done (981dca8) |
| Re-verification of the round-6 corrections | Codex | done: H1, M1, M2 closed; NO-GO on M3 residual (981dca8) |
| Round-7 correction (M3 residual) | Claude | done (this commit) |
| Re-verification of the round-7 correction | Codex | 0.25 |
| Owner approval, then merge and v0.4 tag only on explicit approval | Owner | — |

**Reference implementation: deferred indefinitely.** No plan, scope or
estimate exists. Work starts only on a documented business need and the
owner's explicit authorization (OD-20, `WAAD-NATIVE-FIRST-2026-12-15`).
Existing Reference and lab work (commits `2178f99` and lab `f4ac826`,
per Codex) is preserved and was not touched. WAAD Governance has no
dependency on migration.

## 9. Final independent review request (Codex)

Please verify the r0.3 deltas independently, starting from MAK-0010 and
the diff of this round rather than from this record:
1. §3.20 and §3.11.4: can any crash, race or message loss across two
   instances produce two writable copies, a served retired scope, a
   visible partial import, or lost post-cutover writes?
2. §3.6.7 and §3.18.2: OD-22 feasibility against the data model and
   historical audit references, including same-instance ownership
   transfer and copy remapping.
3. §3.10 and §3.14.2: audit eligibility and the capture-point rule for
   security changes.
4. The dispositions in §4, against your findings.
5. Both check results on the revised commit.

## 10. Remaining blockers and gates

**Blocking protocol approval:**
1. Codex's re-verification of the round-7 correction (M3 residual: early failures as `error.schema.json`; to be requested in Talvik MAK4I).
2. The owner's acceptance of MAK-0010 r0.3.

**Not blocking:**
- No operational evidence until an implementation exists; the EX and IM
  criteria are the gate for any future `server-migration` claim.
- Open items EI-O2, EI-O3, EI-O5, EI-O7–EI-O11 (MAK-0010 §4.2).
- The MAK number stays provisional until a maintainer assigns it (OD-1).

**Gates:** merge into v0.4, the v0.4 tag, any release, any Reference
implementation and any production migration each require the owner's
explicit approval.

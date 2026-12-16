# MAK4I Conformance

**Status:** Draft  
**Version:** 0.4  
**Created:** August 2026  
**Last Updated:** 2026-12-15

---

## How conformance is claimed

An implementation claims conformance **per profile and protocol
version**: "conformant to *Server: Project Records* and *Transport: HTTP
+ OAuth* at protocol 0.4". It backs the claim with evidence for every
criterion of those profiles, for example its own tests mapped one-to-one
to the criterion ids below. It reports the claimed profiles in
`mak4i_whoami.protocol.profiles`
([MAK-0008 §10.5](standards/MAK-0008.md#10-tool-catalog)).

A published, shared conformance suite and a certification process (and
any badge) are **approved future scope**
([ROADMAP.md](ROADMAP.md#approved-future-protocol-scope)). Until they exist, no implementation may be
described as "MAK4I Certified".

## Conformance profiles

| Profile (`profiles` value) | Applies to | Requires |
|---|---|---|
| **Server: Project Records** (`server-project-records`) | Servers storing governed records | All criteria of MAK-0005 Part A (P), MAK-0004 Part A (C), MAK-0006 (I), and MAK-0008 tool, error and catalog criteria (M15, M17, M19, M20, M34–M37, M40) |
| **Server: Client policies** (`server-client-policies`, optional) | Servers offering client-scoped project access (MAK-0006 §5.7) | CP1–CP12 plus the server profile |
| **Transport: stdio** (`transport-stdio`) | Servers offering stdio | I17 plus the server profile |
| **Transport: HTTP + credential** (`transport-http-credential`) | Servers offering Streamable HTTP with principal credentials | M1 (with OAuth disabled: `realm` challenge), M7, M11, M14, M18, M21, M22, M38, M39 |
| **Transport: HTTP + OAuth** (`transport-http-oauth`) | Servers offering the OAuth service | All M criteria not listed elsewhere, including M16 (two real clients) |
| **OAuth option: CIMD** (`oauth-cimd`) / **DCR** (`oauth-dcr`) | Servers enabling these registration modes | M12, M32 for the enabled mode |
| **Server: Change feed** (`server-change-feed`), optional | Servers offering the change feed and MCP resources (MAK-0008 §14) | F1–F14, plus the server profile |
| **Server: Migration** (`server-migration`), optional, *proposed for v0.4* | Servers offering portable export and import (MAK-0010) | EX1–EX22 and IM1–IM41 (IM24 only with `server-change-feed`), plus the server profile |
| **Client/SDK** (`client-sdk`) | Clients and SDKs | K1–K14 |
| **Artifact** (`artifact`) | MAK-0001 packaging metadata documents | A1–A4 |

Architecture-defined standards and Drafts (In Progress) (below) belong to no profile.

---

## Acceptance criteria

Each item names the governing section. The criteria are written as
observable behaviors, so an implementation's tests (or a future shared
suite) can map evidence to them one-to-one.

### MAK-0005 Part A: project records

- [ ] P1 Create starts a lineage at version 1.0 with `lineage_id = artifact_id`, the first version's server-assigned identifier (§A3.1, §A8.1).
- [ ] P2 Supersede of a non-head fails `artifact_not_active`; nothing written (§A4.1).
- [ ] P3 Two concurrent supersessions of one head: exactly one succeeds, the other fails `stale_head`, no partial write (§A4.2).
- [ ] P4 Versions are immutable except lifecycle pointers (§A3.3).
- [ ] P5 Subject key normalized (NFC + trim), carried forward, change rejected `subject_key_change`, release recorded, no reclaim (§A5).
- [ ] P6 Legacy versions without subject fields or provenance remain readable and are never rewritten (§A5.5).
- [ ] P7 Integrity errors (`zero_active`, `multiple_active`, `dangling_pointer`) are reported, never guessed (§A7).
- [ ] P8 Records validate against `project-record.schema.json`.
- [ ] P9 Server-assigned fields supplied by a writer are rejected or ignored, never stored; omitted and `null` optional fields are treated alike (§A2).
- [ ] P10 Every non-legacy version carries authenticated provenance (§A2, MAK-0006 §7).
- [ ] P11 A failed supersession leaves the lineage unchanged and is recorded in the security log (§A4.4, MAK-0006 §8.6).
- [ ] P12 Write ordering never leaves two active versions after a crash; a headless lineage is an integrity error (§A4.5).
- [ ] P13 Subject keys longer than 512 characters (after normalization) are rejected (§A5.2).
- [ ] P14 `withdrawn` is set only by conflict resolution and is terminal (§A6).
- [ ] P15 A head half-superseded by a pending resolution is not reported as `zero_active` (§A7).
- [ ] P16 A create that supplies `artifact_id` fails `validation_error` with reason `server_assigned_id`; nothing is written (§A2, §A8.1, MAK-0008 §10.2). *(Replaces the v0.3 criterion "an existing `artifact_id` fails `artifact_exists`".)*
- [ ] P17 Every version persisted by create, supersession, merge and separate_subjects gets a new identifier of the form `art_<uuid>`, distinct from every version in the project, including legacy identifiers of the same form (§A8.1–§A8.3).
- [ ] P18 A successor of a legacy head gets a server-assigned identifier, keeps `lineage_id`, and has `supersedes` equal to the legacy identifier. History of a mixed lineage returns every version in `version` order with its stored identifier; nothing is renamed (§A8.5).
- [ ] P19 A superseded identifier, legacy or server-assigned, used as `old_id` fails `artifact_not_active`. A transformed identifier (suffix stripped or incremented) is treated as unknown, never mapped to a head (§A8.6).
- [ ] P20 A crash or retry of a multi-step supersession or resolution completes with the successor identifier fixed before the first durable step; no lineage gains two successors. Refused writes, `select_winner` and reservations assign no identifier (§A8.4).
- [ ] P21 An ordinary create on an occupied subject fails `subject_exists` and writes nothing. A caller with `read` gets `details.current_artifact_ids` and `details.hidden_count`; a write-only caller gets no `details`. Creates without a subject key, and on a subject whose lineage released the key or was withdrawn, are not refused (§A5.6).
- [ ] P22 A create with `allow_competing: true` by a caller with `write` and `read` succeeds on an occupied subject and forms or extends a conflict; the caller gains no `resolve`. Without `read` it fails `access_denied`, writes nothing and discloses nothing about the current heads, on a free subject as well as an occupied one (§A5.7).
- [ ] P23 **Independent creates racing.** N ≥ 2 concurrent ordinary creates on one free subject, each from a different principal, or from one principal without a key or with different keys: exactly one version is persisted, the other N−1 fail `subject_exists`, and no conflict forms. Tested on every store and deployment shape the implementation claims, including several server instances where supported (§A5.6, MAK-0004 §A8.5).
- [ ] P24 **Retries of one request.** N ≥ 2 creates with the same principal, `idempotency_key` and identical parameters, sent concurrently or one after another within 7 days: exactly one version is persisted and every call returns it with the same `artifact_id`. None fails `subject_exists`, and the result carries no replay marker (§A8.8).
- [ ] P25 **Race or retry: boundary cases.** (a) The same `idempotency_key` from two different principals is two independent creates (P23 outcome). (b) The same principal and key with different parameters persist at most one version; the other request fails `idempotency_key_reused`. (c) A create repeated *without* a key after a lost response is an independent create and fails `subject_exists` (with the identifier for a reader). (d) The same request with its tags in a different order is a replay (§A8.8).
- [ ] P26 A replay returns the original version as currently stored, also after it was superseded, and writes nothing. A create with a key bound more than 7 days earlier is a new request and goes through the occupancy check. A replay never returns a version created before the upgrade (§A8.8).
- [ ] P27 **Subject-key case.** Keys that differ only in letter case name one subject: a create with `Release-Plan` on a subject occupied by `release-plan` fails `subject_exists`. A new version stores the lowercased key; a version stored before v0.4 with uppercase letters is never rewritten and is compared, occupied and looked up in lowercase form. Lowercasing is not case folding ("ß" stays "ß"). Titles, content and tags keep their case (§A5.2).
- [ ] P28 **Interrupted supersession.** A supersession interrupted after its commit point is completed (by retry or recovery) with the successor identifier fixed in its intent; while pending, the lineage occupies its subject, is not reported `zero_active`, and another supersession or release of the same head fails `stale_head` without overwriting. One interrupted before the commit point leaves the lineage unchanged. A timer never frees the subject (§A4.5, §A5.6, §A7).
- [ ] P29 **Uncertain storage outcome.** When a storage write of a supersession reports a failure after it may have taken effect, the implementation decides from the persisted operation identity: its own write → success with no second write; another operation's write → `stale_head`; unverifiable → `operation_pending` (`outcome_unverified`). Matching actor or content alone is never treated as proof (§A4.5).
- [ ] P30 **Committed but incomplete.** A committed create or supersession that cannot complete within the request fails `operation_pending` (`recovery_blocked`), never `internal_error`, and later completes with the same identifier; a create retried with the same `idempotency_key` returns that identifier. While the original is pending, the same key with different parameters fails `idempotency_key_reused` at once (§A8.4, §A8.8).
- [ ] P31 **Retry comparison.** With the same principal and `idempotency_key`, omitted, `null` and `""` rationale are the same request, and omitted, `null` and `[]` tags are the same request; a non-empty rationale where the original had none fails `idempotency_key_reused`. The stored values are unchanged (§A8.8).


### MAK-0004 Part A: subject conflicts

- [ ] C1 Same-lineage update supersedes; no conflict (§A3.6).
- [ ] C2 Different subjects (type or key) coexist; shared tags never conflict (§A2, §A3.3).
- [ ] C3 Two lineages with one subject (e.g. RED vs YELLOW, the second created as a competing record) form a conflict; neither is returned as current; no newest-wins (§A3.1, §A6.1).
- [ ] C4 A third competing contributor extends the same conflict (same `conflict_id`) (§A3.6, §A4.1).
- [ ] C5 Identical content still conflicts and reports `identical_content: true` (§A3.4).
- [ ] C6 Filters never hide one side of a conflict (§A6.2).
- [ ] C7 select_winner, merge and separate_subjects each produce the effects of §A7.3–§A7.5 and a complete record (§A7.6).
- [ ] C8 separate_subjects without an assignment for every candidate, or with colliding keys, is rejected (§A7.5).
- [ ] C9 A principal without `resolve` (or without `read`) is denied and nothing changes (§A7.1).
- [ ] C10 Stale candidate set → `conflict_changed`; second resolution of a generation → `conflict_not_open`; identical retry with the same idempotency key returns the same record (§A8).
- [ ] C11 Concurrent resolutions of one conflict: exactly one completes (§A8.4).
- [ ] C12 A new competing contribution after resolution creates a new conflict with a new `conflict_id` (§A7.7).
- [ ] C13 Releasing a candidate's key during an open conflict fails `subject_in_conflict` (§A3.7).
- [ ] C14 History preserves every original version and every resolution record (§A7.6).
- [ ] C15 A second client (different principal and/or transport) retrieves the same conflicted or resolved state (§A3.2).
- [ ] C16 A resolution reserves every candidate before any effect; a write to a reserved candidate fails `conflict_changed`; a resolution that can't reserve aborts with no effect and the conflict stays open with the same id (§A8.2, §A8.3).
- [ ] C17 Crashing after any single write of any resolution never shows the subject (or a separation target) as resolved while pending; recovery yields the uninterrupted result (§A8.2).
- [ ] C18 `conflict_id` equals `"cfl_" + sha256(org\nproject\ntype\nkey\ngeneration)[:32]`; two implementations derive the same id for the same subject and generation (§A4.1).
- [ ] C19 Readers treat a `resolving` conflict as conflicted; no candidate is returned as current while a resolution is pending (§A4.2).
- [ ] C20 Conflict details carry every required candidate field, including `provenance` (null only for legacy), ordered by `artifact_id` (§A5).
- [ ] C21 `mak4i_get_current` with a conflicted subject carries the explicit `instruction` not to choose a side (§A6.3).
- [ ] C22 Unreadable candidates are counted in `hidden_candidate_count` and never disclosed (§A6.4).
- [ ] C23 `write` is neither required nor sufficient to resolve; `resolve` + `read` is (§A7.1).
- [ ] C24 A merge result carries `merged_from` and `resolution_id`; merged originals are superseded by it (§A7.4).
- [ ] C25 Unknown conflict id → `not_found`; a conflict already resolved → `conflict_not_open` (§A8.1).
- [ ] C26 The same idempotency key with *different* parameters is rejected, never treated as a retry (§A8.4).
- [ ] C27 Resolution start, completion, abort and rejection are audited with actor and correlation id (§A9).
- [ ] C28 **Create vs. key assignment.** A create racing with a separate_subjects resolution that assigns the same free key: exactly one claim wins, in either order. Create first → the resolution fails `subject_collision`; resolution first → the create fails `subject_exists`. The losing write persists nothing (no version, head change or live reservation) and the subject has one head; a losing resolution leaves only an `aborted` record with no effects (§A8.5).
- [ ] C29 **Create vs. release.** A create racing with a supersession that releases the occupied key (MAK-0005 §A5.4): the outcome follows the order, and the test covers both. Release first → both writes succeed and the created version is the one head. Create first → the create fails `subject_exists` and persists nothing, the release succeeds, and the key is left free. No order leaves two heads (§A8.5).
- [ ] C30 Merge and separate_subjects versions get server-assigned identifiers fixed in the pending resolution record and reported as `successor_artifact_id` and in `resulting_heads`; `select_winner` writes no version (§A7.3–§A7.5, §A8.2).
- [ ] C31 **Create vs. pending key assignment.** A create naming a key that a pending separate_subjects resolution is assigning writes nothing and never discloses the planned successor identifier. After the implementation drives the resolution: completed → `subject_exists` (identifiers only to a reader); aborted → the create is evaluated as on a free key; still pending → `operation_pending` (`reservation_pending`) (§A8.5, MAK-0005 §A5.6).
- [ ] C32 A resolution whose recovery cannot complete stays `pending`, is visible to operators, and requests that meet it fail `operation_pending` (`recovery_blocked`); no timer aborts it after reservation (§A8.2).


### MAK-0006: identity and access control

- [ ] I1 Agent principals require a valid, organization-unique, immutable `agent_id`; humans/services have none (§3).
- [ ] I2 Two agent principals with separate grants write records attributed to their own `principal_id` and `agent_id` (§7).
- [ ] I3 Identity fields in request arguments never change authorization or recorded authorship; a mismatching explicit claim fails `identity_mismatch` (§3.6, §3.7).
- [ ] I4 OAuth client names and MCP `clientInfo` are recorded only as unverified client metadata (§3.8, §7.3).
- [ ] I5 Effective permissions = live grant ∩ ceiling; scopes never widen (§5.3).
- [ ] I6 Revocation policy table holds per request: revoked credential, revoked authorization, deactivated principal, suspended org, removed grant, archived project (§6.3).
- [ ] I7 Denials do not reveal project existence (§5.5).
- [ ] I8 Owners cannot administer other organizations; members cannot administer anything (§8.2, §8.3).
- [ ] I9 Every administrative action yields an attributable event without secrets (§8.5).
- [ ] I10 Secrets are shown once and never appear in list/show output or logs (§6.1).
- [ ] I11 Organizations have a stable id and status; suspension blocks every principal and project without altering records (§1).
- [ ] I12 When both are emitted, `type` equals `principal_type` (§2.2).
- [ ] I13 The last active owner can't be deactivated; reactivation doesn't restore OAuth authorizations revoked by deactivation (§2.3).
- [ ] I14 Renaming a principal changes neither ids nor recorded provenance (§2.4, §7.4).
- [ ] I15 `bot_id`, if accepted, is an input-only alias of `agent_id` (§3.1).
- [ ] I16 A deactivated agent's `agent_id` is never reassigned; agents are never created implicitly (§3.4, §3.5).
- [ ] I17 A stdio session re-checks authentication before each operation; a revoked credential fails with `access_denied` (§6.4).
- [ ] I18 Operator actions record `auth_method = operator` and the principal acted for, or `null` for instance-level bootstrap (§7.6).
- [ ] I19 No unauthenticated remote administration endpoint exists, including for bootstrap (§8.1).
- [ ] I20 No operation deletes principals, projects, grants, credentials or records (§8.4).
- [ ] I21 Owners can retrieve their organization's administrative events durably (§8.5).
- [ ] I22 Every refused write by an authenticated principal (grant, scope, identity, validation, concurrency, lifecycle) emits a security event with the §8.6 fields and no secrets; a 403 scope refusal is attributed to the principal (§8.6).
- [ ] I23 If an external identity adapter is provided, it maps a stable external subject, verifies assertions, and never alters grants as a side effect (§9).


### MAK-0006 §5.7: client-scoped access (Client policies profile)

- [ ] CP1 The client identity is derived only from the authentication: a credential's `credential_id`, or the OAuth client of the token's authorization. Changing `clientInfo`, `User-Agent` or the client name has no effect on access (§5.7.1).
- [ ] CP2 Policies name only credentials of the principal, clients pre-registered in the organization, or metadata-document URLs; naming a dynamically registered client is refused (§5.7.1, §5.7.2).
- [ ] CP3 At most one policy per (principal, project, client); policies validate against `client-policy.schema.json` (§5.7.2).
- [ ] CP4 Same principal and project, two OAuth clients: a read-only policy denies writes through one client; a read+write policy allows writes through the other (§5.7.4).
- [ ] CP5 A policy never widens: a policy listing `write` gives no write without a grant that includes `write` (§5.7.2, §5.3).
- [ ] CP6 Mode `off` with no policies behaves exactly as without the profile; mode `on` denies a client without a policy (§5.7.3).
- [ ] CP7 Creating, narrowing or removing a policy, and switching the mode, take effect on the next request of an existing session and token (§5.7.5).
- [ ] CP8 A refresh token presented with another client's `client_id` fails with `invalid_grant` and revokes the authorization (MAK-0008 §6.5).
- [ ] CP9 A client-ceiling denial is `access_denied` with `reason: client_not_permitted` and names no other client. A principal without a grant gets the unchanged §5.5 denial (§5.7.6).
- [ ] CP10 `mak4i_list_projects` lists only projects with non-empty effective permissions for the requesting client, with those permissions. `mak4i_whoami.client` reports the verified client identity (MAK-0008 §10.1, §10.5).
- [ ] CP11 Only owners of the organization manage policies and modes. Each change is an administrative event (`client_policy.set`, `client_policy.remove`, `project.client_restrictions`). Refused writes carry the reason in the security event (§5.7.7).
- [ ] CP12 Provenance of writes records the verified `credential_id` or `oauth_client_id` (§5.7.8).

### MAK-0008: MCP binding and authorization

- [ ] M1 Unauthenticated MCP request → 401 with `resource_metadata` and `scope` challenge (§4.2).
- [ ] M2 Protected-resource and authorization-server metadata served unauthenticated, with URLs correct behind the configured path prefix (§3, §4).
- [ ] M3 Authorization code + PKCE S256 succeeds; wrong verifier, missing challenge, `plain` method fail (§5.1, §6.3).
- [ ] M4 Unregistered or mismatched redirect URI → error page, no redirect; loopback port rule honored (§5.2).
- [ ] M5 Code reuse fails and revokes the authorization (§6.2).
- [ ] M6 Wrong `resource` at authorize or token → `invalid_target`; token for another resource rejected at the MCP endpoint (§5.1, §6.6).
- [ ] M7 Expired or revoked access token → 401 `invalid_token`; no fallback identity (§2.2, §6.6).
- [ ] M8 Refresh rotates; replaying a rotated refresh token fails and revokes the authorization (§6.5).
- [ ] M9 Sign-in codes are single use, expire, are rate-limited and are never accepted as bearer tokens (§5.3, §11.1).
- [ ] M10 Consent page shows principal, client (unverified label), redirect host and scopes; CSRF enforced (§5.4, §5.5).
- [ ] M11 Principal credentials keep working; malformed / duplicate / query-string authorization rejected (§2).
- [ ] M12 Metadata advertises only enabled registration modes (§4.3, §8.1); CIMD fetch refuses non-public addresses (§8.3).
- [ ] M13 OAuth state survives a restart (§6.8).
- [ ] M14 No secret appears in logs or error messages (§11.2).
- [ ] M15 Tool errors carry `error.code` from §9; tool results validate against `mcp-tools.schema.json`.
- [ ] M16 Interoperability: at least two independent OAuth-capable MCP clients complete discovery, authorization, tool calls, refresh and revocation against a reachable HTTPS deployment (client versions recorded).
- [ ] M17 Discovery defaults: withdrawn/superseded versions are never current; `mak4i_search` defaults to active; history includes every version (§10.6).
- [ ] M18 Plain HTTP is accepted only on loopback; remote deployments require HTTPS (§1.2, §3).
- [ ] M19 An MCP session is bound to its authenticating principal; a request on it as another principal fails without effect (§1.3).
- [ ] M20 Health and readiness endpoints reveal no record, identity or configuration data (§1.4).
- [ ] M21 Foreign tokens (ID tokens, other issuers) are rejected and never forwarded (§2.4).
- [ ] M22 Advertised URLs come from configuration; forwarded headers are honored only from configured trusted proxies (§3.3, §3.4).
- [ ] M23 Sign-in codes are issued only by local tooling, carry ≥128 bits, and are stored hashed; no password or credential-for-token exchange exists (§5.3.1, §5.3.2).
- [ ] M24 The browser session lasts at most 15 minutes; an agent may be the resource owner through a sign-in code issued for it (§5.3.3, §5.3.4).
- [ ] M25 Remembered consent applies only to owner-pre-registered clients and the same principal and scopes (§5.4.2).
- [ ] M26 Pages set HttpOnly/SameSite/Secure cookies, `Cache-Control: no-store` and `frame-ancestors 'none'` (§5.5).
- [ ] M27 The authorization response carries `iss` (§5.6).
- [ ] M28 Codes and tokens carry ≥128 bits and are stored hashed; access-token lifetime defaults to 1 h (max 24 h) (§6.1, §6.4).
- [ ] M29 Authorizations end after the idle (7 d) or absolute (30 d) lifetime; refresh may narrow but never widen scope and re-checks the principal (§6.5).
- [ ] M30 Revocation accepts access and refresh tokens and answers 200 for unknown tokens (§6.7).
- [ ] M31 An authorization request without `scope` grants `mak4i:read mak4i:write`; credentials have no scope ceiling (§7.2, §7.4).
- [ ] M32 Pre-registered clients are bound to one organization; CIMD fetches honor timeout, size, no-redirect and cache limits; DCR, if enabled, registers public clients only (§8.2–§8.4).
- [ ] M33 Owners can list and disable clients and revoke one authorization, a principal's or a client's authorizations, each audited (§8.5).
- [ ] M34 Tool errors carry a text block with the message; denials never reveal existence; `correlation_id` links to the server event (§9.2–§9.4).
- [ ] M35 Unknown tool arguments → `validation_error`; differing identity claims → `identity_mismatch` (§10.2).
- [ ] M36 The implementation documents its tool ↔ CLI mapping; no implementation-specific tool uses the `mak4i_` prefix (§10.3, §10.4).
- [ ] M37 `mak4i_whoami` always carries `scopes` (null for credentials) and `protocol` (§10.5).
- [ ] M38 Token, revocation and registration endpoints are rate-limited (§11.1); signing keys, if any, are persisted outside configuration and rotatable (§11.3).
- [ ] M39 The configuration contract is validated at startup and the implementation refuses to start when it is invalid (§12).
- [ ] M40 `mak4i_search` with `text` or `subject_key` returns current, authorized records as summaries ranked and tie-broken per §10.5b, at most 20 by default and 100 at most; candidates of an open or resolving conflict carry `conflict_id`; unreadable candidates are not returned. A search with only type, tag and status filters returns the v0.3 result unchanged (§10.5b, §10.6).

### MAK-0008 §14: change feed and MCP resources (Change feed profile)

- [ ] F1 Every committed create, supersession, withdrawal, completed resolution and project archive produces exactly one change event of the matching `kind`; refused, failed or aborted operations produce none (§14.2).
- [ ] F2 Events validate against `change-event.schema.json`, carry identifiers and the actor from authenticated provenance, and never carry record content, titles, rationale or reasons (§14.2).
- [ ] F3 The event of a record created or superseded as a candidate of an open or resolving conflict carries that `conflict_id` (§14.2).
- [ ] F4 `sequence` strictly increases in commit order within a project; a reader is never given an event above the watermark, so paging by cursor never skips a later-committing lower sequence (§14.3).
- [ ] F5 A process stopped between committing a change and recording its event is reconciled at start-up: the committed change gets its event; an uncommitted one never does (§14.3).
- [ ] F6 Events are retained at least 7 days, and the retention period is documented (§14.3).
- [ ] F7 `mak4i_changes` requires `read`; pages by `after` / `next` / `more`; without `after` returns no events and `next` = `watermark`; `after` below the floor fails `cursor_expired`, and above the watermark fails `validation_error` (§14.4).
- [ ] F8 Every `mak4i_get_current` result carries `change_sequence` taken before the result was computed; reading current knowledge and then following `mak4i_changes(after=change_sequence)` misses no change (§14.4a).
- [ ] F9 Resource URIs use immutable identifiers; `resources/list` lists the `current` resource of each readable project; the other forms are offered as templates; reads are authorized like tool calls, and unreadable or missing resources are refused indistinguishably (§14.5).
- [ ] F10 Subscriptions work through `resources/subscribe` (2025-11-25) and `subscriptions/listen` (2026-07-28); subscribing to an unreadable URI is refused (§14.6).
- [ ] F11 After a commit, subscribed sessions receive `notifications/resources/updated` carrying only the URI, for the project's `current` resource and the affected record or conflict resources they subscribed to (§14.6).
- [ ] F12 Authorization is re-checked at delivery: a session whose principal was deactivated, whose credential or authorization was revoked, or whose `read` grant was removed receives no further notifications for that project (§14.6).
- [ ] F13 A session receives `notifications/resources/list_changed` when the set of projects its principal can read changes (§14.6, SHOULD).
- [ ] F14 Feeds and subscriptions never cross organizations or projects; `mak4i_changes` and subscriptions are rate-limited (§14.8).

### MAK-0010: portable export and import (Migration profile)

Proposed for protocol v0.4 (owner decision OD-17 of 2026-12-15); not
approved until the owner accepts MAK-0010 revision 0.3, which applies
every owner decision (OD-1–OD-24, I-1–I-6). Criteria
involving MAK-0009 features apply only to architecture-defined data and
are not required.

**Export**
- [ ] EX1 An export contains every version of every lineage in every state, equal in every stored field value to what `mak4i_history` returns, an omitted optional field counting as `null` (§3.4.1, MAK-0005 §A2).
- [ ] EX2 Two exports of an unchanged scope produce identical entries other than `manifest.json` (§3.2.4).
- [ ] EX3 No package contains a credential secret or hash, token, code, client secret, private key or password; a seeded instance with known secrets is exported and searched for each secret value and hash (§3.8.1).
- [ ] EX4 Pending supersessions and resolutions in the scope are completed after the drain and before the snapshot, or the export fails `settle_failed`; no package contains a pending resolution record (§3.4.7).
- [ ] EX5 Writes concurrent with an export are either wholly in or wholly out of the package (§3.4.6).
- [ ] EX6 Only an active human owner of the source organization can run an export precheck, an export, a source retirement, a source cancellation or a reinstatement. Members (any permission), agent principals (any role, including `owner`), owners of other organizations and the instance operator, including through local tooling with storage access, are refused with `access_denied` through every interface; each attempt yields an admin event (§3.1.2, §3.21.2, OD-12, I-3).
- [ ] EX7 A project package contains no identifier or data of another organization, and no data of the organization's other projects beyond principals, grants and audit events that name it (§3.15.1).
- [ ] EX8 The freeze scope equals the migration scope: a project export refuses writes to that project only; an organization export refuses writes to all its projects and to its shared control plane (principals, grants, client policies, OAuth clients, projects). Authorized reads, authentication and security changes continue, other organizations accept writes, and refused writes fail `operation_pending` with reason `scope_fenced`, without effect (§3.14.2, §3.14.4, OD-6).
- [ ] EX9 After the freeze is set, no new write in the scope starts; writes accepted before it finish before capture; a drain that exceeds its timeout fails the export with `drain_timeout` and releases the freeze (§3.14.3, OD-6).
- [ ] EX10 A crash in any export state before finalization leaves no freeze after recovery; recovery never releases a freeze whose export is still running, and never releases a hold; freeze set, release, expiry and recovery are audited (§3.14.5).
- [ ] EX11 An export without a succeeded export precheck of the same actor, scope and purpose, or with one older than the documented maximum (at most 24 hours), fails `precheck_required`; a precheck changes no data; execution repeats the precheck before setting the freeze (§3.1.4, OD-7).
- [ ] EX12 Every package contains `audit/admin-events.jsonl`, also when empty, with every eligible administrative event committed before the capture point, unchanged except for omitted `detail`; eligible events naming another organization or (project packages) another project or an absent principal or client are withheld and counted by reason; no included event carries a secret, hash, network or device attribute or external-identity subject (§3.10, OD-11, I-2).
- [ ] EX13 By default no package is written unencrypted to shared or remote storage; keys are never stored with a package; temporary files are removed after completion, failure and recovery (§3.8.4, OD-10).
- [ ] EX14 The manifest records the purpose. A `copy` export releases its freeze at finalization. A `transfer` export turns it into a hold in the same atomic step: frozen writes stay refused with `scope_fenced`, authorized reads continue, and the hold never expires (§3.14.3, §3.20.1–§3.20.2, OD-21).
- [ ] EX15 Grant revocation, role demotion, principal deactivation (human and agent), and credential, token, OAuth authorization and OAuth client revocation succeed immediately during drain, capture and hold. Tested with a deactivation during drain (included in the snapshot), one after the capture point (export fails `snapshot_invalidated`, or a held transfer becomes `invalidated` and retirement is refused), and a credential revocation after the capture point (no invalidation). Every security change stays in effect after the export fails or the transfer is cancelled (§3.14.2, §3.20.5, OD-24).
- [ ] EX16 Every write path (tools, administrative tooling, background recovery, settlement and reconciliation) is refused while the freeze is in effect. When a lease expires during capture, another node recovers the freeze and a write succeeds, the original export cannot finalize, hand over or hold: it fails `freeze_expired`, and its output is discarded (§3.14.5, Codex R1/R2).
- [ ] EX17 The exporting owner's authority is checked again at hand-over. If the owner is demoted or deactivated after capture, the package is discarded, the export fails `access_denied`, and a transfer's hold is cancelled (§3.14.3).
- [ ] EX18 A project package includes the project's events and the project-relevant organization events (with `detail` omitted), and excludes, without counting, unrelated organization events and instance-level events. Adding activity of another organization, of the instance, or of an unrelated project or principal of the same organization leaves the audit entry and `manifest.audit` byte-identical (§3.10, I-6, Codex R3).
- [ ] EX19 A source is retired only from `held`, with verified readiness of the target (receipt or same-instance import record) and equal knowledge digests. After retirement no interface (tools, search, history, conflicts, change feed, resources, context packages, caches) serves its data or accepts writes. Only principals that held access receive reason `scope_retired`. Administrative audit access is audited, and a retired scope cannot be exported (§3.20.4, §3.20.8, OD-21).
- [ ] EX20 A source owner can cancel a held or invalidated transfer, which releases the hold; a retired source cannot be cancelled. Reinstatement succeeds only with a verified `target_cancelled` or `target_retired` receipt bound to the destination instance, `import_id` and `target_ready` receipt the source retired against (IM37); a `target_retired` receipt additionally needs digests equal to the source's, `unmapped_security_changes` 0 and every listed security change applied to the source in the same atomic step (IM39). A changed target, or one with unmapped security changes, is refused with `reconciliation_required`. Acknowledgement alone never reinstates a source (§3.20.6–§3.20.7, OD-21).
- [ ] EX21 A suspended organization cannot be exported without an export exception. The operator can grant and revoke one but cannot export. While it is in effect, owners can only run the export operations, with no other access restored and no agent access. A legal or security restriction prevents it. Expiry or revocation at precheck, execution, hand-over or retirement fails `access_denied`, discards the package and cancels a held transfer. Each step is audited (§3.22, OD-23).
- [ ] EX22 A precheck is refused with `precheck_required` after the actor's deactivation or demotion, a suspension, a freeze or hold, or an in-scope security change, even within its maximum age; the operator can shorten the maximum age (§3.1.4, I-4).

**Import**
- [ ] IM1 A `preserve` import of a project package reproduces, through the tools, the same current records, conflicts (same `conflict_id`), history and resolution records as the source (§3.6).
- [ ] IM2 A `rehome` import keeps every `artifact_id` and lineage reference (and, for a transfer, every `resolution_id`), rewrites only `organization_id`, `project` and resolution `conflict_id` (and, for a copy, resolution identifiers, IM29), and records every original value in the import record (§3.6.4, OD-4, OD-5).
- [ ] IM3 After an import, no principal has any effective permission on the target until an owner creates a grant; imported restriction mode `on` is preserved (§3.7.2, §3.7.5).
- [ ] IM4 Imported provenance is unchanged; no imported version is attributed to the importer (§3.6.5).
- [ ] IM5 A modified entry, a missing or extra entry, or an altered manifest fails `integrity_failed` before anything is written, whatever the package's authenticity (§3.9).
- [ ] IM6 An invalid signature fails the precheck. Under `verified_or_origin_verified`, an unsigned or untrusted package is refused with `origin_not_verified` unless the supplied expected digest equals the package digest, and with `authenticity_not_accepted` unless the actor accepts it; both are recorded. Under `verified_only` it is refused. An organization policy can be stricter than the instance policy, never weaker (§3.9.4–§3.9.6, OD-9).
- [ ] IM7 Path traversal, absolute paths, duplicate names, symbolic links and limit breaches fail before extraction writes anything (§3.2).
- [ ] IM8 Each fixture under `fixtures/export-import/` yields the documented outcome and finding codes.
- [ ] IM9 A dry-run changes no data and writes nothing but its audit event; its plan equals the plan of the import that executes it (§3.11.3).
- [ ] IM10 A crash at any point of an import leaves either no visible change or the completed import (§3.11.4).
- [ ] IM11 Open conflicts in the source are open in the target; integrity errors are reproduced and reported, never repaired (§3.4.4, §3.6.6).
- [ ] IM12 An unknown required feature, an unknown format MAJOR, or a package from a later protocol release is refused (`unsupported_feature`, `unsupported_format_version`, `unsupported_protocol_release`); an unknown optional feature is skipped whole and reported (§3.13, OD-13).
- [ ] IM13 Records stored under protocol v0.3, with legacy identifiers and pre-v0.4 subject keys, are imported into a v0.4 target unchanged and keep working as references; a v0.4 package imports into a v0.4 target with an equal knowledge digest (§3.13.4, OD-19).
- [ ] IM14 An owner whose precheck meets an organization, project or resolution identifier of another organization receives `identity_unavailable`, identical whether the identifier exists, is reserved by a pending import, or was archived or retired; only the operator receives `identity_collision` (§3.15.2, OD-7).
- [ ] IM15 Before an import completes, no tool, resource, list or feed reveals the target (§3.15.5).
- [ ] IM16 After import, no source credential or token authenticates at the target; credential-kind client policies are never applied unchanged; no OAuth client is registered and no access is granted automatically (§3.16, OD-8).
- [ ] IM17 The knowledge digest recomputed by the importer equals the manifest value, and is equal for `preserve` and `rehome` imports of one package, and for a copy after original resolution identifiers are restored (§3.18, OD-16).
- [ ] IM18 A completed copy import is rolled back by archiving its projects, never purging; the number of post-import changes is reported and, when not zero, confirmation is required; the rollback is audited with actor, reason, scope, time and outcome; the import record becomes `rolled_back` (§3.17.3, OD-15).
- [ ] IM19 An import that names no succeeded dry-run of the same actor, package digest, target organization, purpose, identity mode, mapping inputs, origin evidence and acceptance, or one older than the documented maximum, fails `precheck_required`; execution repeats phases 1–7 before the commit point (§3.1.4, §3.11.3, OD-7).
- [ ] IM20 Records, version histories, resolution records, access configuration, audit history and knowledge digest are validated before the import becomes visible; any failure leaves nothing visible, ends the import `failed` with `post_import_validation_failed`, and is audited (§3.18.4, OD-16).
- [ ] IM21 A `preserve` import whose project or organization identifier exists in the target instance fails its precheck and writes nothing; no import writes into an existing project or organization data (§3.6.2, OD-2).
- [ ] IM22 For a `transfer`, a package `resolution_id` that exists in the target implementation, other than the expected one of a same-instance transfer, is detected by the dry-run and fails the precheck under §3.15.2. For a `copy`, package identifiers are never checked for collision; only generated identifiers are (IM40) (§3.6.7, OD-14, OD-22).
- [ ] IM23 The audit history is stored as a read-only archive apart from the target's events, is never replayed, and is retrievable by target owners (§3.10.5, OD-11).
- [ ] IM24 With `server-change-feed`: an import emits no change event for restored versions; a `preserve` import starts the project's feed at the manifest's `change_sequence` *n*: a cursor below *n* receives `cursor_expired`, cursor *n* receives no events, and after the first new change cursor *n* receives exactly that change (§3.11.7, OD-11).
- [ ] IM25 Removal of staged data after a failed, abandoned or cancelled import deletes only items tagged with that import's `import_id` (§3.11.4, §3.17.3, OD-15).
- [ ] IM26 A transfer package imported as a copy, or a copy package imported as a transfer, fails `package_invalid` (§3.20.1).
- [ ] IM27 A validated transfer import waits in `awaiting_cutover`, invisible and inaccessible. Across instances it is activated only with a verified `source_retired` receipt for its package digest, naming this instance, this `import_id` and the exact `target_ready` receipt this import issued (IM37). Within one instance, retirement, resolution ownership transfer and activation are one atomic step (§3.20.3–§3.20.4, OD-21).
- [ ] IM28 A receipt with the wrong kind, transfer, package digest, export, instance identifier, `import_id`, referenced receipt, scope or digests, a `receipt_id` reused with different bytes, an unsigned receipt without an independently obtained digest, or an unsigned receipt under `verified_only`, fails `receipt_invalid` and is audited (§3.20.9). Every binding field (issuer instance, transfer, export, package digest, `import_id`, referenced receipt, source and target scopes) and the exact project tuples (source and target project, knowledge digest; none missing, none duplicated) are compared with the receiver's own record; a single differing field leaves the receiver's state unchanged.
- [ ] IM29 A copy import assigns a new `res_` UUID v4 to every resolution record and remaps every version's `resolution_id` consistently. The mapping is in the import record; timestamps and provenance are unchanged; and the digest, after restoring the original identifiers, equals the manifest's. Tested with `select_winner`, `merge` and `separate_subjects` records and with aborted records (§3.6.7, §3.18.2, OD-22, Codex R6).
- [ ] IM30 A transfer import keeps every `resolution_id`. Within one instance it moves ownership without duplicating a record, audits each move, leaves ownership unchanged on cancellation, and returns it on reinstatement (§3.6.7, OD-22).
- [ ] IM31 With a crash injected at every step, no state shows the target as visible but not completed, or the reverse; staged data cannot be read through any interface, including lookup by identifier (§3.11.4, Codex R5).
- [ ] IM32 Of two concurrent recoverers of a pending import, only the current lease generation writes. A crash during cleanup resumes it without widening it. Only a request naming the `import_id` continues an import; any other request is a new import (§3.11.4, §3.11.6, Codex R5/R6).
- [ ] IM33 A second transfer import of an already pending, awaiting or activated transfer package fails `already_imported`; a duplicate copy requires `allow_duplicate_import` (§3.11.6).
- [ ] IM34 Origin verification fails `origin_not_verified` if the statement does not name the owner in `exported_by`, or if the digest came with the package. A package changed after its dry-run fails `precheck_required`. A trust anchor removed, or a policy tightened, after the dry-run fails the import with `authenticity_not_accepted` (§3.9.6–§3.9.6a, Codex R4).
- [ ] IM35 For each vector in `fixtures/export-import/digest-vectors.json`, the knowledge digest computed from the implementation's own stored and returned values equals the expected digest (§3.18.2, Codex R7).
- [ ] IM36 Only an active human owner of the destination organization imports a project package, and only a human instance operator imports an organization package. Agents (any role) and members are refused. The source rules of §3.1.2 never grant or deny destination import authority (§3.1.3, I-5).
- [ ] IM37 Receipt binding (§3.20.4, §3.20.6, §3.20.7, §3.20.9). Every receipt carries a unique `receipt_id`, both instance identifiers and the `import_id` of one attempt; every receipt after `target_ready` names that exact `target_ready` receipt, and `target_retired` names the `source_retired` receipt that activated it. Tested: (a) attempt A staged and cancelled, attempt B staged, source retired against B: A's `target_cancelled` is refused for reinstatement and B activates; (b) two destinations stage one package with equal preserved scope identifiers and digests: only the destination the source retired against activates, and the other's `source_retired`/`target_cancelled` use is refused; (c) a receipt not authenticated for the instance it names is refused. Schema examples: `migration-receipt/invalid-source-retired-without-target-or-import.json`, `…-without-ready-receipt.json`, `invalid-target-without-instance.json`.
- [ ] IM38 Single use and lost responses (§3.20.9). Accepting a receipt is persisted atomically with its effect. Presenting the same receipt again returns the recorded response byte for byte (for a retirement, the identical `source_retired` receipt) without a second effect; a different receipt with a used `receipt_id` fails `receipt_invalid`. Activation and target cancellation of one attempt are serialized; the first to commit is terminal, durable across restart, and the other is refused with `operation_pending`.
- [ ] IM39 Reinstatement evidence (§3.20.7). Equal knowledge digests alone never reinstate. A `target_retired` receipt lists every target security change with its unambiguous source scope (`grant_revoke` needs principal and project; `grant_narrow` principal, project and permissions; `client_policy_narrow` source principal, project, typed `oauth_client` identity and remaining permissions; `restriction_mode_on` project; `deactivate`/`role_demote` principal). Tested: equal digests with altered access and all changes mapped → reinstated with the restrictions applied; an unmapped change, a change naming a project outside the transfer, or a principal without a source mapping → `reconciliation_required`; `grant_revoke` without `source_project_id` → `receipt_invalid` (example `invalid-grant-revoke-without-project.json`). Restrictions are applied as intersections with the source's current grant or client ceiling and never broaden; with two principals sharing one OAuth client, narrowing one leaves the other's policy unchanged; a change to a client with no unambiguous source mapping → `reconciliation_required` with the source still retired and unchanged; a `credential` client policy is not representable (counted as unmapped). Examples `invalid-client-policy-narrow-without-principal.json`, `…-without-client-kind.json`, `…-credential-client.json`, `…-untyped-client-id.json`.
- [ ] IM40 Copy collisions (§3.6.7). A copy checks only its generated destination resolution identifiers; originals appear only as `resolution_id_map` keys. A same-instance copy whose original resolution identifiers all still exist succeeds; a generated identifier already in use fails the precheck under §3.15.2: an owner sees `identity_unavailable` unless the existing record is in the owner's own organization; the operator sees `identity_collision` with the identifier and organization. `export_fixtures.py check` covers IM37–IM40 as `receipts:` scenarios; a conforming implementation repeats them against its own stores.
- [ ] IM41 CLI output (§3.21.3). Every command writes the schema and `operation`/`command` value its row names: export and import reports for export, import and cutover operations; `migration-admin-output` for queries (`export_freezes`, `audit_read`, `import_status`) and administrative operations (`exception_grant`, `exception_revoke`, `import_map`, `import_apply_access`, `import_rollback`). A report or output is written only when every required field is known truthfully, with `outcome: failed` and an `error` finding on failure; every earlier failure, even after authentication (malformed package: `validation_error`/`container_invalid`; unknown or inaccessible identifier: `not_found` with an identical body; access denied before report metadata exists), writes `error.schema.json` JSON with no placeholder values; the exit status is non-zero. No output contains a secret or record content. `export_fixtures.py check` verifies that every row names an existing schema value and the `error` early-failure path, every value is produced by some command, the early-failure examples conform, unknown and inaccessible responses are identical, and a dry-run report without package metadata is rejected.

### MAK-0008 §13: clients and SDKs (Client/SDK profile)

- [ ] K1 Connects over Streamable HTTP; refuses plain HTTP to a non-loopback host (§13.1).
- [ ] K2 Sends tokens only in the Authorization header, to the resource origin; never logs or prints them (§13.2).
- [ ] K3 Completes OAuth discovery from a 401 challenge, including a path-prefixed deployment (§13.3a).
- [ ] K4 Uses authorization code + PKCE S256 with `resource`; rejects a response whose `iss` or `state` mismatches (§13.3b–d).
- [ ] K5 A loopback redirect with any port works against a registered loopback URI (§13.3e).
- [ ] K6 Refresh rotation: stores the new refresh token; on `invalid_grant`, re-authorizes and never replays (§13.4).
- [ ] K7 Unwraps list results; ignores unknown output fields, tested with an added `x_test_` field (§13.5).
- [ ] K8 Maps every §9 code to a typed error; an unknown code falls back to `retryable` (§13.6).
- [ ] K9 No automatic retry of non-retryable errors; `stale_head`/`conflict_changed` helpers re-read first (§13.6).
- [ ] K10 Never sends identity arguments or a create `artifact_id`; never constructs, derives, parses or orders by record identifiers; create and resolution retries reuse the idempotency key and parameters (§13.7).
- [ ] K11 Reports the server's protocol version and warns on mismatch (§13.8).
- [ ] K12 Every tool call's arguments validate against `mcp-tools.schema.json`, and every valid output example in `schemas/examples/mcp-tools/` parses into the client's models (§10.1).
- [ ] K13 On `subject_exists` the client supersedes the returned head or asks its user, and sets `allow_competing` only on an explicit request; it does not treat a search summary carrying `conflict_id` as settled (§13.9, §10.5b).
- [ ] K14 `operation_pending` is never handled as "nothing written": a create is retried only with the same `idempotency_key` and parameters, or the client re-reads first; no keyless create is sent for the same intent (§13.6).

### MAK-0001: artifact packaging metadata (Artifact profile)

- [ ] A1 The document validates against `artifact.schema.json` (MAK-0001 Validation Rules 1–6).
- [ ] A2 `id` is `name` or `org/name` with lowercase-hyphenated segments.
- [ ] A3 `version` is a semantic version (a package version, never a project-record revision).
- [ ] A4 Dates are valid ISO 8601 dates; `token_estimate`, if present, is a positive integer estimating the content size in tokens.

---

## Architecture-defined standards (no criteria at this revision)

[MAK-0009](standards/MAK-0009.md) (distributable artifacts, resources, resource groups, rules
and inheritance) is **architecture-defined**:
- no acceptance criteria are defined for it here;
- an implementation MUST NOT claim support for it;
- no implementation is assessed against it at this revision.

The project-record fields it reserves (`resource_id`, `rule`), and the
`govern` permission, are not required by any profile. Criteria will be
added in the milestone that binds and implements MAK-0009
([MAK-0009 §8.4](standards/MAK-0009.md#8-conformance-status-at-this-revision)). The validator check *status*
(`scripts/validate_protocol.py`) enforces this boundary.

## Drafts in progress (no criteria)

[MAK-0002](standards/MAK-0002.md), [MAK-0003](standards/MAK-0003.md) and [MAK-0007](standards/MAK-0007.md) are
**Drafts (In Progress)**:
- no acceptance criteria are defined for them;
- no profile depends on them;
- no implementation may claim conformance to them.

The validator check *status* enforces this.

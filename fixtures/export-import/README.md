# Export/import fixtures (MAK-0010)

Test packages for the [MAK-0010](../../standards/MAK-0010.md) export
package, proposed for protocol v0.4. Criterion IM8 of the
`server-migration` profile ([CONFORMANCE.md](../../CONFORMANCE.md)) requires
an importer to produce the documented outcome for each one.

- `valid/…` and `invalid/…` are packages in directory form; files ending
  in `.mak4i.zip` are packages in ZIP form. Both folders are generated;
  this README is not.
- Each package has a sibling `<name>.expected.json` with:
  - `outcome` and `errors`: the expected result and error code
    (MAK-0010 §3.12.3);
  - `warnings`: the expected warning codes (`null` means not checked);
  - `authenticity`: the expected §3.9.4 result;
  - `policy`: the signature policy in effect (§3.9.5);
  - `accept_unauthenticated`: whether the importing actor accepts an
    unsigned or untrusted package for this run;
  - `origin_digest`: the independently obtained package digest the actor
    supplies (§3.9.6). `"manifest"` means the correct one (SHA-256 of the
    package's `manifest.json`); `null` means none is supplied;
  - for a successful verification, the state recomputed in `preserve`
    mode: `open_conflicts`, `current_heads` (current records outside
    conflicts) and `integrity_errors`.
- For every package that passes, the verifier also re-homes the records
  and resolution records in memory and checks that the knowledge digest
  is unchanged (§3.18.2).
- `trust-anchors.json` holds the public key of the **test** signing key.
  The key is derived from a public seed in
  [`scripts/export_fixtures.py`](../../scripts/export_fixtures.py). It is
  not secret, and nothing may trust it outside tests.

All content is synthetic.

## What the packages cover

`valid/project-basic` holds:
- a lineage that starts with a legacy identifier (`decision-001`), has no
  provenance on its first version, and stores a pre-v0.4 subject key with
  uppercase letters;
- an open conflict: two lineages claim `decision/database-choice`;
- a resolved `select_winner` conflict, with one candidate withdrawn;
- a record without a subject key;
- two grants and three principals, one of them deactivated;
- an audit history of one project-scoped event (§3.10.1).

It is unsigned, and the actor supplies the correct digest and accepts it.

Every other package changes one thing:

| Package | Change | Expected outcome |
|---|---|---|
| `valid/project-signed` | Signed with the test key; policy `verified_only` | `verified` |
| `valid/organization-two-projects` | Organization scope; second project archived with restriction mode `on`; audit history with an organization-level event and an authentication event without `detail`; one instance-level event withheld and counted | Succeeds; `client-policies` required |
| `valid/declared-integrity-finding` | Dangling pointer declared in `integrity_findings` | Succeeds with `integrity_finding_reproduced` |
| `valid/project-legacy-v0.3` | Exported at protocol 0.3, legacy identifiers only (OD-19) | Succeeds |
| `valid/project-basic.mak4i.zip` | ZIP form of `project-basic` | Succeeds |
| `invalid/undeclared-broken-lineage` | The same dangling pointer, not declared | `package_invalid` |
| `invalid/tampered-entry` | Same-length edit in `records.jsonl` | `integrity_failed` |
| `invalid/unlisted-entry` | Extra file | `integrity_failed` |
| `invalid/signature-mismatch` | Signature over another manifest | `authenticity_failed` |
| `invalid/unsigned-not-accepted` | Unsigned; the actor did not accept it | `authenticity_not_accepted` |
| `invalid/unsigned-origin-not-verified` | Unsigned and accepted, but no independently obtained digest | `origin_not_verified` |
| `invalid/origin-digest-mismatch` | The supplied digest is wrong | `origin_not_verified` |
| `invalid/unsigned-verified-only-policy` | Origin verified and accepted, policy `verified_only` | `authenticity_not_accepted` |
| `invalid/protocol-release-newer` | `protocol.version: "0.9"` | `unsupported_protocol_release` |
| `invalid/missing-audit-history` | No `audit/admin-events.jsonl` | `package_invalid` |
| `invalid/audit-count-mismatch` | `manifest.audit.included` wrong | `package_invalid` |
| `invalid/audit-other-organization` | Audit event of another organization | `package_invalid` |
| `invalid/secret-vendor-field` | `x_acme_token_hash` on a principal | `secret_material_present` |
| `invalid/pending-resolution` | `pending` resolution record | `package_invalid` |
| `invalid/record-wrong-project` | Record of another project | `package_invalid` |
| `invalid/unknown-required-feature` | `required_features: ["mak0099-future"]` | `unsupported_feature` |
| `invalid/knowledge-digest-mismatch` | Intact entries, wrong `knowledge_sha256` | `knowledge_digest_mismatch` |
| `invalid/format-major-2` | `format_version: "2.0"` | `unsupported_format_version` |
| `invalid/zip-path-traversal.mak4i.zip` | ZIP entry `projects/p0001/../../escape.txt` | `container_invalid` |

Behaviour that needs a running implementation (freeze and drain, precheck
binding, post-import validation, rollback, disclosure, crash recovery) is
covered by the EX and IM criteria, not by these static packages.

## Commands

```bash
python scripts/export_fixtures.py build   # regenerate valid/ and invalid/ (deterministic)
python scripts/export_fixtures.py check   # verify every expected outcome
```

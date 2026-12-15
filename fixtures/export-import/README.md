# Export/import fixtures (MAK-0010, proposed)

Test packages for the proposed [MAK-0010](../../standards/MAK-0010.md)
export package. They are test data for a Draft (In Progress) proposal,
not an implemented contract.

- `valid/…` and `invalid/…` are packages in directory form; files ending
  in `.mak4i.zip` are packages in ZIP form. Both folders are generated;
  this README is not.
- Each package has a sibling `<name>.expected.json` with:
  - `outcome` and `errors`: the expected result and error code
    (MAK-0010 §3.12.3);
  - `warnings`: the expected warning codes (`null` means not checked);
  - `authenticity`: the expected §3.9.4 result;
  - `accept_unauthenticated`: whether the import actor accepts
    unauthenticated input for this run;
  - for a successful verification, the state recomputed in `preserve`
    mode: `open_conflicts`, `current_heads` (current records outside
    conflicts) and `integrity_errors`.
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
- two grants and three principals, one of them deactivated.

Every other package changes one thing:

| Package | Change | Expected outcome |
|---|---|---|
| `valid/project-signed` | Signed with the test key | `verified` |
| `valid/organization-two-projects` | Organization scope; second project archived with restriction mode `on`; audit archive | Succeeds; `client-policies` required |
| `valid/declared-integrity-finding` | Dangling pointer declared in `integrity_findings` | Succeeds with `integrity_finding_reproduced` |
| `valid/project-basic.mak4i.zip` | ZIP form of `project-basic` | Succeeds |
| `invalid/undeclared-broken-lineage` | The same dangling pointer, not declared | `package_invalid` |
| `invalid/tampered-entry` | Same-length edit in `records.jsonl` | `integrity_failed` |
| `invalid/unlisted-entry` | Extra file | `integrity_failed` |
| `invalid/signature-mismatch` | Signature over another manifest | `authenticity_failed` |
| `invalid/unsigned-not-accepted` | Unsigned; the actor did not accept unauthenticated input | `authenticity_not_accepted` |
| `invalid/secret-vendor-field` | `x_acme_token_hash` on a principal | `secret_material_present` |
| `invalid/pending-resolution` | `pending` resolution record | `package_invalid` |
| `invalid/record-wrong-project` | Record of another project | `package_invalid` |
| `invalid/unknown-required-feature` | `required_features: ["mak0099-future"]` | `unsupported_feature` |
| `invalid/knowledge-digest-mismatch` | Intact entries, wrong `knowledge_sha256` | `knowledge_digest_mismatch` |
| `invalid/format-major-2` | `format_version: "2.0"` | `unsupported_format_version` |
| `invalid/zip-path-traversal.mak4i.zip` | ZIP entry `projects/p0001/../../escape.txt` | `container_invalid` |

## Commands

```bash
python scripts/export_fixtures.py build   # regenerate valid/ and invalid/ (deterministic)
python scripts/export_fixtures.py check   # verify every expected outcome
```

#!/usr/bin/env python3
"""Build and check the MAK-0010 export/import fixtures (proposed for protocol v0.4).

    python scripts/export_fixtures.py build   # regenerate fixtures/export-import/
    python scripts/export_fixtures.py check   # verify every fixture gives its expected outcome

`check` is a small reference *verifier* for import phases 1-7 of MAK-0010
§3.11 (container, integrity, authenticity with signature policy and origin
verification, format and protocol compatibility, entries, package semantics
including the audit history, recomputed state). For every package that
passes, it also re-homes the data in memory and checks that the knowledge
digest is unchanged (§3.18). It writes nothing and imports nothing. It is
test tooling, not a conforming importer.

The signing key used for the signed fixture is derived from a public,
fixed seed (TEST_SEED below). It is a TEST KEY ONLY: anyone can derive it.
Requires `cryptography` for the signed fixture (build and check).
"""

from __future__ import annotations

import base64
import copy
import hashlib
import io
import json
import shutil
import sys
import unicodedata
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures" / "export-import"
SCHEMAS = ROOT / "schemas"
TEST_SEED = hashlib.sha256(b"mak4i-export-fixture-test-key-NOT-SECRET").digest()
TEST_KID = "fixture-test-key-1"

ORG = "org_0b6f0d3e-2c1a-4f6e-9d42-7a1b2c3d4e5f"
PRJ = "prj_5a7c1e2d-3b4f-4a6c-8e9d-0f1a2b3c4d5e"
PRJ2 = "prj_9e8d7c6b-5a4f-4e3d-8c2b-1a0f9e8d7c6b"
OWNER = "prn_11111111-1111-4111-8111-111111111111"
AGENT = "prn_22222222-2222-4222-8222-222222222222"
FORMER = "prn_33333333-3333-4333-8333-333333333333"
T0 = "2026-11-02T09:00:00Z"
T1 = "2026-11-20T15:30:00Z"
T_EXPORT = "2026-12-10T12:00:00Z"
T_FREEZE = "2026-12-10T11:59:40Z"

IMPLEMENTED_FEATURES = {"client-policies"}  # what this verifier implements
VERIFIER_PROTOCOL = (0, 4)  # protocol release of this verifier (MAK-0010 §3.13.6)
REHOME_ORG = "org_7c6b5a49-3827-4615-a4b3-c2d1e0f9a8b7"
REHOME_PRJ = "prj_1f2e3d4c-5b6a-4978-8695-a4b3c2d1e0f9"
SECRET_WORDS = ("secret", "password", "token", "hash", "private_key")
LIMITS = {"entries": 10_000, "entry_bytes": 64 * 1024 * 1024, "total_bytes": 512 * 1024 * 1024, "ratio": 200}


def art(n: str) -> str:
    return f"art_{n * 8}-{n * 4}-4{n * 3}-8{n * 3}-{n * 12}"


def prov(principal: str, at: str) -> dict:
    if principal == AGENT:
        return {"principal_id": AGENT, "principal_type": "agent", "agent_id": "release-bot", "display_name": "Release bot",
                "auth_method": "credential", "credential_id": "cred_44444444-4444-4444-8444-444444444444",
                "oauth_client_id": None, "client": {"name": "example-ide", "version": "1.2", "verified": False}, "recorded_at": at}
    return {"principal_id": OWNER, "principal_type": "human", "agent_id": None, "display_name": "Avery Owner",
            "auth_method": "oauth", "credential_id": None, "oauth_client_id": "https://client.example/metadata.json",
            "client": None, "recorded_at": at}


def rec(aid, lineage, version, status, title, content, by, at, *, subject=None, supersedes=None, superseded_by=None,
        resolution_id=None, tags=None, provenance=True, project=PRJ, released=None, rtype="decision"):
    r = {"artifact_id": aid, "artifact_type": rtype, "organization_id": ORG, "project": project, "title": title,
         "content": content, "rationale": None, "tags": tags or [], "status": status, "version": version,
         "lineage_id": lineage, "supersedes": supersedes, "superseded_by": superseded_by, "subject_key": subject,
         "released_subject_key": released, "created_by": by, "provenance": prov(by, at) if provenance else None,
         "resolution_id": resolution_id, "merged_from": None, "created_at": at, "updated_at": at}
    if not provenance:
        del r["provenance"], r["released_subject_key"], r["resolution_id"], r["merged_from"]
    return r


def _strip(obj: dict, drop: tuple) -> dict:
    return {k: v for k, v in obj.items() if k not in drop and v is not None}


def canonical(obj) -> bytes:
    # RFC 8785 for this data: no floats, ASCII keys, so sorted keys and minimal separators match JCS.
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def knowledge_digest(records: list[dict], resolutions: list[dict]) -> str:
    """MAK-0010 §3.18: independent of organization/project identifiers and of identity mode."""
    h = hashlib.sha256(b"mak4i-knowledge-v1\n")
    for r in sorted(records, key=lambda r: (r["lineage_id"], int(r["version"].split(".")[0]))):
        h.update(canonical(_strip(r, ("organization_id", "project"))) + b"\n")
    h.update(b"--\n")
    for r in sorted(resolutions, key=lambda r: r["resolution_id"]):
        h.update(canonical(_strip(r, ("organization_id", "project", "conflict_id"))) + b"\n")
    return h.hexdigest()


def conflict_id(org, project, rtype, key, generation) -> str:
    raw = f"{org}\n{project}\n{rtype}\n{normalize(key)}\n{generation}".encode()
    return "cfl_" + hashlib.sha256(raw).hexdigest()[:32]


def normalize(key: str) -> str:
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", key).lower()).strip()


RES1 = "res_5f0c2a9e8b7d4c3a"


def basic_project(project=PRJ) -> dict:
    records = [
        # legacy lineage: legacy id, no provenance, pre-v0.4 key with uppercase letters (kept as stored)
        rec("decision-001", "decision-001", "1.0", "superseded", "Release plan", "Ship monthly.", OWNER, T0,
            subject="Release-Plan", superseded_by=art("a"), provenance=False, project=project),
        rec(art("a"), "decision-001", "2.0", "active", "Release plan", "Ship every two weeks.", OWNER, T1,
            subject="release-plan", supersedes="decision-001", project=project),
        # open conflict: two lineages claim decision/database-choice
        rec(art("b"), art("b"), "1.0", "active", "Database", "Use PostgreSQL.", AGENT, T0, subject="database-choice", project=project),
        rec(art("c"), art("c"), "1.0", "active", "Database", "Use SQLite.", OWNER, T1, subject="database-choice", project=project),
        # resolved conflict (select_winner): art_d wins, art_e withdrawn
        rec(art("d"), art("d"), "1.0", "active", "Auth", "OAuth 2.1 with PKCE.", OWNER, T0, subject="auth-method", project=project),
        rec(art("e"), art("e"), "1.0", "withdrawn", "Auth", "Static API keys.", AGENT, T0, subject="auth-method",
            resolution_id=RES1, project=project),
        # no subject key
        rec(art("f"), art("f"), "1.0", "active", "Meeting note", "Agreed on the review cadence.", AGENT, T1,
            tags=["meeting", "process"], rtype="note", project=project),
    ]
    records.sort(key=lambda r: (r["lineage_id"], int(r["version"].split(".")[0])))
    resolutions = [{
        "resolution_id": RES1, "conflict_id": conflict_id(ORG, project, "decision", "auth-method", 0),
        "organization_id": ORG, "project": project, "artifact_type": "decision", "subject_key": "auth-method",
        "generation": 0, "action": "select_winner", "parameters": {"winner_artifact_id": art("d")},
        "reason": "OAuth is the approved method.", "candidate_artifact_ids": [art("d"), art("e")],
        "actor": prov(OWNER, T1), "permission": "resolve",
        "effects": [{"artifact_id": art("d"), "effect": "unchanged", "successor_artifact_id": None},
                    {"artifact_id": art("e"), "effect": "withdrawn", "successor_artifact_id": None}],
        "resulting_heads": [{"subject_key": "auth-method", "artifact_id": art("d")}],
        "state": "completed", "idempotency_key": None, "created_at": T1, "completed_at": T1}]
    grants = [
        {"grant_id": "grt_aaaaaaaa-0000-4000-8000-000000000001", "principal_id": OWNER, "project_id": project,
         "permissions": ["read", "write", "resolve"], "created_at": T0},
        {"grant_id": "grt_aaaaaaaa-0000-4000-8000-000000000002", "principal_id": AGENT, "project_id": project,
         "permissions": ["read", "write"], "created_at": T0},
    ]
    return {"project": {"project_id": project, "organization_id": ORG, "name": "Platform", "status": "active",
                        "client_restrictions": "off", "created_at": T0},
            "records": records, "resolutions": resolutions, "grants": grants}


PRINCIPALS = [
    {"principal_id": OWNER, "organization_id": ORG, "principal_type": "human", "role": "owner",
     "display_name": "Avery Owner", "status": "active", "agent_id": None, "created_at": T0, "updated_at": T0},
    {"principal_id": AGENT, "organization_id": ORG, "principal_type": "agent", "role": "member",
     "display_name": "Release bot", "status": "active", "agent_id": "release-bot", "created_at": T0, "updated_at": T0},
    {"principal_id": FORMER, "organization_id": ORG, "principal_type": "human", "role": "member",
     "display_name": "Former member", "status": "deactivated", "agent_id": None, "created_at": T0, "updated_at": T1},
]
ORGANIZATION = {"organization_id": ORG, "name": "Example Org", "status": "active", "created_at": T0}
EVENTS = [
    {"event_id": "evt_0001", "occurred_at": T0, "organization_id": ORG, "actor": {"principal_id": OWNER, "auth_method": "oauth"},
     "action": "grant.create", "targets": {"principal_id": AGENT, "project_id": PRJ}, "outcome": "succeeded", "correlation_id": "cor_0001"},
    {"event_id": "evt_0002", "occurred_at": T1, "organization_id": ORG, "actor": {"principal_id": OWNER, "auth_method": "oauth"},
     "action": "principal.deactivate", "targets": {"principal_id": FORMER}, "outcome": "succeeded", "correlation_id": "cor_0002"},
    {"event_id": "evt_0003", "occurred_at": T1, "organization_id": ORG, "actor": {"principal_id": OWNER, "auth_method": "oauth"},
     "action": "credential.revoke", "targets": {"principal_id": AGENT, "credential_id": "cred_44444444-4444-4444-8444-444444444444"},
     "outcome": "succeeded", "correlation_id": "cor_0003"},
]


def jsonl(rows) -> bytes:
    return b"".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode() + b"\n" for r in rows)


def jdoc(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()


def package(scope: str, projects: list[dict], *, features=(), required=(), extra=None, integrity_findings=None,
            package_n: str = "1", format_version="1.0", principals=PRINCIPALS, events=None, withheld=None,
            protocol="0.4", with_audit=True) -> dict[str, bytes]:
    files: dict[str, bytes] = {"organization.json": jdoc(ORGANIZATION), "directory/principals.jsonl": jsonl(principals)}
    if events is None:  # default audit history: the project-scoped grant event (MAK-0010 §3.10.1)
        events = [EVENTS[0]]
    events = sorted(events, key=lambda e: (e["occurred_at"], e["event_id"]))
    if with_audit:
        files["audit/admin-events.jsonl"] = jsonl(events)
    entries = []
    for i, p in enumerate(projects, 1):
        d = f"projects/p{i:04d}"
        files[f"{d}/project.json"] = jdoc(p["project"])
        files[f"{d}/records.jsonl"] = jsonl(p["records"])
        files[f"{d}/resolutions.jsonl"] = jsonl(p["resolutions"])
        files[f"{d}/grants.jsonl"] = jsonl(p["grants"])
        counts = {"records": len(p["records"]), "lineages": len({r["lineage_id"] for r in p["records"]}),
                  "resolutions": len(p["resolutions"]), "grants": len(p["grants"])}
        if "client_policies" in p:
            files[f"{d}/client-policies.jsonl"] = jsonl(p["client_policies"])
            counts["client_policies"] = len(p["client_policies"])
        entries.append({"path": f"p{i:04d}", "project_id": p["project"]["project_id"], "counts": counts,
                        "knowledge_sha256": knowledge_digest(p["records"], p["resolutions"])})
    files.update(extra or {})
    manifest = {
        "format": "mak4i-export", "format_version": format_version,
        "protocol": {"version": protocol, "profiles": ["server-project-records"]},
        "package_id": f"pkg_{package_n * 8}-0000-4000-8000-000000000000", "scope": scope,
        "exported_at": T_EXPORT,
        "snapshot": {"as_of": T_EXPORT, "freeze": {"scope": scope, "set_at": T_FREEZE, "captured_at": T_EXPORT}},
        "exporter": {"name": "fixture-builder", "version": "0.1"},
        "source": {"organization_id": ORG} | ({"project_id": projects[0]["project"]["project_id"]} if scope == "project" else {}),
        "projects": entries, "features": list(features), "required_features": list(required),
        "audit": {"included": len(events) if with_audit else 0,
                  "withheld": withheld or {"instance_or_cross_organization": 0, "other_project": 0}, "redacted": 0},
        "files": [{"path": k, "bytes": len(v), "sha256": hashlib.sha256(v).hexdigest(),
                   "media_type": "application/jsonl" if k.endswith(".jsonl") else "application/json"}
                  for k, v in sorted(files.items())],
        "sensitivity": {"contains_record_content": True, "contains_personal_data": True},
        "external_references": [], "integrity_findings": integrity_findings or []}
    files["manifest.json"] = jdoc(manifest)
    return files


def zentry(name: str) -> zipfile.ZipInfo:
    """Fixed timestamp and permissions, so that ZIP fixtures are byte-identical across builds."""
    info = zipfile.ZipInfo(name, date_time=(2026, 12, 10, 12, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    return info


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def sign(files: dict[str, bytes]) -> None:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = Ed25519PrivateKey.from_private_bytes(TEST_SEED)
    header = b64u(json.dumps({"alg": "EdDSA", "kid": TEST_KID, "typ": "mak4i-export-manifest+jws"}, separators=(",", ":")).encode())
    sig = key.sign(f"{header}.{b64u(files['manifest.json'])}".encode())
    files["manifest.jws"] = f"{header}..{b64u(sig)}\n".encode()


def test_public_key() -> str:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    return b64u(Ed25519PrivateKey.from_private_bytes(TEST_SEED).public_key().public_bytes(Encoding.Raw, PublicFormat.Raw))


def rewrite_manifest(files, fn):
    m = json.loads(files["manifest.json"]); fn(m); files["manifest.json"] = jdoc(m)


def rehash(files):
    def fix(m):
        for f in m["files"]:
            f["bytes"] = len(files[f["path"]]); f["sha256"] = hashlib.sha256(files[f["path"]]).hexdigest()
    rewrite_manifest(files, fix)


# --------------------------------------------------------------------------- fixtures

def fixtures() -> dict[str, tuple[dict | bytes, dict]]:
    out = {}
    basic = basic_project()
    open_c = [conflict_id(ORG, PRJ, "decision", "database-choice", 0)]
    ok = {"outcome": "succeeded", "errors": [], "authenticity": "unsigned", "accept_unauthenticated": True,
          "origin_digest": "manifest", "policy": "verified_or_origin_verified",
          "open_conflicts": open_c, "current_heads": 3, "integrity_errors": 0}

    out["valid/project-basic"] = (package("project", [basic]),
        ok | {"warnings": [], "note": "Legacy lineage, open conflict, resolved conflict, unkeyed record; unsigned, accepted."})

    signed = package("project", [basic]); sign(signed)
    out["valid/project-signed"] = (signed, ok | {"authenticity": "verified", "accept_unauthenticated": False, "origin_digest": None,
        "policy": "verified_only", "warnings": [],
        "note": "Same content, signed with the published TEST key; verified against trust-anchors.json under policy verified_only."})

    p2 = basic_project(PRJ2)
    p2["records"] = [rec(art("9"), art("9"), "1.0", "active", "Charter", "Team charter.", OWNER, T0, project=PRJ2, rtype="note")]
    p2["resolutions"] = []
    p2["project"] = p2["project"] | {"name": "Archive", "status": "archived", "client_restrictions": "on"}
    p2["client_policies"] = [{"policy_id": "cpol_bbbbbbbb-0000-4000-8000-000000000001", "organization_id": ORG,
        "principal_id": AGENT, "project_id": PRJ2, "client": {"kind": "credential", "id": "cred_44444444-4444-4444-8444-444444444444"},
        "permissions": ["read"], "created_at": T0, "updated_at": T0}]
    org = package("organization", [basic, p2], features=["client-policies"], required=["client-policies"],
                  events=EVENTS, withheld={"instance_or_cross_organization": 1, "other_project": 0}, package_n="2")
    out["valid/organization-two-projects"] = (org, ok | {"current_heads": 4, "warnings": [],
        "note": "Organization scope; archived project with restriction mode on (client-policies required); "
                "audit history with an organization-level and an authentication event (no detail); "
                "one instance-level event withheld and counted."})

    broken = copy.deepcopy(basic)
    broken["records"].append(rec(art("7"), art("7"), "1.0", "superseded", "Orphan", "Successor lost.", OWNER, T0,
                                 superseded_by="art_77777777-0000-4000-8000-00000000dead"))
    broken["records"].sort(key=lambda r: (r["lineage_id"], int(r["version"].split(".")[0])))
    out["valid/declared-integrity-finding"] = (
        package("project", [broken], integrity_findings=[{"project_path": "p0001", "kind": "dangling_pointer", "lineage_id": art("7")}]),
        ok | {"warnings": ["integrity_finding_reproduced"], "integrity_errors": 1,
              "note": "A source integrity error declared in the manifest is imported as found and reported, never repaired."})

    fail = {"outcome": "failed", "warnings": None, "authenticity": "unsigned", "accept_unauthenticated": True,
            "origin_digest": "manifest", "policy": "verified_or_origin_verified"}

    out["invalid/undeclared-broken-lineage"] = (package("project", [broken]),
        fail | {"errors": ["package_invalid"], "note": "Same dangling pointer, not declared in integrity_findings."})

    t = package("project", [basic]); t["projects/p0001/records.jsonl"] = t["projects/p0001/records.jsonl"].replace(b"Ship every two weeks.", b"Ship every day.     ")
    out["invalid/tampered-entry"] = (t, fail | {"errors": ["integrity_failed"], "note": "Same length, different bytes: SHA-256 mismatch."})

    u = package("project", [basic]); u["projects/p0001/notes.txt"] = b"not listed\n"
    out["invalid/unlisted-entry"] = (u, fail | {"errors": ["integrity_failed"], "note": "An entry not listed in manifest.files."})

    s = package("project", [basic]); s["manifest.jws"] = signed["manifest.jws"]
    rewrite_manifest(s, lambda m: m.update(exported_at="2026-12-10T12:00:01Z"))
    out["invalid/signature-mismatch"] = (s, fail | {"errors": ["authenticity_failed"], "authenticity": "invalid",
        "accept_unauthenticated": False, "origin_digest": None, "note": "Signature of another manifest; invalid always fails."})

    out["invalid/unsigned-not-accepted"] = (package("project", [basic]), fail | {"errors": ["authenticity_not_accepted"],
        "accept_unauthenticated": False, "note": "Unsigned package and the actor did not accept unauthenticated input."})

    out["invalid/unsigned-origin-not-verified"] = (package("project", [basic]), fail | {"errors": ["origin_not_verified"],
        "origin_digest": None, "note": "Unsigned package accepted by the actor, but no independently obtained digest was supplied (MAK-0010 §3.9.6)."})

    out["invalid/origin-digest-mismatch"] = (package("project", [basic]), fail | {"errors": ["origin_not_verified"],
        "origin_digest": "1" * 64, "note": "The independently obtained digest differs from the package digest; fails closed."})

    out["invalid/unsigned-verified-only-policy"] = (package("project", [basic]), fail | {"errors": ["authenticity_not_accepted"],
        "policy": "verified_only", "note": "Origin verified and accepted, but the organization policy requires a verified signature."})

    out["invalid/protocol-release-newer"] = (package("project", [basic], protocol="0.9"), fail | {"errors": ["unsupported_protocol_release"],
        "note": "Exported by a later protocol release than this verifier's 0.4 (MAK-0010 §3.13.6)."})

    out["invalid/missing-audit-history"] = (package("project", [basic], with_audit=False), fail | {"errors": ["package_invalid"],
        "note": "Every package carries audit/admin-events.jsonl, even when empty (MAK-0010 §3.10.1)."})

    ac = package("project", [basic])
    rewrite_manifest(ac, lambda m: m["audit"].update(included=5))
    out["invalid/audit-count-mismatch"] = (ac, fail | {"errors": ["package_invalid"],
        "note": "manifest.audit.included differs from the audit entry (MAK-0010 §3.11.2)."})

    foreign = dict(EVENTS[0], event_id="evt_0009", organization_id="org_ffffffff-ffff-4fff-8fff-ffffffffffff")
    out["invalid/audit-other-organization"] = (package("project", [basic], events=[EVENTS[0], foreign]), fail | {"errors": ["package_invalid"],
        "note": "An audit event of another organization in the package (MAK-0010 §3.10.3, §3.15.1)."})

    legacy = basic_project()
    legacy["records"] = [r for r in legacy["records"] if r["lineage_id"] == "decision-001"]
    legacy["records"][1] = dict(legacy["records"][1], artifact_id="decision-001-v2")
    legacy["records"][0] = dict(legacy["records"][0], superseded_by="decision-001-v2")
    legacy["resolutions"] = []
    out["valid/project-legacy-v0.3"] = (package("project", [legacy], protocol="0.3", package_n="3"), ok | {"open_conflicts": [],
        "current_heads": 1, "warnings": [],
        "note": "Exported by a v0.3 implementation: client-supplied (legacy) identifiers and a pre-v0.4 subject key, imported as stored (OD-19)."})

    sec = copy.deepcopy(PRINCIPALS); sec[1]["x_acme_token_hash"] = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
    out["invalid/secret-vendor-field"] = (package("project", [basic], principals=sec), fail | {"errors": ["secret_material_present"],
        "note": "A vendor field named like secret material in the directory."})

    pend = copy.deepcopy(basic); pend["resolutions"][0] |= {"state": "pending", "completed_at": None}
    out["invalid/pending-resolution"] = (package("project", [pend]), fail | {"errors": ["package_invalid"],
        "note": "Packages hold settled state only (MAK-0010 §3.4.7)."})

    scope = copy.deepcopy(basic); scope["records"][0]["project"] = PRJ2
    out["invalid/record-wrong-project"] = (package("project", [scope]), fail | {"errors": ["package_invalid"],
        "note": "A record whose project differs from the manifest's source project."})

    out["invalid/unknown-required-feature"] = (package("project", [basic], features=["mak0099-future"], required=["mak0099-future"]),
        fail | {"errors": ["unsupported_feature"], "note": "Required feature the importer does not implement."})

    dm = package("project", [basic])
    rewrite_manifest(dm, lambda m: m["projects"][0].update(knowledge_sha256="0" * 64))
    out["invalid/knowledge-digest-mismatch"] = (dm, fail | {"errors": ["knowledge_digest_mismatch"],
        "note": "Entries are intact but the declared knowledge digest is wrong (MAK-0010 §3.18)."})

    out["invalid/format-major-2"] = (package("project", [basic], format_version="2.0"),
        fail | {"errors": ["unsupported_format_version"], "note": "Unknown format MAJOR."})

    good = package("project", [basic])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in sorted(good.items()):
            z.writestr(zentry(k), v)
        z.writestr(zentry("projects/p0001/../../escape.txt"), b"zip-slip\n")
    out["invalid/zip-path-traversal.mak4i.zip"] = (buf.getvalue(), fail | {"errors": ["container_invalid"],
        "note": "A ZIP entry name with '..' segments; rejected before extraction."})

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in sorted(good.items()):
            z.writestr(zentry(k), v)
    out["valid/project-basic.mak4i.zip"] = (buf.getvalue(), ok | {"warnings": [], "note": "valid/project-basic in ZIP form."})
    return out


def build() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    for generated in ("valid", "invalid"):  # README.md is hand-written and kept
        if (FIX / generated).exists():
            shutil.rmtree(FIX / generated)
    index = {}
    for name, (content, expected) in fixtures().items():
        target = FIX / name
        if isinstance(content, bytes):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            (target.parent / (target.name + ".expected.json")).write_bytes(jdoc(expected))
        else:
            for path, data in content.items():
                (target / path).parent.mkdir(parents=True, exist_ok=True)
                (target / path).write_bytes(data)
            (target.parent / (target.name + ".expected.json")).write_bytes(jdoc(expected))
        index[name] = expected["note"]
    (FIX / "trust-anchors.json").write_bytes(jdoc({"note": "TEST key only: derived from a public seed in scripts/export_fixtures.py.",
        "keys": [{"kid": TEST_KID, "alg": "EdDSA", "crv": "Ed25519", "x": test_public_key()}]}))
    print(f"built {len(index)} fixtures in {FIX.relative_to(ROOT)}")


# --------------------------------------------------------------------------- verifier

class Reject(Exception):
    def __init__(self, code, message):
        super().__init__(message); self.code = code


def registry() -> Registry:
    reg = Registry()
    for p in SCHEMAS.glob("*.schema.json"):
        s = json.loads(p.read_text())
        reg = reg.with_resource(s["$id"], Resource.from_contents(s))
    return reg


REG = None


def validate(schema_file: str, obj) -> list[str]:
    s = json.loads((SCHEMAS / schema_file).read_text())
    return [e.message for e in Draft202012Validator(s, registry=REG, format_checker=FormatChecker()).iter_errors(obj)]


def read_container(path: Path) -> dict[str, bytes]:
    if path.is_dir():
        return {p.relative_to(path).as_posix(): p.read_bytes() for p in path.rglob("*") if p.is_file()}
    files, seen, total = {}, set(), 0
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if len(infos) > LIMITS["entries"]:
            raise Reject("limits_exceeded", "too many entries")
        for i in infos:
            n = i.filename
            segs = n.split("/")
            if (n.startswith("/") or "\\" in n or ":" in segs[0] or any(s in ("", ".", "..") for s in segs)
                    or (i.external_attr >> 16) & 0o170000 == 0o120000 or i.flag_bits & 0x1
                    or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise Reject("container_invalid", f"unsafe entry name or type: {n!r}")
            folded = unicodedata.normalize("NFC", n).lower()
            if folded in seen:
                raise Reject("container_invalid", f"duplicate entry name {n!r}")
            seen.add(folded)
            if i.file_size > LIMITS["entry_bytes"] or (i.compress_size and i.file_size / i.compress_size > LIMITS["ratio"]):
                raise Reject("limits_exceeded", f"entry too large: {n!r}")
            total += i.file_size
            if total > LIMITS["total_bytes"]:
                raise Reject("limits_exceeded", "package too large")
        for i in infos:
            files[i.filename] = z.read(i)
    return files


def check_signature(files, anchors) -> str:
    if "manifest.jws" not in files:
        return "unsigned"
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        h, empty, s = files["manifest.jws"].decode().strip().split(".")
        header = json.loads(base64.urlsafe_b64decode(h + "=" * (-len(h) % 4)))
        if empty or header.get("alg") not in ("EdDSA", "ES256") or any(k in header for k in ("jku", "x5u", "jwk")):
            return "invalid"
        key = next((k for k in anchors if k["kid"] == header.get("kid")), None)
        if key is None:
            return "untrusted"
        if header["alg"] != "EdDSA":
            return "untrusted"  # this verifier holds Ed25519 anchors only
        pub = Ed25519PublicKey.from_public_bytes(base64.urlsafe_b64decode(key["x"] + "=" * (-len(key["x"]) % 4)))
        pub.verify(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)), f"{h}.{b64u(files['manifest.json'])}".encode())
        return "verified"
    except Exception:
        return "invalid"


def lines(data: bytes, where: str):
    if data.startswith(b"\xef\xbb\xbf") or (data and not data.endswith(b"\n")):
        raise Reject("package_invalid", f"{where}: bad JSON Lines framing")
    out = []
    for n, raw in enumerate(data.split(b"\n")[:-1], 1):
        if not raw.strip():
            raise Reject("package_invalid", f"{where}:{n}: blank line")
        out.append((n, json.loads(raw, object_pairs_hook=no_dupes)))
    return out


def no_dupes(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise Reject("package_invalid", "duplicate object key")
    return dict(pairs)


def secret_scan(obj, where):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.startswith("x_") and any(w in k for w in SECRET_WORDS):
                raise Reject("secret_material_present", f"{where}: field {k}")
            secret_scan(v, where)
    elif isinstance(obj, list):
        for v in obj:
            secret_scan(v, where)


def lineage_errors(records) -> dict[str, str]:
    by_lineage, by_id, errs = {}, {r["artifact_id"]: r for r in records}, {}
    for r in records:
        by_lineage.setdefault(r["lineage_id"], []).append(r)
    for lid, vs in by_lineage.items():
        vs.sort(key=lambda r: int(r["version"].split(".")[0]))
        ok = vs[0]["artifact_id"] == lid and vs[0]["version"] == "1.0" and vs[0].get("supersedes") is None
        for i, v in enumerate(vs):
            ok &= v["version"] == f"{i + 1}.0"
            if i:
                ok &= v.get("supersedes") == vs[i - 1]["artifact_id"] and vs[i - 1].get("superseded_by") == v["artifact_id"]
            if v["status"] == "superseded":
                ok &= v.get("superseded_by") in by_id
        active = [v for v in vs if v["status"] == "active"]
        if not ok:
            errs[lid] = "dangling_pointer"
        elif len(active) > 1:
            errs[lid] = "multiple_active"
        elif not active and vs[-1]["status"] != "withdrawn":
            errs[lid] = "zero_active"
    return errs


def rehomed(rows: list[dict], org: str, project: str, *, resolutions: bool) -> list[dict]:
    """MAK-0010 §3.6.4: rewrite scope fields (and conflict_id) only."""
    out = []
    for r in rows:
        r = dict(r, organization_id=org, project=project)
        if resolutions:
            r["conflict_id"] = conflict_id(org, project, r["artifact_type"], r["subject_key"], r["generation"])
        out.append(r)
    return out


def release(version: str) -> tuple[int, int]:
    major, minor = version.split(".")[:2]
    return int(major), int(minor)


def verify(path: Path, accept_unauthenticated: bool, anchors, *, origin_digest: str | None = None,
           policy: str = "verified_or_origin_verified") -> dict:
    report = {"errors": [], "warnings": [], "authenticity": None}
    try:
        files = read_container(path)
        if "manifest.json" not in files:
            raise Reject("container_invalid", "no manifest.json")
        manifest = json.loads(files["manifest.json"], object_pairs_hook=no_dupes)
        if manifest.get("format") != "mak4i-export":
            raise Reject("container_invalid", "not a MAK4I export")
        major = str(manifest.get("format_version", "")).split(".")[0]
        if major != "1":
            raise Reject("unsupported_format_version", f"format_version {manifest.get('format_version')}")
        if errs := validate("export-manifest.schema.json", manifest):
            raise Reject("package_invalid", f"manifest: {errs[0]}")
        auth = report["authenticity"] = check_signature(files, anchors)
        if auth == "invalid":
            raise Reject("authenticity_failed", "signature invalid")
        if auth != "verified":  # §3.9.5-§3.9.6
            if policy == "verified_only":
                raise Reject("authenticity_not_accepted", f"package is {auth}; policy verified_only")
            if not accept_unauthenticated:
                raise Reject("authenticity_not_accepted", f"package is {auth}")
            if origin_digest != hashlib.sha256(files["manifest.json"]).hexdigest():
                raise Reject("origin_not_verified", "no matching independently obtained package digest")
        if release(manifest["protocol"]["version"]) > VERIFIER_PROTOCOL:  # §3.13.6
            raise Reject("unsupported_protocol_release", f"exported by protocol {manifest['protocol']['version']}")
        listed = {f["path"]: f for f in manifest["files"]}
        present = set(files) - {"manifest.json", "manifest.jws"}
        if present != set(listed):
            raise Reject("integrity_failed", f"entries differ from manifest: {sorted(present ^ set(listed))}")
        for p, f in listed.items():
            if len(files[p]) != f["bytes"] or hashlib.sha256(files[p]).hexdigest() != f["sha256"]:
                raise Reject("integrity_failed", f"{p}: length or SHA-256 mismatch")
        for feat in manifest["required_features"]:
            if feat not in IMPLEMENTED_FEATURES:
                raise Reject("unsupported_feature", feat)
        for feat in manifest["features"]:
            if feat not in IMPLEMENTED_FEATURES:
                report["warnings"].append("optional_feature_skipped")
        # entries
        principals = lines(files["directory/principals.jsonl"], "directory/principals.jsonl")
        for n, p in principals:
            secret_scan(p, f"directory/principals.jsonl:{n}")
            if e := validate("principal.schema.json", p):
                raise Reject("package_invalid", f"principal line {n}: {e[0]}")
        directory = {p["principal_id"] for _, p in principals}
        if e := validate("export-organization.schema.json", json.loads(files["organization.json"])):
            raise Reject("package_invalid", f"organization.json: {e[0]}")
        declared = {(f["project_path"], f["lineage_id"]): f["kind"] for f in manifest.get("integrity_findings", [])}
        src_org = manifest["source"]["organization_id"]
        # audit history (§3.10): always present, counted, one organization, scope-specific
        if "audit/admin-events.jsonl" not in files:
            raise Reject("package_invalid", "audit/admin-events.jsonl is missing")
        events = lines(files["audit/admin-events.jsonl"], "audit/admin-events.jsonl")
        if len(events) != manifest["audit"]["included"]:
            raise Reject("package_invalid", "manifest.audit.included differs from the audit entry")
        scope_projects = {e["project_id"] for e in manifest["projects"]}
        for n, ev in events:
            secret_scan(ev, f"audit/admin-events.jsonl:{n}")
            if e := validate("admin-event.schema.json", ev):
                raise Reject("package_invalid", f"audit line {n}: {e[0]}")
            if ev["organization_id"] != src_org:
                raise Reject("package_invalid", f"audit line {n}: event of another organization")
            if ev["actor"]["principal_id"] is not None and ev["actor"]["principal_id"] not in directory:
                raise Reject("package_invalid", f"audit line {n}: actor not in directory")
            named = ev["targets"].get("project_id")
            if manifest["scope"] == "project" and named not in scope_projects:
                raise Reject("package_invalid", f"audit line {n}: event outside the exported project")
            if named is not None and named not in scope_projects:
                raise Reject("package_invalid", f"audit line {n}: event names a project outside the package")
            if ev["action"].split(".")[0] in ("credential", "oauth_client", "oauth_authorization") and "detail" in ev:
                raise Reject("package_invalid", f"audit line {n}: authentication event carries detail")
        report["rehome_digest_equal"] = True
        report.update(open_conflicts=[], current_heads=0, integrity_errors=0)
        for entry in manifest["projects"]:
            d = f"projects/{entry['path']}"
            project = json.loads(files[f"{d}/project.json"])
            if e := validate("export-project.schema.json", project):
                raise Reject("package_invalid", f"{d}/project.json: {e[0]}")
            pid = project["project_id"]
            if pid != entry["project_id"] or project["organization_id"] != src_org:
                raise Reject("package_invalid", f"{d}: project identity differs from manifest")
            records = []
            for n, r in lines(files[f"{d}/records.jsonl"], f"{d}/records.jsonl"):
                secret_scan(r, f"{d}/records.jsonl:{n}")
                if e := validate("project-record.schema.json", r):
                    raise Reject("package_invalid", f"{d}/records.jsonl:{n}: {e[0]}")
                if r["organization_id"] != src_org or r["project"] != pid:
                    raise Reject("package_invalid", f"{d}/records.jsonl:{n}: record of another scope")
                records.append(r)
            ids = [r["artifact_id"] for r in records]
            if len(ids) != len(set(ids)):
                raise Reject("package_invalid", f"{d}: duplicate artifact_id")
            by_id = {r["artifact_id"]: r for r in records}
            resolutions = []
            for n, res in lines(files[f"{d}/resolutions.jsonl"], f"{d}/resolutions.jsonl"):
                if e := validate("resolution-record.schema.json", res):
                    raise Reject("package_invalid", f"{d}/resolutions.jsonl:{n}: {e[0]}")
                if res["state"] == "pending":
                    raise Reject("package_invalid", f"{d}/resolutions.jsonl:{n}: pending resolution")
                if res["actor"]["principal_id"] not in directory:
                    raise Reject("package_invalid", f"{d}/resolutions.jsonl:{n}: actor not in directory")
                for eff in res["effects"]:
                    tgt = by_id.get(eff["artifact_id"])
                    if res["state"] == "completed" and (tgt is None or (eff["effect"] == "withdrawn" and tgt["status"] != "withdrawn")):
                        raise Reject("package_invalid", f"{d}/resolutions.jsonl:{n}: effect disagrees with records")
                resolutions.append(res)
            if knowledge_digest(records, resolutions) != entry["knowledge_sha256"]:
                raise Reject("knowledge_digest_mismatch", f"{d}: knowledge digest differs from manifest")
            if knowledge_digest(rehomed(records, REHOME_ORG, REHOME_PRJ, resolutions=False),
                                rehomed(resolutions, REHOME_ORG, REHOME_PRJ, resolutions=True)) != entry["knowledge_sha256"]:
                report["rehome_digest_equal"] = False
            res_ids = {r["resolution_id"] for r in resolutions}
            for r in records:
                if r.get("resolution_id") and r["resolution_id"] not in res_ids:
                    raise Reject("package_invalid", f"{d}: {r['artifact_id']} names an unknown resolution")
            for name in ("grants.jsonl", "client-policies.jsonl"):
                if f"{d}/{name}" in files:
                    schema = "grant.schema.json" if name == "grants.jsonl" else "client-policy.schema.json"
                    for n, g in lines(files[f"{d}/{name}"], f"{d}/{name}"):
                        secret_scan(g, f"{d}/{name}:{n}")
                        if e := validate(schema, g):
                            raise Reject("package_invalid", f"{d}/{name}:{n}: {e[0]}")
                        if g["principal_id"] not in directory or g["project_id"] != pid:
                            raise Reject("package_invalid", f"{d}/{name}:{n}: unknown principal or project")
            if project.get("client_restrictions") == "on" and "client-policies" not in manifest["required_features"]:
                raise Reject("package_invalid", f"{d}: restriction mode on requires feature client-policies")
            # recomputed state (preserve mode: source scope)
            errs = lineage_errors(records)
            for lid, kind in errs.items():
                if declared.get((entry["path"], lid)) != kind:
                    raise Reject("package_invalid", f"{d}: undeclared integrity error {kind} on {lid}")
                report["warnings"].append("integrity_finding_reproduced")
            report["integrity_errors"] += len(errs)
            heads = [r for r in records if r["status"] == "active" and r["lineage_id"] not in errs]
            groups = {}
            for h in heads:
                if h.get("subject_key"):
                    groups.setdefault((h["artifact_type"], normalize(h["subject_key"])), []).append(h)
            in_conflict = set()
            for (rtype, key), hs in groups.items():
                if len({h["lineage_id"] for h in hs}) >= 2:
                    gen = sum(1 for r in resolutions if r["state"] == "completed" and r["artifact_type"] == rtype
                              and normalize(r["subject_key"]) == key)
                    report["open_conflicts"].append(conflict_id(src_org, pid, rtype, key, gen))
                    in_conflict |= {h["artifact_id"] for h in hs}
            report["current_heads"] += len([h for h in heads if h["artifact_id"] not in in_conflict])
        report["outcome"] = "succeeded"
    except Reject as r:
        report.update(outcome="failed", errors=[r.code], message=str(r))
    except (json.JSONDecodeError, UnicodeDecodeError, KeyError, zipfile.BadZipFile) as exc:
        report.update(outcome="failed", errors=["package_invalid"], message=f"{type(exc).__name__}: {exc}")
    return report


def check() -> int:
    global REG
    REG = registry()
    anchors = json.loads((FIX / "trust-anchors.json").read_text())["keys"]
    failures = 0
    for exp_path in sorted(FIX.rglob("*.expected.json")):
        target = exp_path.parent / exp_path.name.removesuffix(".expected.json")
        exp = json.loads(exp_path.read_text())
        origin = exp.get("origin_digest")
        if origin == "manifest":  # the digest the source owner would read out: SHA-256 of manifest.json
            manifest_bytes = (target / "manifest.json").read_bytes() if target.is_dir() else zipfile.ZipFile(target).read("manifest.json")
            origin = hashlib.sha256(manifest_bytes).hexdigest()
        got = verify(target, exp["accept_unauthenticated"], anchors, origin_digest=origin,
                     policy=exp.get("policy", "verified_or_origin_verified"))
        problems = []
        if got["outcome"] == "succeeded" and not got.get("rehome_digest_equal"):
            problems.append("knowledge digest changed under re-homing (MAK-0010 §3.18.2)")
        for k in ("outcome", "errors", "authenticity", "open_conflicts", "current_heads", "integrity_errors"):
            if k in exp and exp[k] is not None and (k in got or exp["outcome"] == "succeeded") and got.get(k) != exp[k]:
                if not (k == "authenticity" and got.get(k) is None):
                    problems.append(f"{k}: expected {exp[k]!r}, got {got.get(k)!r}")
        if exp.get("warnings") is not None and sorted(set(got["warnings"])) != sorted(set(exp["warnings"])):
            problems.append(f"warnings: expected {exp['warnings']}, got {sorted(set(got['warnings']))}")
        rel = target.relative_to(FIX)
        if problems:
            failures += 1
            print(f"FAIL  {rel}: " + "; ".join(problems) + (f" ({got.get('message')})" if got.get("message") else ""))
        else:
            print(f"PASS  {rel}: {got['outcome']}{' ' + str(got['errors']) if got['errors'] else ''}")
    return 1 if failures else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:] == ["check"]:
        sys.exit(check())
    else:
        sys.exit(__doc__)

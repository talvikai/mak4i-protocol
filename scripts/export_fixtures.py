#!/usr/bin/env python3
"""Build and check the MAK-0010 export/import fixtures (proposed for protocol v0.4).

    python scripts/export_fixtures.py build   # regenerate fixtures/export-import/
    python scripts/export_fixtures.py check   # verify every fixture gives its expected outcome

`check` is a small reference *verifier* for import phases 1-7 of MAK-0010
§3.11 (container, integrity, authenticity with signature policy and origin
verification, purpose, format and protocol compatibility, entries, package
semantics including the audit history, recomputed state). For every package
that passes, it also re-homes the data and performs a copy's resolution
identifier remapping in memory, and checks that the knowledge digest is
unchanged (§3.18). It also checks the digest test vectors
(digest-vectors.json, RFC 8785 included) and the audit selection rules of
§3.10 against unrelated activity, and models the cutover receipt binding
(§3.20.4, §3.20.7, §3.20.9) and copy collision rules (§3.6.7) on the review
scenarios. It writes nothing and imports nothing. It
is test tooling, not a conforming importer.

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


EMPTY_EQUIVALENT = {"tags": [], "rationale": ""}  # MAK-0005: empty and omitted are equal for these fields


def _strip(obj: dict, drop: tuple) -> dict:
    """R(x) of MAK-0010 §3.18.2: top-level members only; nested values are kept exactly as stored."""
    return {k: v for k, v in obj.items()
            if k not in drop and v is not None and not (k in EMPTY_EQUIVALENT and v == EMPTY_EQUIVALENT[k])}


def es_number(x) -> str:
    """ECMAScript Number serialization, as RFC 8785 §3.2.2.3 requires."""
    from decimal import Decimal
    if isinstance(x, bool) or (isinstance(x, float) and (x != x or x in (float("inf"), float("-inf")))):
        raise ValueError("not a JSON number")
    if x == 0:
        return "0"
    d = Decimal(repr(x)) if isinstance(x, float) else Decimal(x)
    sign, digits, exp = d.as_tuple()
    ds = "".join(map(str, digits)).rstrip("0") or "0"
    exp += len("".join(map(str, digits))) - len(ds)
    k, n = len(ds), exp + len(ds)
    if k <= n <= 21:
        out = ds + "0" * (n - k)
    elif 0 < n <= 21:
        out = ds[:n] + "." + ds[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + ds
    else:
        e = n - 1
        out = ds[0] + ("." + ds[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return ("-" if sign else "") + out


def _jcs(o) -> str:
    if o is None:
        return "null"
    if o is True or o is False:
        return "true" if o else "false"
    if isinstance(o, (int, float)):
        return es_number(o)
    if isinstance(o, str):
        return json.dumps(o, ensure_ascii=False)
    if isinstance(o, list):
        return "[" + ",".join(_jcs(v) for v in o) + "]"
    if isinstance(o, dict):  # members sorted by the UTF-16 code units of their names (RFC 8785 §3.2.3)
        items = sorted(o.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + _jcs(v) for k, v in items) + "}"
    raise TypeError(type(o))


def canonical(obj) -> bytes:
    """JSON Canonicalization Scheme (RFC 8785)."""
    return _jcs(obj).encode("utf-8")


def knowledge_digest(records: list[dict], resolutions: list[dict]) -> str:
    """MAK-0010 §3.18: independent of organization/project identifiers, identity mode and purpose."""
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


GOVERNANCE_PREFIXES = ("principal.", "credential.", "oauth_authorization.", "oauth_client.")
GOVERNANCE_ACTIONS = ("organization.suspend", "organization.reactivate", "organization.export_exception_grant",
                      "organization.export_exception_revoke", "organization.export_exception_expire")


def governance(action: str) -> bool:
    return action.startswith(GOVERNANCE_PREFIXES) or action in GOVERNANCE_ACTIONS


def select_audit(events, org, project, directory, clients=frozenset()):
    """MAK-0010 §3.10.1-§3.10.4 (I-6): (included, withheld counts, redacted). project=None for an organization package."""
    included, withheld, redacted = [], {"cross_organization_target": 0, "other_scope_target": 0}, 0
    for ev in events:
        if ev["organization_id"] != org:  # instance-level or another organization's own event: not eligible, not counted
            continue
        t = ev["targets"]
        names_project = t.get("project_id")
        named_principals = {v for k, v in t.items() if k == "principal_id"}
        named_clients = {v for k, v in t.items() if k == "client_id"}
        if project is None:
            eligible, relevant_org_event = True, False
        elif names_project == project:
            eligible, relevant_org_event = True, False
        elif names_project is None and governance(ev["action"]) and (
                (named_principals & directory) or (named_clients & clients) or not (named_principals | named_clients)):
            eligible, relevant_org_event = True, True
        else:
            eligible = False
        if not eligible:
            continue
        if t.get("organization_id") not in (None, org):
            withheld["cross_organization_target"] += 1
            continue
        if project is not None and ((names_project not in (None, project)) or (named_principals - directory)
                                    or (named_clients - clients)):
            withheld["other_scope_target"] += 1
            continue
        ev = dict(ev)
        if "detail" in ev and (relevant_org_event or ev["action"].split(".")[0] in ("credential", "oauth_client", "oauth_authorization")):
            del ev["detail"]; redacted += 1
        included.append(ev)
    return included, withheld, redacted


RES2 = "res_6a1d3b0f9c8e5d4b"
RES3 = "res_7b2e4c1a0d9f6e5c"
RES4 = "res_8c3f5d2b1e0a7f6d"


def resolution(rid, project, subject, generation, action, params, candidates, effects, heads, state="completed", at=None):
    return {"resolution_id": rid, "conflict_id": conflict_id(ORG, project, "decision", subject, generation),
            "organization_id": ORG, "project": project, "artifact_type": "decision", "subject_key": subject,
            "generation": generation, "action": action, "parameters": params, "reason": f"{action} for {subject}.",
            "candidate_artifact_ids": candidates, "actor": prov(OWNER, at or T1), "permission": "resolve",
            "effects": effects, "resulting_heads": heads, "state": state, "idempotency_key": None,
            "created_at": at or T1, "completed_at": at or T1}


def all_actions_project(project=PRJ) -> dict:
    """Every resolution action and an aborted record (Codex R6), on top of the basic project."""
    p = basic_project(project)
    g1, g2, h1 = art("1"), art("2"), art("3")
    i1, i2, j1, j2 = art("4"), art("5"), art("6"), art("8")
    p["records"] += [
        # merge: g1 superseded by merged g2 (merged_from both candidates), h1 withdrawn
        rec(g1, g1, "1.0", "superseded", "Cache", "Cache for one hour.", OWNER, T0, subject="cache-policy", superseded_by=g2, project=project),
        dict(rec(g2, g1, "2.0", "active", "Cache", "Cache for one hour; purge on deploy.", OWNER, T1, subject="cache-policy",
                 supersedes=g1, resolution_id=RES2, project=project), merged_from=[g1, h1]),
        rec(h1, h1, "1.0", "withdrawn", "Cache", "Purge on deploy.", AGENT, T0, subject="cache-policy", resolution_id=RES2, project=project),
        # separate_subjects: both candidates superseded by versions carrying new keys
        rec(i1, i1, "1.0", "superseded", "Region", "Host in Frankfurt.", OWNER, T0, subject="region", superseded_by=i2, project=project),
        rec(i2, i1, "2.0", "active", "Region", "Host in Frankfurt.", OWNER, T1, subject="region-eu", supersedes=i1,
            resolution_id=RES3, project=project),
        rec(j1, j1, "1.0", "superseded", "Region", "Host in Virginia.", AGENT, T0, subject="region", superseded_by=j2, project=project),
        rec(j2, j1, "2.0", "active", "Region", "Host in Virginia.", AGENT, T1, subject="region-us", supersedes=j1,
            resolution_id=RES3, project=project),
    ]
    p["records"].sort(key=lambda r: (r["lineage_id"], int(r["version"].split(".")[0])))
    p["resolutions"] += [
        resolution(RES2, project, "cache-policy", 0, "merge", {"into_artifact_id": g1, "content": "Cache for one hour; purge on deploy."},
                   [g1, h1], [{"artifact_id": g1, "effect": "superseded", "successor_artifact_id": g2},
                              {"artifact_id": h1, "effect": "withdrawn", "successor_artifact_id": None}],
                   [{"subject_key": "cache-policy", "artifact_id": g2}]),
        resolution(RES3, project, "region", 0, "separate_subjects",
                   {"assignments": [{"artifact_id": i1, "subject_key": "region-eu"}, {"artifact_id": j1, "subject_key": "region-us"}]},
                   [i1, j1], [{"artifact_id": i1, "effect": "superseded", "successor_artifact_id": i2},
                              {"artifact_id": j1, "effect": "superseded", "successor_artifact_id": j2}],
                   [{"subject_key": "region-eu", "artifact_id": i2}, {"subject_key": "region-us", "artifact_id": j2}]),
        # aborted attempt on the still-open database-choice conflict: no effects, conflict stays open
        resolution(RES4, project, "database-choice", 0, "select_winner", {"winner_artifact_id": art("b")},
                   [art("b"), art("c")], [], [], state="aborted"),
    ]
    p["resolutions"].sort(key=lambda r: r["resolution_id"])
    return p


def jsonl(rows) -> bytes:
    return b"".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")).encode() + b"\n" for r in rows)


def jdoc(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()


def package(scope: str, projects: list[dict], *, features=(), required=(), extra=None, integrity_findings=None,
            package_n: str = "1", format_version="1.0", principals=PRINCIPALS, events=None, withheld=None,
            protocol="0.4", with_audit=True, purpose="copy", exported_by=OWNER) -> dict[str, bytes]:
    files: dict[str, bytes] = {"organization.json": jdoc(ORGANIZATION), "directory/principals.jsonl": jsonl(principals)}
    if events is None:  # default: a project event and a project-relevant organization event (MAK-0010 §3.10.1, I-6)
        events = [EVENTS[0], EVENTS[2]]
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
        "purpose": purpose, "exported_by": {"principal_id": exported_by},
        "exported_at": T_EXPORT,
        "snapshot": {"as_of": T_EXPORT, "freeze": {"scope": scope, "set_at": T_FREEZE, "captured_at": T_EXPORT, "generation": 1}},
        "exporter": {"name": "fixture-builder", "version": "0.1"},
        "source": {"organization_id": ORG} | ({"project_id": projects[0]["project"]["project_id"]} if scope == "project" else {}),
        "projects": entries, "features": list(features), "required_features": list(required),
        "audit": {"included": len(events) if with_audit else 0,
                  "withheld": withheld or {"cross_organization_target": 0, "other_scope_target": 0}, "redacted": 0},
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
                  events=EVENTS, withheld={"cross_organization_target": 1, "other_scope_target": 0}, package_n="2")
    out["valid/organization-two-projects"] = (org, ok | {"current_heads": 4, "warnings": [],
        "note": "Organization scope; archived project with restriction mode on (client-policies required); "
                "audit history with an organization-level and an authentication event (no detail); "
                "one eligible event naming another organization withheld and counted; instance-level events "
                "are not eligible and not counted (MAK-0010 §3.10.3)."})

    out["valid/project-transfer"] = (package("project", [basic], purpose="transfer", package_n="4"),
        ok | {"warnings": [], "import_purpose": "transfer",
              "note": "Transfer package (MAK-0010 §3.20.1): imported only as a transfer; resolution identifiers kept."})

    acts = all_actions_project()
    out["valid/project-all-resolution-actions"] = (package("project", [acts], package_n="5"),
        ok | {"warnings": [], "current_heads": 6,
              "note": "select_winner, merge and separate_subjects records, plus an aborted attempt that leaves the "
                      "conflict open; a copy remaps every resolution_id consistently and the restored digest is "
                      "unchanged (MAK-0010 §3.6.7, §3.18.2, Codex R6)."})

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

    out["invalid/purpose-mismatch"] = (package("project", [basic], purpose="transfer", package_n="4"),
        fail | {"errors": ["package_invalid"], "import_purpose": "copy",
                "note": "A transfer package imported as a copy (MAK-0010 §3.20.1)."})

    rename = {"event_id": "evt_0010", "occurred_at": T1, "organization_id": ORG, "actor": {"principal_id": OWNER, "auth_method": "oauth"},
              "action": "organization.update", "targets": {"organization_id": ORG}, "outcome": "succeeded", "correlation_id": "cor_0010"}
    out["invalid/audit-unrelated-organization-event"] = (package("project", [basic], events=[EVENTS[0], rename]),
        fail | {"errors": ["package_invalid"],
                "note": "An organization event unrelated to the project's security, permissions or governance in a "
                        "project package (MAK-0010 §3.10.1, I-6)."})

    detailed = dict(EVENTS[1], detail="Left the company.")
    out["invalid/audit-relevant-event-with-detail"] = (package("project", [basic], events=[EVENTS[0], detailed]),
        fail | {"errors": ["package_invalid"],
                "note": "A project-relevant organization event keeps its detail; it must be omitted (MAK-0010 §3.10.4)."})

    out["invalid/origin-confirmed-by-other-principal"] = (package("project", [basic]),
        fail | {"errors": ["origin_not_verified"], "origin_confirmed_by": AGENT,
                "note": "The digest was confirmed by someone other than the exporting owner named in exported_by "
                        "(MAK-0010 §3.9.6, Codex R4)."})

    out["invalid/exporter-not-human-owner"] = (package("project", [basic], exported_by=AGENT),
        fail | {"errors": ["package_invalid"],
                "note": "exported_by names an agent; only a human owner exports (MAK-0010 §3.1.2, I-3)."})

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


# --------------------------------------------------------------------------- digest vectors (Codex R7)

# Expected canonical forms are written out by hand from RFC 8785 (§3.2.2, §3.2.3, Appendix B), not computed.
CANONICAL_VECTORS = [
    ("rfc8785-member-order",
     {"\u20ac": "Euro Sign", "\r": "Carriage Return", "\ufb33": "Hebrew Letter Dalet With Dagesh", "1": "One",
      "\U0001F600": "Emoji: Grinning Face", "\x80": "Control", "\xf6": "Latin Small Letter O With Diaeresis"},
     '{"\\r":"Carriage Return","1":"One","\x80":"Control","\xf6":"Latin Small Letter O With Diaeresis",'
     '"\u20ac":"Euro Sign","\U0001F600":"Emoji: Grinning Face","\ufb33":"Hebrew Letter Dalet With Dagesh"}'),
    ("rfc8785-numbers", [333333333.33333329, 1e30, 4.50, 2e-3, 0.000000000000000000000000001],
     "[333333333.3333333,1e+30,4.5,0.002,1e-27]"),
    ("ecmascript-number-boundaries", [1e21, 100000000000000000000, 0.000001, 1e-7, -0.0],
     "[1e+21,100000000000000000000,0.000001,1e-7,0]"),
    ("string-escaping", {"s": "a\"b\\c\n\x1f\u2028\xe9"}, '{"s":"a\\"b\\\\c\\n\\u001f\u2028\xe9"}'),
    ("non-ascii-member-names", {"x_acme_zeta": 1, "x_acme_gr\xf6\xdfe": 2, "x_acme_Zeta": 3, "\xe9": 4, "z": 5},
     '{"x_acme_Zeta":3,"x_acme_gr\xf6\xdfe":2,"x_acme_zeta":1,"z":5,"\xe9":4}'),
]


def digest_vectors() -> dict:
    base = rec(art("a"), art("a"), "1.0", "active", "Release plan", "Ship every two weeks.", OWNER, T1, subject="release-plan")
    def v(**changes):
        r = copy.deepcopy(base)
        for k, val in changes.items():
            if val is DELETE:
                r.pop(k, None)
            else:
                r[k] = val
        return r
    nested_null = v(); nested_null["provenance"] = dict(nested_null["provenance"], credential_id=None)
    nested_omitted = v(); nested_omitted["provenance"] = {k: x for k, x in nested_null["provenance"].items() if k != "credential_id"}
    vendor_a = v(x_acme_zeta=1, **{"x_acme_gr\xf6\xdfe": 2})
    vendor_b = {k: vendor_a[k] for k in reversed(list(vendor_a))}
    res = basic_project()["resolutions"][0]
    res_omitted = copy.deepcopy(res)
    res_omitted["effects"] = [{k: x for k, x in e.items() if k != "successor_artifact_id"} for e in res["effects"]]
    cases = {
        "base": ([v()], []),
        "tags-absent": ([v(tags=DELETE)], []),
        "tags-null": ([v(tags=None)], []),
        "rationale-empty": ([v(rationale="")], []),
        "rationale-absent": ([v(rationale=DELETE)], []),
        "scope-differs": ([v(organization_id=REHOME_ORG, project=REHOME_PRJ)], []),
        "nested-null-kept": ([nested_null], []),
        "nested-null-omitted": ([nested_omitted], []),
        "legacy-subject-mixed-case": ([v(subject_key="Release-Plan")], []),
        "vendor-non-ascii-order-a": ([vendor_a], []),
        "vendor-non-ascii-order-b": ([vendor_b], []),
        "resolution-nested-null": ([v()], [res]),
        "resolution-nested-omitted": ([v()], [res_omitted]),
    }
    relations = [
        ("base", "tags-absent", True, "tags [] and omitted are equal (MAK-0005)"),
        ("base", "tags-null", True, "null and omitted are equal"),
        ("base", "rationale-empty", True, "rationale '' and null are equal (MAK-0005)"),
        ("base", "rationale-absent", True, "rationale null and omitted are equal"),
        ("base", "scope-differs", True, "scope fields are excluded"),
        ("nested-null-kept", "nested-null-omitted", False, "nested values are kept exactly as stored"),
        ("base", "legacy-subject-mixed-case", False, "subject_key is not normalized"),
        ("vendor-non-ascii-order-a", "vendor-non-ascii-order-b", True, "member order of the input does not matter"),
        ("resolution-nested-null", "resolution-nested-omitted", False, "nested null in effects is kept"),
    ]
    return {
        "note": "MAK-0010 §3.18.2 knowledge digest test vectors (criterion IM35). Generated by "
                "scripts/export_fixtures.py; canonical expectations are written by hand from RFC 8785.",
        "canonical": [{"name": n, "input": i, "expected": e} for n, i, e in CANONICAL_VECTORS],
        "digests": [{"name": n, "records": recs, "resolutions": ress, "expected_digest": knowledge_digest(recs, ress)}
                    for n, (recs, ress) in cases.items()],
        "relations": [{"a": a, "b": b, "equal": eq, "why": why} for a, b, eq, why in relations],
    }


DELETE = object()


def check_vectors() -> int:
    data = json.loads((FIX / "digest-vectors.json").read_text())
    failures = 0
    for vec in data["canonical"]:
        got = canonical(vec["input"]).decode()
        ok = got == vec["expected"]
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  digest-vectors canonical/{vec['name']}" + ("" if ok else f": got {got!r}"))
    digests = {}
    for vec in data["digests"]:
        got = digests[vec["name"]] = knowledge_digest(vec["records"], vec["resolutions"])
        ok = got == vec["expected_digest"]
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  digest-vectors digest/{vec['name']}")
    for rel in data["relations"]:
        ok = (digests[rel["a"]] == digests[rel["b"]]) == rel["equal"]
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  digest-vectors relation {rel['a']} {'==' if rel['equal'] else '!='} {rel['b']} ({rel['why']})")
    return failures


def check_audit_selection() -> int:
    """MAK-0010 §3.10 (I-6, Codex R3): unrelated activity never changes a package's audit entry or counts."""
    directory = {p["principal_id"] for p in PRINCIPALS}
    other_org = "org_ffffffff-ffff-4fff-8fff-ffffffffffff"
    def ev(i, org, action, **targets):
        return {"event_id": f"evt_9{i:03d}", "occurred_at": T1, "organization_id": org,
                "actor": {"principal_id": OWNER if org == ORG else None, "auth_method": "oauth"},
                "action": action, "targets": targets, "outcome": "succeeded", "correlation_id": f"cor_9{i:03d}"}
    rename = ev(1, ORG, "organization.update", organization_id=ORG)
    mixed = ev(2, ORG, "grant.create", principal_id=OWNER, project_id=PRJ2)
    cross = ev(3, ORG, "principal.update", principal_id=OWNER, organization_id=other_org)
    base = EVENTS + [rename, cross]
    noise = [ev(10, None, "organization.create", organization_id=other_org),
             ev(11, other_org, "principal.deactivate", principal_id="prn_99999999-9999-4999-8999-999999999999"),
             ev(12, ORG, "grant.create", principal_id=AGENT, project_id=PRJ2),
             ev(13, ORG, "principal.deactivate", principal_id="prn_88888888-8888-4888-8888-888888888888"),
             ev(14, ORG, "organization.update", organization_id=ORG)]
    checks = []
    proj = select_audit(base, ORG, PRJ, directory)
    checks.append(("project package unchanged by unrelated activity", proj == select_audit(base + noise, ORG, PRJ, directory)))
    org_noise = noise[:2]
    checks.append(("organization package unchanged by other tenants and the instance",
                   select_audit(base, ORG, None, directory) == select_audit(base + org_noise, ORG, None, directory)))
    checks.append(("project-relevant organization events included, detail omitted",
                   {e["event_id"] for e in proj[0]} == {"evt_0001", "evt_0002", "evt_0003"} and all("detail" not in e for e in proj[0])))
    checks.append(("unrelated organization event excluded and not counted", rename["event_id"] not in {e["event_id"] for e in proj[0]}))
    checks.append(("eligible event naming another organization withheld and counted", proj[1]["cross_organization_target"] == 1))
    checks.append(("eligible event naming another project: not eligible for this project, not counted",
                   select_audit([mixed], ORG, PRJ, directory)[1] == {"cross_organization_target": 0, "other_scope_target": 0}))
    both = ev(4, ORG, "grant.create", principal_id="prn_77777777-7777-4777-8777-777777777777", project_id=PRJ)
    checks.append(("project event naming a principal outside the package withheld and counted",
                   select_audit([both], ORG, PRJ, directory)[1]["other_scope_target"] == 1))
    failures = 0
    for name, ok in checks:
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  audit-selection: {name}")
    return failures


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
    (FIX / "digest-vectors.json").write_bytes((json.dumps(digest_vectors(), ensure_ascii=True, indent=2) + "\n").encode())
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


def copied(records: list[dict], resolutions: list[dict]):
    """MAK-0010 §3.6.7: a copy assigns new resolution identifiers and remaps every version that names one."""
    new_ids = {r["resolution_id"]: "res_" + str(uuid_v4_from(r["resolution_id"])) for r in resolutions}
    recs = [dict(r, resolution_id=new_ids[r["resolution_id"]]) if r.get("resolution_id") else dict(r) for r in records]
    ress = [dict(r, resolution_id=new_ids[r["resolution_id"]]) for r in resolutions]
    return recs, ress, new_ids


def uuid_v4_from(seed: str):
    import uuid
    b = bytearray(hashlib.sha256(seed.encode()).digest()[:16])
    b[6] = (b[6] & 0x0F) | 0x40; b[8] = (b[8] & 0x3F) | 0x80
    return uuid.UUID(bytes=bytes(b))


def restored(records: list[dict], resolutions: list[dict], new_ids: dict):
    back = {v: k for k, v in new_ids.items()}
    return ([dict(r, resolution_id=back[r["resolution_id"]]) if r.get("resolution_id") else r for r in records],
            [dict(r, resolution_id=back[r["resolution_id"]]) for r in resolutions])


def verify(path: Path, accept_unauthenticated: bool, anchors, *, origin_digest: str | None = None,
           policy: str = "verified_or_origin_verified", import_purpose: str | None = None,
           origin_confirmed_by: str | None = None) -> dict:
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
            if (origin_confirmed_by or manifest["exported_by"]["principal_id"]) != manifest["exported_by"]["principal_id"]:
                raise Reject("origin_not_verified", "the digest was not confirmed by the exporting owner (exported_by)")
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
        exporter = next((p for _, p in principals if p["principal_id"] == manifest["exported_by"]["principal_id"]), None)
        if exporter is None or exporter["principal_type"] != "human" or exporter["role"] != "owner":
            raise Reject("package_invalid", "exported_by is not a human owner in the directory (§3.1.2)")
        if (import_purpose or manifest["purpose"]) != manifest["purpose"]:  # §3.20.1
            raise Reject("package_invalid", f"a {manifest['purpose']} package cannot be imported as a {import_purpose}")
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
            if named is not None and named not in scope_projects:
                raise Reject("package_invalid", f"audit line {n}: event names a project outside the package")
            if ev["targets"].get("organization_id") not in (None, src_org):
                raise Reject("package_invalid", f"audit line {n}: event names another organization")
            if manifest["scope"] == "project" and named is None:  # §3.10.1 item 2 (I-6)
                if not governance(ev["action"]):
                    raise Reject("package_invalid", f"audit line {n}: organization event not relevant to the project")
                if "detail" in ev:
                    raise Reject("package_invalid", f"audit line {n}: project-relevant organization event carries detail")
                if ev["targets"].get("principal_id") not in (None, *directory):
                    raise Reject("package_invalid", f"audit line {n}: names a principal outside the package")
            if ev["action"].split(".")[0] in ("credential", "oauth_client", "oauth_authorization") and "detail" in ev:
                raise Reject("package_invalid", f"audit line {n}: authentication event carries detail")
        report["rehome_digest_equal"] = True
        report["copy_digest_equal"] = True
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
            # copy (§3.6.7, §3.18.2): new resolution ids, references remapped, digest equal after restoration
            c_recs, c_ress, new_ids = copied(records, resolutions)
            c_ids = {r["resolution_id"] for r in c_ress}
            if any(r.get("resolution_id") and r["resolution_id"] not in c_ids for r in c_recs) or c_ids & set(new_ids):
                report["copy_digest_equal"] = False
            elif resolutions and knowledge_digest(c_recs, c_ress) == entry["knowledge_sha256"]:
                report["copy_digest_equal"] = False  # remapping must be visible before restoration
            elif knowledge_digest(*restored(c_recs, c_ress, new_ids)) != entry["knowledge_sha256"]:
                report["copy_digest_equal"] = False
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


# --- Cutover receipts (MAK-0010 §3.20.4, §3.20.6, §3.20.7, §3.20.9) and copy collisions (§3.6.7) ---------
#
# A minimal in-memory model of the binding rules, used to check the scenarios the
# review asked for. "Authentication" is modelled by the instance that delivered
# the receipt through a trusted channel (`signer`), compared with the instance the
# receiver EXPECTS (its own record), never only with what the receipt claims; a
# real implementation uses the JWS trust anchor or independent digest
# confirmation configured for that instance_id. Receipts are compared by their
# exact bytes. Every binding field is compared with the receiver's own record;
# any difference is receipt_invalid and changes no state.

ALL_PERMISSIONS = frozenset({"read", "write", "resolve"})


class ReceiptError(Exception):
    pass


def _rbytes(obj: dict) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def _ref(b: bytes) -> dict:
    return {"receipt_id": json.loads(b)["receipt_id"], "sha256": hashlib.sha256(b).hexdigest()}


def _project_tuples(projects: list[dict]) -> list[tuple]:
    """Exact project tuples of a receipt; missing target ids are None. Duplicate source projects are invalid."""
    ids = [p["source_project_id"] for p in projects]
    if len(ids) != len(set(ids)):
        raise ReceiptError("receipt_invalid: duplicate project entry")
    return sorted((p["source_project_id"], p.get("target_project_id"), p["knowledge_sha256"]) for p in projects)


class _Side:
    def __init__(self, instance: str):
        self.instance = instance
        self.seen: dict[str, tuple[str, bytes | None]] = {}  # accepted receipt_id -> (sha256, durable response)
        self.counter = 0
        self.effects = 0  # number of state-changing effects actually applied

    def rid(self) -> str:
        self.counter += 1
        return f"rcp_{self.instance[4:12]}-0000-4000-8000-{self.counter:012d}"

    def accept(self, b: bytes, signer: str, expected_issuer: str):
        r = json.loads(b)
        if signer != expected_issuer:
            raise ReceiptError("receipt_invalid: not authenticated for the issuing instance")
        errs = validate("migration-receipt.schema.json", r)
        if errs:
            raise ReceiptError(f"receipt_invalid: schema: {errs[0]}")
        prev = self.seen.get(r["receipt_id"])
        if prev is not None:
            if prev[0] != hashlib.sha256(b).hexdigest():
                raise ReceiptError("receipt_invalid: receipt_id reused with different bytes")
            return r, prev[1]  # lost-response retry: identical durable result, no new effect
        return r, None


class SourceModel(_Side):
    def __init__(self, instance, *, transfer, package_digest, export_id, source, projects, principals,
                 grants=None, policies=None, clients=(), modes=None):
        super().__init__(instance)
        self.t, self.pd, self.exp, self.source = transfer, package_digest, export_id, source
        self.projects = projects  # source project -> knowledge digest at capture
        self.principals = set(principals)
        self.clients = set(clients)  # source OAuth client ids the import record maps unambiguously
        # Source access state at the capture point, restored by reinstatement.
        self.access = {"grants": {k: set(v) for k, v in (grants or {}).items()},          # (principal, project) -> perms
                       "policies": {k: set(v) for k, v in (policies or {}).items()},      # (principal, project, kind, id) -> perms
                       "modes": dict(modes or {p: "off" for p in projects}),
                       "active": set(principals), "demoted": set()}
        self.state = "held"
        self.ready = None  # recorded binding: ready ref, import_id, target instance, target scope, project tuples
        self.retired_ref = None

    def _common(self, r):
        if (r["transfer_id"], r["package_digest"], r["export_id"]) != (self.t, self.pd, self.exp):
            raise ReceiptError("receipt_invalid: transfer, package or export")
        if r["source"] != self.source:
            raise ReceiptError("receipt_invalid: source instance or scope")

    def retire(self, b: bytes, signer: str) -> bytes:
        r = json.loads(b)
        # Any destination may present a ready receipt; it must be authenticated for the instance it names.
        r, replay = self.accept(b, signer, r["target"]["instance_id"])
        if replay is not None:
            return replay
        if r["kind"] != "target_ready":
            raise ReceiptError("receipt_invalid: kind")
        self._common(r)
        if self.state != "held":
            raise ReceiptError(f"operation_pending: source is {self.state}")
        tuples = _project_tuples(r["projects"])
        if r.get("validation") != "passed" or [(s, d) for s, _, d in tuples] != sorted(self.projects.items()):
            raise ReceiptError("receipt_invalid: validation, project set or knowledge digests")
        # One atomic step: retirement, the accepted ready receipt, the issued receipt and its single-use record.
        out = {"format": "mak4i-migration-receipt", "receipt_id": self.rid(), "kind": "source_retired",
               "transfer_id": self.t, "package_digest": self.pd, "export_id": self.exp, "import_id": r["import_id"],
               "source": r["source"], "target": r["target"], "projects": r["projects"], "ready_receipt": _ref(b),
               "issued_at": "2026-12-11T09:00:00Z", "event_id": f"evt_s_{self.counter}"}
        ob = _rbytes(out)
        self.state, self.retired_ref = "retired", _ref(ob)
        self.ready = {"ref": _ref(b), "import_id": r["import_id"], "target": r["target"], "tuples": tuples}
        self.seen[r["receipt_id"]] = (hashlib.sha256(b).hexdigest(), ob)
        self.effects += 1
        return ob

    def _apply(self, access: dict, c: dict) -> None:
        kind, p, j = c["change"], c.get("source_principal_id"), c.get("source_project_id")
        if kind == "deactivate":
            access["active"].discard(p)
        elif kind == "role_demote":
            access["demoted"].add(p)
        elif kind == "grant_revoke":
            access["grants"].pop((p, j), None)
        elif kind == "grant_narrow":  # intersection: never adds a permission
            if (p, j) in access["grants"]:
                access["grants"][(p, j)] &= set(c["permissions"])
        elif kind == "client_policy_narrow":  # MAK-0006 §5.7.4 ceiling, then intersection
            key = (p, j, c["client"]["kind"], c["client"]["id"])
            current = access["policies"].get(key)
            if current is None:
                current = set(ALL_PERMISSIONS) if access["modes"].get(j) == "off" else set()
            access["policies"][key] = current & set(c["permissions"])
        elif kind == "restriction_mode_on":
            access["modes"][j] = "on"

    def reinstate(self, b: bytes, signer: str) -> str:
        if self.ready is None:
            raise ReceiptError(f"operation_pending: source is {self.state}")
        r, replay = self.accept(b, signer, self.ready["target"]["instance_id"])
        if replay is not None:
            return replay.decode()
        if r["kind"] not in ("target_cancelled", "target_retired"):
            raise ReceiptError("receipt_invalid: kind")
        self._common(r)
        if self.state != "retired":
            raise ReceiptError(f"operation_pending: source is {self.state}")
        rec = self.ready
        if (r["ready_receipt"] != rec["ref"] or r["import_id"] != rec["import_id"]
                or r["target"] != rec["target"]):
            raise ReceiptError("receipt_invalid: not the import attempt this source retired against")
        tuples = _project_tuples(r["projects"])
        if [(s, t) for s, t, _ in tuples] != [(s, t) for s, t, _ in rec["tuples"]]:
            raise ReceiptError("receipt_invalid: project mapping differs from the accepted readiness")
        access = copy.deepcopy(self.access)
        if r["kind"] == "target_cancelled":
            if tuples != rec["tuples"]:
                raise ReceiptError("receipt_invalid: digests differ from the accepted readiness")
        else:
            if r["source_retired_receipt"] != self.retired_ref:
                raise ReceiptError("receipt_invalid: not activated by this source's retirement")
            if [(s, d) for s, _, d in tuples] != sorted(self.projects.items()):
                raise ReceiptError("reconciliation_required: knowledge written at the target")
            if r["unmapped_security_changes"] != 0:
                raise ReceiptError("reconciliation_required: unmapped security changes")
            for c in r["security_changes"]:
                if "source_project_id" in c and c["source_project_id"] not in self.projects:
                    raise ReceiptError("reconciliation_required: security change outside the transferred scope")
                if "source_principal_id" in c and c["source_principal_id"] not in self.principals:
                    raise ReceiptError("reconciliation_required: security change for an unmapped principal")
                if "client" in c and c["client"]["id"] not in self.clients:
                    raise ReceiptError("reconciliation_required: unmapped or ambiguous client")
            for c in r["security_changes"]:
                self._apply(access, c)
        # One atomic step: reinstatement, the applied restrictions and the single-use record.
        self.access, self.state = access, "held_released"
        self.seen[r["receipt_id"]] = (hashlib.sha256(b).hexdigest(), b"reinstated")
        self.effects += 1
        return "reinstated"


class TargetModel(_Side):
    def __init__(self, instance, *, transfer, package_digest, export_id, source, projects):
        super().__init__(instance)
        self.t, self.pd, self.exp, self.source, self.projects = transfer, package_digest, export_id, source, projects
        self.attempts: dict[str, dict] = {}

    def stage(self, import_id: str, org: str, project: str) -> bytes:
        if any(a["state"] in ("awaiting_cutover", "completed") for a in self.attempts.values()):
            raise ReceiptError("already_imported")
        tgt = {"instance_id": self.instance, "organization_id": org, "project_id": project}
        out = {"format": "mak4i-migration-receipt", "receipt_id": self.rid(), "kind": "target_ready",
               "transfer_id": self.t, "package_digest": self.pd, "export_id": self.exp, "import_id": import_id,
               "source": self.source, "target": tgt,
               "projects": [{"source_project_id": s, "target_project_id": project, "knowledge_sha256": d}
                            for s, d in self.projects.items()],
               "validation": "passed", "issued_at": "2026-12-11T08:55:00Z", "event_id": f"evt_t_{self.counter}"}
        ob = _rbytes(out)
        self.attempts[import_id] = {"state": "awaiting_cutover", "ready": _ref(ob), "ready_obj": out,
                                    "tuples": _project_tuples(out["projects"])}
        return ob

    def activate(self, import_id: str, b: bytes, signer: str) -> str:
        r, replay = self.accept(b, signer, self.source["instance_id"])
        if replay is not None:
            return replay.decode()
        a = self.attempts.get(import_id)
        if a is None or r["kind"] != "source_retired":
            raise ReceiptError("receipt_invalid: kind or attempt")
        staged = a["ready_obj"]
        expected = {k: staged[k] for k in ("transfer_id", "package_digest", "export_id", "import_id", "source", "target")}
        if {k: r[k] for k in expected} != expected or r["ready_receipt"] != a["ready"]:
            raise ReceiptError("receipt_invalid: retirement answers another import attempt or destination")
        if _project_tuples(r["projects"]) != a["tuples"]:
            raise ReceiptError("receipt_invalid: project tuples differ from the staged attempt")
        if a["state"] != "awaiting_cutover":  # serialized with cancellation; terminal states are durable
            raise ReceiptError(f"operation_pending: attempt is {a['state']}")
        a["state"], a["retired_ref"] = "completed", _ref(b)
        self.seen[r["receipt_id"]] = (hashlib.sha256(b).hexdigest(), b"completed")
        self.effects += 1
        return "completed"

    def cancel(self, import_id: str) -> bytes:
        a = self.attempts[import_id]
        if a["state"] != "awaiting_cutover":
            raise ReceiptError(f"operation_pending: attempt is {a['state']}")
        a["state"] = "cancelled"
        o = dict(a["ready_obj"], receipt_id=self.rid(), kind="target_cancelled", ready_receipt=a["ready"],
                 issued_at="2026-12-11T10:00:00Z", event_id=f"evt_t_{self.counter}")
        o.pop("validation")
        return _rbytes(o)

    def retire_target(self, import_id: str, *, digest_changed=False, changes=(), unmapped=0) -> bytes:
        a = self.attempts[import_id]
        if a["state"] != "completed":
            raise ReceiptError(f"operation_pending: attempt is {a['state']}")
        a["state"] = "retired"
        o = dict(a["ready_obj"], receipt_id=self.rid(), kind="target_retired", ready_receipt=a["ready"],
                 source_retired_receipt=a["retired_ref"], security_changes=list(changes),
                 unmapped_security_changes=unmapped, issued_at="2026-12-12T08:00:00Z", event_id=f"evt_t_{self.counter}")
        o.pop("validation")
        if digest_changed:
            o["projects"] = [dict(p, knowledge_sha256="0" * 64) for p in o["projects"]]
        return _rbytes(o)


def check_receipts() -> int:
    SRC_I = "ins_0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
    TA = "ins_aaaaaaaa-0000-4000-8000-00000000000a"
    TB = "ins_bbbbbbbb-0000-4000-8000-00000000000b"
    SP = "prj_5a7c1e2d-3b4f-4a6c-8e9d-0f1a2b3c4d5e"
    SP2 = "prj_6a7c1e2d-3b4f-4a6c-8e9d-0f1a2b3c4d5e"
    SO = "org_0b6f0d3e-2c1a-4f6e-9d42-7a1b2c3d4e5f"
    ALICE, BOB = "prn_22222222-2222-4222-8222-222222222222", "prn_33333333-3333-4333-8333-333333333333"
    CLIENT = "https://client.example/metadata.json"
    OTHER_CLIENT = "https://unmapped.example/metadata.json"
    common = dict(transfer="pkg_44444444-0000-4000-8000-000000000000",
                  package_digest="7d1a54127b222502f5b79b5fb0803061152a44f92b37e23c6527baf665d4da9a",
                  export_id="exp_8b2c3d4e-5f6a-4b7c-9d8e-0f1a2b3c4d5e")
    digests = {SP: "4e91078a8a655b6ecc1dac55c255dacc9fb82c6b5a23edbe5dc04585b99d1fbd"}
    digests2 = dict(digests, **{SP2: "5e91078a8a655b6ecc1dac55c255dacc9fb82c6b5a23edbe5dc04585b99d1fbd"})
    src_scope = {"instance_id": SRC_I, "organization_id": SO, "project_id": SP}
    org_scope = {"instance_id": SRC_I, "organization_id": SO}
    TORG = "org_7c6b5a49-3827-4615-a4b3-c2d1e0f9a8b7"
    TP1, TP2 = "prj_1f2e3d4c-5b6a-4978-8695-a4b3c2d1e0f9", "prj_2f2e3d4c-5b6a-4978-8695-a4b3c2d1e0f9"
    POLICIES = {(ALICE, SP, "oauth_client", CLIENT): {"read", "write"},
                (BOB, SP, "oauth_client", CLIENT): {"read", "write"}}
    GRANTS = {(ALICE, SP): {"read", "write"}, (BOB, SP): {"read", "write", "resolve"}}

    def src(two=False):
        return SourceModel(SRC_I, source=org_scope if two else src_scope, projects=dict(digests2 if two else digests),
                           principals={ALICE, BOB}, grants=GRANTS, policies=POLICIES, clients={CLIENT}, **common)

    def tgt(inst, two=False):
        return TargetModel(inst, source=org_scope if two else src_scope, projects=dict(digests2 if two else digests),
                           **common)

    def expect(fn, prefix):
        try:
            fn()
        except ReceiptError as e:
            return str(e).startswith(prefix), str(e)
        return False, "accepted"

    cases = []

    # 1. A staged and cancelled at the same destination; B staged; source retires against B; A's cancellation
    #    must not reinstate the source, and B can activate.
    def c1():
        s, t = src(), tgt(TA)
        t.stage("imp_a", TORG, TP1)
        cancel_a = t.cancel("imp_a")
        ready_b = t.stage("imp_b", TORG, TP2)
        retired = s.retire(ready_b, TA)
        ok, msg = expect(lambda: s.reinstate(cancel_a, TA), "receipt_invalid: not the import attempt")
        ok = ok and t.activate("imp_b", retired, SRC_I) == "completed" and s.state == "retired"
        return ok, msg
    cases.append(("A cancelled, B activated: A's target_cancelled cannot reinstate", c1))

    # 2. Two destinations stage the same package with identical (preserve) scope identifiers.
    def c2():
        s, ta, tb = src(), tgt(TA), tgt(TB)
        ready_a = ta.stage("imp_1", TORG, TP1)
        ready_b = tb.stage("imp_1", TORG, TP1)
        retired = s.retire(ready_a, TA)
        ok1, m1 = expect(lambda: tb.activate("imp_1", retired, SRC_I), "receipt_invalid: retirement answers another")
        ok2, m2 = expect(lambda: s.retire(ready_b, TB), "operation_pending")
        tb_cancel = tb.cancel("imp_1")
        ok3, m3 = expect(lambda: s.reinstate(tb_cancel, TB), "receipt_invalid: not authenticated")
        return ok1 and ok2 and ok3 and ta.activate("imp_1", retired, SRC_I) == "completed", f"{m1} | {m2} | {m3}"
    cases.append(("two destinations share one package: only the accepted one activates", c2))

    # 3. Lost response: the destination re-sends the same target_ready; the source returns identical bytes, once.
    def c3():
        s, t = src(), tgt(TA)
        ready = t.stage("imp_a", TORG, TP1)
        first = s.retire(ready, TA)
        second = s.retire(ready, TA)
        third = t.activate("imp_a", first, SRC_I)
        again = t.activate("imp_a", first, SRC_I)
        return first == second and s.effects == 1 and third == again == "completed" and t.effects == 1, "replayed"
    cases.append(("lost response: replay returns the identical durable receipt, no second effect", c3))

    # 4. Cancellation and activation on one attempt are serialized, terminal states durable.
    def c4():
        s, t = src(), tgt(TA)
        retired = s.retire(t.stage("imp_a", TORG, TP1), TA)
        cancel = t.cancel("imp_a")
        ok1, m1 = expect(lambda: t.activate("imp_a", retired, SRC_I), "operation_pending")
        restarted = copy.deepcopy(t)  # durable state survives restart
        ok2, m2 = expect(lambda: restarted.activate("imp_a", retired, SRC_I), "operation_pending")
        return ok1 and ok2 and s.reinstate(cancel, TA) == "reinstated", f"{m1} | {m2}"
    cases.append(("cancel then activate on one attempt: activation refused, also after restart", c4))

    # 5. A receipt delivered by a channel authenticated for another instance is refused.
    def c5():
        s, t = src(), tgt(TA)
        return expect(lambda: s.retire(t.stage("imp_a", TORG, TP1), TB), "receipt_invalid: not authenticated")
    cases.append(("receipt not authenticated for its target instance is refused", c5))

    # 6-11. Reinstatement after target retirement (§3.20.7).
    def activated():
        s, t = src(), tgt(TA)
        t.activate("imp_a", s.retire(t.stage("imp_a", TORG, TP1), TA), SRC_I)
        return s, t

    def narrow(principal, permissions, client=CLIENT):
        return {"change": "client_policy_narrow", "source_principal_id": principal, "source_project_id": SP,
                "client": {"kind": "oauth_client", "id": client}, "permissions": permissions}

    def c6():
        s, t = activated()
        changes = [{"change": "grant_revoke", "source_principal_id": BOB, "source_project_id": SP}, narrow(BOB, ["read"])]
        ok = s.reinstate(t.retire_target("imp_a", changes=changes), TA) == "reinstated"
        ok = ok and (BOB, SP) not in s.access["grants"] and s.access["policies"][(BOB, SP, "oauth_client", CLIENT)] == {"read"}
        return ok, "restrictions applied"
    cases.append(("same digest, altered access, every change mapped: reinstated with restrictions applied", c6))

    def c6b():
        s, t = activated()
        ok = s.reinstate(t.retire_target("imp_a", changes=[narrow(BOB, [])]), TA) == "reinstated"
        pol = s.access["policies"]
        ok = ok and pol[(BOB, SP, "oauth_client", CLIENT)] == set() and pol[(ALICE, SP, "oauth_client", CLIENT)] == {"read", "write"}
        return ok, "only Bob's policy for the shared client narrowed"
    cases.append(("two principals share one OAuth client: only the narrowed principal is restricted", c6b))

    def c6c():
        s, t = activated()
        s.access["policies"][(BOB, SP, "oauth_client", CLIENT)] = {"read"}  # source already narrower
        changes = [narrow(BOB, ["read", "write"]), narrow(ALICE, ["read", "resolve"]),
                   {"change": "grant_narrow", "source_principal_id": ALICE, "source_project_id": SP, "permissions": ["read", "resolve"]}]
        ok = s.reinstate(t.retire_target("imp_a", changes=changes), TA) == "reinstated"
        pol, grants = s.access["policies"], s.access["grants"]
        ok = ok and pol[(BOB, SP, "oauth_client", CLIENT)] == {"read"} and pol[(ALICE, SP, "oauth_client", CLIENT)] == {"read"}
        ok = ok and grants[(ALICE, SP)] == {"read"}
        return ok, "intersection never broadens"
    cases.append(("narrowing is intersected with current source restrictions and never broadens", c6c))

    def c6d():
        s, t = activated()
        before, effects = copy.deepcopy(s.access), s.effects
        ok, msg = expect(lambda: s.reinstate(t.retire_target("imp_a", changes=[narrow(BOB, ["read"], OTHER_CLIENT)]), TA),
                         "reconciliation_required: unmapped or ambiguous client")
        return ok and s.state == "retired" and s.access == before and s.effects == effects, msg
    cases.append(("client without an unambiguous source mapping: refused, source stays retired, no change", c6d))

    def c6e():
        s, t = activated()
        b = json.loads(t.retire_target("imp_a"))
        c = narrow(BOB, ["read"])
        c.pop("source_principal_id")
        b["security_changes"] = [c]
        return expect(lambda: s.reinstate(_rbytes(b), TA), "receipt_invalid: schema")
    cases.append(("client_policy_narrow without its principal: receipt_invalid", c6e))

    def c6f():
        s, t = activated()
        b = json.loads(t.retire_target("imp_a"))
        c = narrow(BOB, ["read"])
        c["client"] = {"kind": "credential", "id": "cred_0b6f0d3e-2c1a-4f6e-9d42-7a1b2c3d4e5f"}
        b["security_changes"] = [c]
        ok, msg = expect(lambda: s.reinstate(_rbytes(b), TA), "receipt_invalid: schema")
        return ok and s.state == "retired", msg
    cases.append(("credential client policy is unrepresentable in a receipt: receipt_invalid", c6f))

    def c7():
        s, t = activated()
        return expect(lambda: s.reinstate(t.retire_target("imp_a", unmapped=1), TA), "reconciliation_required: unmapped")
    cases.append(("same digest, an unmapped security change: reconciliation_required", c7))

    def c8():
        s, t = activated()
        changes = [{"change": "grant_revoke", "source_principal_id": BOB, "source_project_id": "prj_99999999-0000-4000-8000-000000000000"}]
        return expect(lambda: s.reinstate(t.retire_target("imp_a", changes=changes), TA), "reconciliation_required: security change outside")
    cases.append(("same digest, security change for a project outside the transfer: reconciliation_required", c8))

    def c9():
        s, t = activated()
        changes = [{"change": "deactivate", "source_principal_id": "prn_44444444-4444-4444-8444-444444444444"}]
        return expect(lambda: s.reinstate(t.retire_target("imp_a", changes=changes), TA), "reconciliation_required: security change for an unmapped")
    cases.append(("same digest, security change for a principal with no source mapping: reconciliation_required", c9))

    def c10():
        s, t = activated()
        return expect(lambda: s.reinstate(t.retire_target("imp_a", digest_changed=True), TA), "reconciliation_required: knowledge")
    cases.append(("knowledge written at the target: reconciliation_required", c10))

    def c11():
        s, t = activated()
        b = json.loads(t.retire_target("imp_a"))
        b["security_changes"] = [{"change": "grant_revoke", "source_principal_id": BOB}]
        return expect(lambda: s.reinstate(_rbytes(b), TA), "receipt_invalid: schema")
    cases.append(("grant_revoke without source_project_id: receipt_invalid", c11))

    # M2. Every binding field of a source_retired receipt is compared with the staged attempt; a single
    #     differing field is receipt_invalid, changes no state, and the genuine receipt still activates.
    def mutated(mutate, two=False):
        def run():
            s, t = src(two), tgt(TA, two)
            genuine = s.retire(t.stage("imp_a", TORG, TP1), TA)
            b = json.loads(genuine)
            mutate(b)
            before = copy.deepcopy(t.attempts)
            ok, msg = expect(lambda: t.activate("imp_a", _rbytes(b), SRC_I), "receipt_invalid")
            ok = ok and t.attempts == before and t.effects == 0
            return ok and t.activate("imp_a", genuine, SRC_I) == "completed", msg
        return run

    def set_(path, value):
        def m(b):
            o = b
            for k in path[:-1]:
                o = o[k]
            o[path[-1]] = value
        return m

    for label, mut, two in [
        ("transfer_id", set_(["transfer_id"], "pkg_55555555-0000-4000-8000-000000000000"), False),
        ("export_id", set_(["export_id"], "exp_9b2c3d4e-5f6a-4b7c-9d8e-0f1a2b3c4d5e"), False),
        ("package_digest", set_(["package_digest"], "1" * 64), False),
        ("projects[0].knowledge_sha256", set_(["projects", 0, "knowledge_sha256"], "2" * 64), False),
        ("projects[0].target_project_id", set_(["projects", 0, "target_project_id"], TP2), False),
        ("source.organization_id", set_(["source", "organization_id"], TORG), False),
        ("target.project_id", set_(["target", "project_id"], TP2), False),
        ("missing project entry", lambda b: b["projects"].pop(), True),
        ("duplicate project entry", lambda b: b["projects"].append(dict(b["projects"][0])), False),
    ]:
        cases.append((f"activation refuses a retirement differing in {label}; no state change", mutated(mut, two)))

    def c_src_dup():
        s, t = src(), tgt(TA)
        b = json.loads(t.stage("imp_a", TORG, TP1))
        b["projects"].append(dict(b["projects"][0]))
        ok, msg = expect(lambda: s.retire(_rbytes(b), TA), "receipt_invalid: duplicate project")
        return ok and s.state == "held" and s.effects == 0, msg
    cases.append(("retirement refuses a readiness with a duplicate project entry; no state change", c_src_dup))

    # 12-15. Copy collisions (§3.6.7): only generated destination identifiers are checked, under §3.15.2.
    existing = {"res_00000000-0000-4000-8000-000000000001": SO, "res_00000000-0000-4000-8000-000000000002": SO,
                "res_00000000-0000-4000-8000-000000000009": "org_99999999-0000-4000-8000-000000000000"}
    originals = sorted(k for k, v in existing.items() if v == SO)

    def copy_precheck(generated: dict, in_use: dict, *, audience: str, owner_org: str = TORG):
        if set(generated) != set(originals):
            raise ReceiptError("package_invalid: resolution_id_map incomplete")
        for new in generated.values():
            if new in in_use:
                if audience == "operator":
                    raise ReceiptError(f"identity_collision: {new} in {in_use[new]}")
                if in_use[new] == owner_org:
                    raise ReceiptError(f"identity_collision: {new}")
                raise ReceiptError("identity_unavailable")
        return "ok"

    def c12():
        gen = {o: f"res_{uuid_v4_from('copy:' + o)}" for o in originals}
        return copy_precheck(gen, existing, audience="owner", owner_org=SO) == "ok", "originals present in the same instance, copy valid"
    cases.append(("same-instance copy with existing original resolutions is valid", c12))

    forced = {originals[0]: "res_00000000-0000-4000-8000-000000000009", originals[1]: f"res_{uuid_v4_from('x')}"}

    def c13():
        ok, msg = expect(lambda: copy_precheck(forced, existing, audience="owner"), "identity_unavailable")
        return ok and msg == "identity_unavailable", msg
    cases.append(("generated identifier used in another organization: owner sees identity_unavailable only", c13))

    def c14():
        ok, msg = expect(lambda: copy_precheck(forced, existing, audience="operator"), "identity_collision: ")
        return ok and "org_99999999" in msg, msg
    cases.append(("generated identifier used in another organization: operator sees identity_collision detail", c14))

    def c15():
        own = {originals[0]: originals[1], originals[1]: f"res_{uuid_v4_from('y')}"}
        return expect(lambda: copy_precheck(own, existing, audience="owner", owner_org=SO), "identity_collision: res_")
    cases.append(("generated identifier used in the owner's own organization: may be named", c15))

    failures = 0
    for name, fn in cases:
        try:
            ok, msg = fn()
        except Exception as e:  # noqa: BLE001
            ok, msg = False, f"{type(e).__name__}: {e}"
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  receipts: {name}" + ("" if ok else f" ({msg})"))
    return failures


def check_cli_coverage() -> int:
    """Every operation of MAK-0010 §3.21.3 names a schema and an operation/command value that exists (IM41)."""
    import re
    text = (ROOT / "standards" / "MAK-0010.md").read_text()
    section = text[text.index("3.21.3 **Operations and output.**"):text.index("3.21.4 **Interface independence.**")]
    rows = [r for r in section.splitlines() if r.startswith("| ") and not r.startswith("| Operation") and not r.startswith("|---")]
    enums = {}
    for name, key in (("export-report", "operation"), ("import-report", "operation"), ("migration-admin-output", "command")):
        enums[name] = (key, set(json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text())["properties"][key]["enum"]))
    used = {name: set() for name in enums}
    failures = 0
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        refs = re.findall(r"`(export-report|import-report|migration-admin-output)` \(`(operation|command): ([a-z_]+)`\)", cells[2])
        bad = [f"{n}:{v}" for n, k, v in refs if k != enums[n][0] or v not in enums[n][1]]
        if len(cells) < 4 or cells[3] != "`error`":
            bad.append("early-failure path is not `error` (error.schema.json)")
        ok = bool(refs) and not bad
        for n, _, v in refs:
            used[n].add(v)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  cli: {cells[0]}" + ("" if ok else f" (output names no valid schema value {bad or cells[-1]})"))
    for n, (_, values) in enums.items():
        missing = values - used[n]
        failures += bool(missing)
        print(f"{'PASS' if not missing else 'FAIL'}  cli: every {n} value is produced by some command" + (f" (unused: {sorted(missing)})" if missing else ""))
    failures += check_cli_early_failures()
    return failures


def check_cli_early_failures() -> int:
    """§3.21.3 failure rule (IM41): early failures are error.schema.json JSON, never a report with
    invented metadata; unknown and inaccessible identifiers are indistinguishable."""
    from jsonschema import Draft202012Validator
    def validator(name):
        return Draft202012Validator(json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text()), registry=REG)
    ex = ROOT / "schemas" / "examples"
    err = validator("error")
    failures = 0
    def report(ok, label, why=""):
        nonlocal failures
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  cli: {label}" + ("" if ok else f" ({why})"))
    container = json.loads((ex / "error" / "valid-migration-container-invalid.json").read_text())
    report(err.is_valid(container) and container["error"]["reason"] == "container_invalid"
           and set(container["error"]) <= {"code", "message", "retryable", "reason", "correlation_id"},
           "malformed package on dry-run returns error JSON (container_invalid)", "not a conforming error object")
    unknown = (ex / "error" / "valid-migration-unknown-import-id.json").read_bytes()
    hidden = (ex / "error" / "valid-migration-inaccessible-import-id.json").read_bytes()
    report(err.is_valid(json.loads(unknown)) and unknown == hidden and json.loads(unknown)["error"]["code"] == "not_found",
           "unknown and inaccessible import_id return identical error JSON", "responses differ or do not conform")
    fake = json.loads((ex / "import-report" / "invalid-failed-dry-run-without-package-metadata.json").read_text())
    missing = {e.message.split("'")[1] for e in validator("import-report").iter_errors(fake) if e.validator == "required"}
    report({"package_digest", "package_id", "purpose", "authenticity"} <= missing,
           "dry-run report without known package metadata is rejected", f"missing-field errors: {sorted(missing)}")
    normal = json.loads((ex / "import-report" / "valid-failed-integrity.json").read_text())
    report(validator("import-report").is_valid(normal) and normal["outcome"] == "failed",
           "failure after the manifest is read is a failed import report", "not a valid failed report")
    return failures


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
                     policy=exp.get("policy", "verified_or_origin_verified"), import_purpose=exp.get("import_purpose"),
                     origin_confirmed_by=exp.get("origin_confirmed_by"))
        problems = []
        if got["outcome"] == "succeeded" and not got.get("rehome_digest_equal"):
            problems.append("knowledge digest changed under re-homing (MAK-0010 §3.18.2)")
        if got["outcome"] == "succeeded" and not got.get("copy_digest_equal"):
            problems.append("copy remapping inconsistent, or digest not restored (MAK-0010 §3.6.7, §3.18.2)")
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
    failures += check_vectors() + check_audit_selection() + check_receipts() + check_cli_coverage()
    return 1 if failures else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:] == ["check"]:
        sys.exit(check())
    else:
        sys.exit(__doc__)

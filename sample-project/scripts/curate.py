"""Apply ontology/curation_v1.yaml to a running Auto Ontology through its public REST API.

  uv run --no-project --with pyyaml --with requests python scripts/curate.py            # columns, SQL attrs, acronyms, certify
  uv run --no-project --with pyyaml --with requests python scripts/curate.py --fks      # + missing semantic FKs via native import

Env: AUTO_ONTOLOGY_API_URL (default http://localhost:3000), AUTO_ONTOLOGY_API_TOKEN (or .api_token file).
Before --fks it exports the native model to ontology/backup_before_fks.yaml (rollback artifact).
"""

import argparse
import copy
import os
import pathlib
import sys

import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
API = os.environ.get("AUTO_ONTOLOGY_API_URL", "http://localhost:3000")
TOKEN = os.environ.get("AUTO_ONTOLOGY_API_TOKEN") or (ROOT / ".api_token").read_text().strip()
H = {"x-api-key": TOKEN}


def call(method: str, path: str, **kw):
    r = requests.request(method, API + path, headers=H, timeout=300, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text[:400]}")
    return r.json() if "json" in r.headers.get("content-type", "") else r.text


def terms_by_name() -> dict:
    return {t["name"]: t for t in call("GET", "/api/terms", params={"limit": 100})["terms"]}


def column_attr(term_id: str, key: str) -> dict:
    attrs = call("GET", f"/api/terms/{term_id}/column-attributes")["data"]
    for a in attrs:
        src = str(a.get("source_column") or "")
        if a["name"] == key or src.split(".")[-1] == key or src.endswith("/" + key):
            return a
    raise KeyError(f"no column attribute {key!r}; have {[a['name'] for a in attrs]}")


def apply_basic(cur: dict) -> None:
    terms = terms_by_name()
    for u in cur.get("column_updates", []):
        t = terms[u["term"]]
        try:
            a = column_attr(t["id"], u["column"])
        except KeyError:
            if not u.get("name"):
                raise
            a = column_attr(t["id"], u["name"])  # already renamed by an earlier run
        body = {"description": " ".join(u["description"].split()), "certified": True}
        if u.get("name"):
            body["name"] = u["name"]
        call("PATCH", f"/api/terms/{t['id']}/column-attributes/{a['id']}", json=body)
        print(f"  column  {u['term']}.{a['name']} -> updated + certified")

    existing = {}
    for s in cur.get("sql_attributes", []):
        t = terms[s["term"]]
        existing[t["id"]] = existing.get(t["id"]) or call("GET", f"/api/terms/{t['id']}/sql-attributes")
        expr = " ".join(s["expression"].split())
        try:
            v = call("POST", "/api/sql-attributes/validate", json={"expression": expr, "term_id": t["id"]})
        except RuntimeError as e:
            if "already exists" not in str(e):
                raise
            v = {"valid": True}  # same SQL stored by an earlier run
        if not v.get("valid", True):
            print(f"  INVALID {s['name']}: {v}")
            continue
        body = {"name": s["name"], "description": " ".join(s["description"].split()), "expression": expr,
                "term_id": t["id"], "source": "manual"}
        items = existing[t["id"]] if isinstance(existing[t["id"]], list) else existing[t["id"]].get("data", [])
        prev = next((x for x in items if x.get("name") == s["name"]), None)
        res = call("PUT", f"/api/sql-attributes/{prev['id']}", json=body) if prev else call("POST", "/api/sql-attributes", json=body)
        res = res.get("data", res)
        call("PATCH", f"/api/sql-attributes/{res['id']}", json={"certified": True})
        print(f"  sqlattr {s['term']} / {s['name']} -> {'replaced' if prev else 'created'} + certified")

    have = {a["name"]: a for a in call("GET", "/api/acronyms")}
    for a in cur.get("acronyms", []):
        if a["name"] in have:
            call("PATCH", f"/api/acronyms/{have[a['name']]['id']}", json={"description": a["description"]})
        else:
            call("POST", "/api/acronyms", json=a)
        print(f"  acronym {a['name']}")

    prompts = call("GET", "/api/custom-prompts")
    prompts = prompts if isinstance(prompts, list) else prompts.get("data", [])
    for text in cur.get("custom_prompts", []):
        text = " ".join(text.split())
        if not any((p.get("content") or "").strip() == text for p in prompts):
            call("POST", "/api/custom-prompts", json={"content": text})
        print(f"  prompt  {text[:40]}...")

    for name in cur.get("certify_terms", []):
        call("PATCH", f"/api/terms/{terms[name]['id']}", json={"name_certified": True, "description_certified": True})
    print(f"  certified {len(cur.get('certify_terms', []))} terms")


def apply_fks(cur: dict) -> None:
    native = call("POST", "/api/model/export", json={"databases": [], "format": "auto_ontology"})
    (ROOT / "ontology" / "backup_before_fks.yaml").write_text(native)
    model = yaml.safe_load(native)
    before = copy.deepcopy(model)
    # physical column ids: data_layer.databases[].schemas[].tables[].columns[]
    cols = {}
    for db in model["data_layer"]["databases"]:
        for sc in db.get("schemas", []):
            for tb in sc.get("tables", []):
                for c in tb.get("columns", []):
                    cols[f"{sc['name']}.{tb['name']}.{c['name']}"] = c["id"]
    terms = {t["name"]: t for t in model["semantic_layer"]["terms"]}
    fks = model["semantic_layer"].setdefault("semantic_fks", [])
    for f in cur.get("semantic_fks", []):
        col_id = cols[f["from"]]
        target = next(a for a in terms[f["to_term"]]["columns_attributes"] if a["name"] == f["to_column"])
        if any(x["column_id"] == col_id and x["column_attribute_id"] == target["id"] for x in fks):
            print(f"  fk      {f['from']} already present")
            continue
        fks.append({"column_attribute_id": target["id"], "column_id": col_id, "use_in_join_paths": True,
                    "method": None, "containment": None, "vector_distance": None, "join_verified": None,
                    "rationale": f"Curated by FDE: {f['why']}"})
        print(f"  fk      {f['from']} -> {f['to_term']}.{f['to_column']} (staged)")
    if model == before:
        return
    out = ROOT / "ontology" / "curated_v1.auto_ontology.yaml"
    out.write_text(yaml.safe_dump(model, allow_unicode=True, sort_keys=False))
    r = requests.post(API + "/api/model/import", headers=H, params={"replace": "true"},
                      files={"file": (out.name, out.read_bytes(), "application/x-yaml")}, timeout=900)
    print(f"  import  -> {r.status_code} {r.text[:300]}")
    r.raise_for_status()
    # readback: the two edges must now be in a fresh export
    again = yaml.safe_load(call("POST", "/api/model/export", json={"databases": [], "format": "auto_ontology"}))
    ids = {(x["column_id"], x["column_attribute_id"]) for x in again["semantic_layer"]["semantic_fks"]}
    for f in cur.get("semantic_fks", []):
        target = next(a for a in terms[f["to_term"]]["columns_attributes"] if a["name"] == f["to_column"])
        print(f"  readback {f['from']}: {'OK' if (cols[f['from']], target['id']) in ids else 'MISSING'}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=str(ROOT / "ontology" / "curation_v1.yaml"))
    ap.add_argument("--fks", action="store_true")
    ap.add_argument("--only-fks", action="store_true")
    a = ap.parse_args()
    cur = yaml.safe_load(open(a.file))
    if not a.only_fks:
        apply_basic(cur)
    if a.fks or a.only_fks:
        apply_fks(cur)


if __name__ == "__main__":
    sys.exit(main())

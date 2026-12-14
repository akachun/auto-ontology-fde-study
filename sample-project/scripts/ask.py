"""Ask every golden question through the Auto Ontology REST API and compare with gold SQL.

Env:
  AUTO_ONTOLOGY_API_URL    default http://localhost:3000
  AUTO_ONTOLOGY_API_TOKEN  API token (user menu -> API Tokens)
Usage:
  uv run --with pyyaml --with requests python scripts/ask.py [--only Q01,Q04] [--out eval/run.json]

Comparison is deliberately simple (numbers in the answer's rows vs the gold rows): it flags
candidates for human review, it does not certify correctness.
"""

import argparse
import json
import os
import re
import subprocess
import time

import requests
import yaml

API = os.environ.get("AUTO_ONTOLOGY_API_URL", "http://localhost:3000")
TOKEN = os.environ["AUTO_ONTOLOGY_API_TOKEN"]


def ask(question: str) -> dict:
    t0 = time.time()
    r = requests.post(f"{API}/api/chat/completions", headers={"x-api-key": TOKEN},
                      json={"question": question}, stream=True, timeout=900)
    r.raise_for_status()
    out: dict = {"steps": []}
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        payload = line.removeprefix("data:").strip()
        if payload == "[DONE]":
            break
        ev = json.loads(payload)
        if ev.get("type") == "step":
            out["steps"].append(ev.get("node"))
        elif ev.get("type") == "result":
            out["answer"] = ev["answer"]
        elif ev.get("type") == "error":
            out["error"] = ev.get("message")
    out["seconds"] = round(time.time() - t0, 1)
    return out


def gold_rows(sql: str) -> str:
    r = subprocess.run(["docker", "exec", "-i", "postgres", "psql", "-U", "postgres", "-d", "hanbit_mfg",
                        "-A", "-t", "-F", "|"], input=sql, capture_output=True, text=True)
    return r.stdout.strip()


def numbers(text: str) -> set[str]:
    vals = set()
    for n in re.findall(r"-?\d[\d,]*\.?\d*", text or ""):
        try:
            f = float(n.replace(",", ""))
        except ValueError:
            continue
        vals.add(f"{f:.0f}" if abs(f) >= 100 else f"{f:.3f}")
    return vals


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--file", default="eval/golden_questions.yaml")
    ap.add_argument("--out", default="eval/run.json")
    a = ap.parse_args()
    items = yaml.safe_load(open(a.file))
    if a.only:
        keep = set(a.only.split(","))
        items = [i for i in items if i["id"] in keep]
    results = []
    for it in items:
        print(f"\n== {it['id']} {it['question']}")
        res = ask(it["question"])
        ans = res.get("answer") or {}
        sql = ans.get("sql_code") or ""
        text = ans.get("response") or res.get("error") or ""
        print(f"   ({res['seconds']}s) {text[:400]}")
        if sql:
            print("   SQL:", " ".join(sql.split())[:400])
        verdict = "review"
        if it.get("expect") == "refuse":
            verdict = "pass(refused)" if not sql else "FAIL(answered)"
        elif "sql" in it:
            g = numbers(gold_rows(it["sql"]))
            got = numbers(text) | numbers(json.dumps(ans.get("data") or ans.get("rows") or ""))
            hit = g & got
            verdict = "match" if g and hit and len(hit) >= min(len(g), 1) else "MISMATCH?"
            print(f"   gold numbers: {sorted(g)[:8]}")
        print("   ->", verdict)
        results.append({"id": it["id"], "question": it["question"], "verdict": verdict, "seconds": res["seconds"],
                        "response": text, "sql": sql, "steps": res["steps"]})
    json.dump(results, open(a.out, "w"), ensure_ascii=False, indent=2)
    print(f"\nsaved {a.out}")


if __name__ == "__main__":
    main()

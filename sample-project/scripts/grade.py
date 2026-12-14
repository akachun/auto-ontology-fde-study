"""Grade a run (eval/run*.json) by executing the agent's SQL and the gold SQL and comparing result rows.

Comparison: every numeric value of the gold result must appear in the agent's result
(rounded to 2 decimals; ratios to 4), and row counts must match. Text columns and column
order are ignored, so an extra id/name column does not fail an answer. This is execution
accuracy in the BIRD spirit, loosened for display columns. Human review still decides.

  uv run --no-project --with pyyaml python scripts/grade.py eval/run1_before.json
"""

import json
import subprocess
import sys

import yaml


def rows(sql: str) -> tuple[list[list[str]], str]:
    r = subprocess.run(["docker", "exec", "-i", "postgres", "psql", "-U", "postgres", "-d", "hanbit_mfg",
                        "-A", "-t", "-F", "\t", "-v", "ON_ERROR_STOP=1"], input=sql, capture_output=True, text=True)
    return [l.split("\t") for l in r.stdout.strip().splitlines() if l], r.stderr.strip()


def nums(rs: list[list[str]]) -> list[str]:
    out = []
    for r in rs:
        for v in r:
            try:
                f = float(v)
            except ValueError:
                continue
            out.append(f"{f:.4f}" if abs(f) < 1 else f"{f:.2f}")
    return sorted(out)


def close(a: str, b: str) -> bool:
    """Equal within display rounding: 0.2% relative or 0.06 absolute."""
    x, y = float(a), float(b)
    return abs(x - y) <= max(0.06, 0.002 * abs(x))


def main() -> None:
    run = json.load(open(sys.argv[1]))
    gold = {g["id"]: g for g in yaml.safe_load(open("eval/golden_questions.yaml"))}
    ok = 0
    for r in run:
        g = gold[r["id"]]
        if g.get("expect") == "refuse":
            verdict = "PASS" if not r["sql"] else "FAIL (answered a question the data cannot answer)"
        elif not r["sql"]:
            verdict = "FAIL (no SQL)"
        else:
            got, err = rows(r["sql"])
            exp, _ = rows(g["sql"])
            if err:
                verdict = f"FAIL (sql error: {err[:80]})"
            elif len(got) != len(exp):
                verdict = f"FAIL (rows {len(got)} vs gold {len(exp)})"
            elif all(any(close(n, m) for m in nums(got)) for n in nums(exp)):
                verdict = "PASS"
            else:
                verdict = f"FAIL (values {nums(got)[:4]} vs gold {nums(exp)[:4]})"
        ok += verdict == "PASS"
        r["grade"] = verdict
        print(f"{r['id']}  {verdict:70.70}  {r['question']}")
    print(f"\nscore: {ok}/{len(run)}")
    json.dump(run, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()

"""Run every gold SQL in eval/golden_questions.yaml against the sample DB (via docker exec)."""
import subprocess, sys, yaml
items = yaml.safe_load(open(sys.argv[1] if len(sys.argv) > 1 else "eval/golden_questions.yaml"))
for it in items:
    print(f"== {it['id']} {it['question']}")
    if "sql" not in it:
        print("   (expect:", it.get("expect"), ")"); continue
    r = subprocess.run(["docker", "exec", "-i", "postgres", "psql", "-U", "postgres", "-d", "hanbit_mfg", "-A", "-F", " | ", "-P", "footer=off"],
                       input=it["sql"], capture_output=True, text=True)
    print("\n".join("   " + l for l in (r.stdout + r.stderr).strip().splitlines()))

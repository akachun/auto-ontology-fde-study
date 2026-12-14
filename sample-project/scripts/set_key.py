"""Ask for the API key in a macOS dialog (hidden input) and write it into repo/.env without printing it."""
import pathlib, re, subprocess, sys
env = pathlib.Path(__file__).resolve().parents[2] / "repo" / ".env"
script = ('text returned of (display dialog "Vercel AI Gateway API key를 붙여넣으세요" '
          'default answer "" with hidden answer with title "auto-ontology .env")')
r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
key = r.stdout.strip()
if r.returncode != 0 or not key or re.search(r"\s", key) or len(key) < 20:
    sys.exit(f"No valid key entered (length {len(key)}). Nothing changed.")
lines = [f"DEFAULT_MODELS_API_KEY={key}" if l.startswith("DEFAULT_MODELS_API_KEY=") else l
         for l in env.read_text().splitlines()]
env.write_text("\n".join(lines) + "\n")
print(f"key set (length {len(key)}, prefix {key[:4]}…)")

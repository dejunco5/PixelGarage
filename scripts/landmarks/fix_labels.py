"""Phase 27: apply services.landmarks.LABEL_FIXES to final_set.jsonl (idempotent; run any time)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from services.landmarks import DATA_FILE, LABEL_FIXES  # noqa: E402

rows = [json.loads(line) for line in open(DATA_FILE) if line.strip()]
changed = 0
for r in rows:
    fixed = LABEL_FIXES.get(r.get("qid"))
    if fixed and r["label"] != fixed:
        r["label"], changed = fixed, changed + 1
if changed:
    with open(DATA_FILE, "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
print(f"{changed} label(s) fixed")

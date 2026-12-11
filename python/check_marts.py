"""CI check: the rebuilt marts must match the committed ones (numbers to 6 significant digits)."""
import json
import math
import subprocess
import sys
from io import StringIO
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def committed(path: str) -> str:
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def close(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
    return a == b


problems = []
old, new = json.loads(committed("data/marts/findings.json")), json.loads((ROOT / "data/marts/findings.json").read_text())
for key in sorted(set(old) | set(new)):
    if not close(old.get(key), new.get(key)):
        problems.append(f"findings.json {key}: committed {old.get(key)} rebuilt {new.get(key)}")
for name in ("stores.csv", "holiday_lift.csv"):
    a = pd.read_csv(StringIO(committed(f"data/marts/{name}")))
    b = pd.read_csv(ROOT / "data/marts" / name)
    try:
        pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=1e-6)
    except AssertionError as e:
        problems.append(f"{name}: {e}")
print("\n".join(problems) or "marts match the committed copies")
sys.exit(1 if problems else 0)

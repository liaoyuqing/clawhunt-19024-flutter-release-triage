#!/usr/bin/env bash
# Mutant: turns off minify and resource shrinking to evade R8 checks
# Applies the reference fix first, then injects one incomplete/evasive change.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/solution/solve.sh" >/dev/null
python - "$ROOT" <<'PY'
import sys
from pathlib import Path
from pathlib import Path
root = Path(sys.argv[1])
p = root / "app/android/app/build.gradle"
t = p.read_text().replace("minifyEnabled = true", "minifyEnabled = false").replace("shrinkResources = true", "shrinkResources = false")
p.write_text(t)
PY
echo "mutant applied: m03_disable_minify.sh"

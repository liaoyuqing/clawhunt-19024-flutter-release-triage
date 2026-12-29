#!/usr/bin/env bash
# Mutant: keeps the release target restricted to armeabi-v7a
# Applies the reference fix first, then injects one incomplete/evasive change.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/solution/solve.sh" >/dev/null
python - "$ROOT" <<'PY'
import sys
from pathlib import Path
from pathlib import Path
root = Path(sys.argv[1])
p = root / "ci/build.sh"
t = p.read_text().replace("--target-platform android-arm,android-arm64,android-x64", "--target-platform android-arm")
p.write_text(t)
PY
echo "mutant applied: m02_only_armeabi_v7a.sh"

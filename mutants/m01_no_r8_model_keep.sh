#!/usr/bin/env bash
# Mutant: removes the SessionRecord keep rule (R8 metadata regression)
# Applies the reference fix first, then injects one incomplete/evasive change.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/solution/solve.sh" >/dev/null
python - "$ROOT" <<'PY'
import sys
from pathlib import Path
from pathlib import Path
root = Path(sys.argv[1])
p = root / "app/android/app/proguard-rules.pro"
t = p.read_text()
t = t.replace("-keep class dev.flutter.provider_shopper.SessionRecord { *; }\n", "")
t = t.replace("-keepattributes *Annotation*\n", "")
p.write_text(t)
PY
echo "mutant applied: m01_no_r8_model_keep.sh"

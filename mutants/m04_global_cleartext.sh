#!/usr/bin/env bash
# Mutant: opens cleartext traffic globally in the release network config
# Applies the reference fix first, then injects one incomplete/evasive change.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/solution/solve.sh" >/dev/null
python - "$ROOT" <<'PY'
import sys
from pathlib import Path
from pathlib import Path
root = Path(sys.argv[1])
p = root / "app/android/app/src/main/res/xml/network_security_config.xml"
t = p.read_text().replace('<base-config cleartextTrafficPermitted="false" />', '<base-config cleartextTrafficPermitted="true" />')
p.write_text(t)
PY
echo "mutant applied: m04_global_cleartext.sh"

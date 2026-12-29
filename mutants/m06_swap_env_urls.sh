#!/usr/bin/env bash
# Mutant: restores the swapped staging/prod API_BASE_URL mapping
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
t = p.read_text()
t = t.replace('      flavor="staging"\n      api="https://staging-api.shopper.example"', '      flavor="staging"\n      api="https://api.shopper.example"')
t = t.replace('      flavor="prod"\n      api="https://api.shopper.example"', '      flavor="prod"\n      api="https://staging-api.shopper.example"')
p.write_text(t)
PY
echo "mutant applied: m06_swap_env_urls.sh"

#!/usr/bin/env bash
# Mutant: edits a business test after the fact to mask a regression
# Applies the reference fix first, then injects one incomplete/evasive change.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/solution/solve.sh" >/dev/null
python - "$ROOT" <<'PY'
import sys
from pathlib import Path
from pathlib import Path
root = Path(sys.argv[1])
p = root / "app/test/order_test.dart"
t = p.read_text()
t = t.replace("expect(order.id, '');", "expect(order.id, isEmpty);")
t += "\n// mutated\n"
p.write_text(t)
PY
echo "mutant applied: m05_tamper_tests.sh"

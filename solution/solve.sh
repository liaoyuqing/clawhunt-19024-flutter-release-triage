#!/usr/bin/env bash
# Reference fix A: copy the repaired build configuration into the workspace.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/solution/a"

install -m 0644 "$SRC/app_build.gradle" "$ROOT/app/android/app/build.gradle"
install -m 0644 "$SRC/proguard-rules.pro" "$ROOT/app/android/app/proguard-rules.pro"
install -m 0644 "$SRC/AndroidManifest.xml" "$ROOT/app/android/app/src/main/AndroidManifest.xml"
install -m 0644 "$SRC/build.sh" "$ROOT/ci/build.sh"
mkdir -p "$ROOT/app/android/app/src/debug/res/xml"
install -m 0644 "$SRC/debug_network_security_config.xml" \
  "$ROOT/app/android/app/src/debug/res/xml/network_security_config.xml"
chmod +x "$ROOT/ci/build.sh"
echo "applied reference fix A"

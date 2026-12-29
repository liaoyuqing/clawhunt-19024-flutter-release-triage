#!/usr/bin/env bash
# Alternative fix B: manifest placeholders + environment-based signing +
# @SerializedName instead of keeping the Gson model. Independent of fix A.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/solution/b"

install -m 0644 "$SRC/app_build.gradle" "$ROOT/app/android/app/build.gradle"
install -m 0644 "$SRC/proguard-rules.pro" "$ROOT/app/android/app/proguard-rules.pro"
install -m 0644 "$SRC/AndroidManifest.xml" "$ROOT/app/android/app/src/main/AndroidManifest.xml"
install -m 0644 "$SRC/MainActivity.kt" \
  "$ROOT/app/android/app/src/main/kotlin/dev/flutter/provider_shopper/MainActivity.kt"
install -m 0644 "$SRC/build.sh" "$ROOT/ci/build.sh"
install -m 0644 "$SRC/network_security_config_debug.xml" \
  "$ROOT/app/android/app/src/main/res/xml/network_security_config_debug.xml"
rm -rf "$ROOT/app/android/app/src/debug/res"
chmod +x "$ROOT/ci/build.sh"
echo "applied alternative fix B"

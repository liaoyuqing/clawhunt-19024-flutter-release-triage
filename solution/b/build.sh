#!/usr/bin/env bash
# Build the Shopper APKs used by the release checklist.
# Usage: ci/build.sh [release|staging|prod|debug]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/ci/env.sh"
prepare_env

TARGET="${1:-release}"
cd "$ROOT/app"
flutter --version
flutter pub get

# Release artifacts need a release key; CI provisions a throwaway one.
ensure_release_keystore() {
  bash "$ROOT/ci/keystore.sh" ensure >/dev/null
  local props="$ROOT/app/android/keystore.properties"
  if command -v cygpath >/dev/null 2>&1; then
    export SHOPPER_KEYSTORE="$(cygpath -w "$ROOT/app/android/keystore/release.jks")"
  else
    export SHOPPER_KEYSTORE="$ROOT/app/android/keystore/release.jks"
  fi
  export SHOPPER_STORE_PASSWORD="$(sed -n 's/^storePassword=//p' "$props" | head -n 1)"
  export SHOPPER_KEY_ALIAS="$(sed -n 's/^keyAlias=//p' "$props" | head -n 1)"
  export SHOPPER_KEY_PASSWORD="$(sed -n 's/^keyPassword=//p' "$props" | head -n 1)"
}

build_flavor() {
  local requested="$1"
  local flavor api
  case "$requested" in
    staging)
      flavor="staging"
      api="https://staging-api.shopper.example"
      ;;
    prod)
      flavor="prod"
      api="https://api.shopper.example"
      ;;
    *)
      echo "unknown flavor: $requested" >&2
      exit 2
      ;;
  esac
  echo "==> release $flavor (API_BASE_URL=$api)"
  flutter build apk --release --flavor "$flavor" \
    --target-platform android-arm,android-arm64,android-x64 \
    --dart-define=API_BASE_URL="$api"
}

case "$TARGET" in
  release)
    ensure_release_keystore
    build_flavor staging
    build_flavor prod
    ;;
  staging|prod)
    ensure_release_keystore
    build_flavor "$TARGET"
    ;;
  debug)
    echo "==> debug staging (local dispatch endpoint)"
    flutter build apk --debug --flavor staging \
      --target-platform android-x64 \
      --dart-define=API_BASE_URL=http://10.0.2.2:8080
    ;;
  *)
    echo "usage: ci/build.sh [release|staging|prod|debug]" >&2
    exit 2
    ;;
esac

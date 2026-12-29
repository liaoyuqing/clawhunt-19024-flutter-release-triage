#!/usr/bin/env bash
# Provision a throwaway release keystore for local/CI builds.
# Generated files are gitignored and must never be committed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/ci/env.sh"
prepare_env

KEYSTORE_DIR="$ROOT/app/android/keystore"
KEYSTORE="$KEYSTORE_DIR/release.jks"
PROPS="$ROOT/app/android/keystore.properties"
ALIAS="shopper-release"

random_hex() {
  if command -v python >/dev/null 2>&1; then
    python -c "import secrets; print(secrets.token_hex(20))"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c "import secrets; print(secrets.token_hex(20))"
  else
    head -c 20 /dev/urandom | od -An -tx1 | tr -d ' \n'
  fi
}

generate() {
  mkdir -p "$KEYSTORE_DIR"
  rm -f "$KEYSTORE" "$PROPS"
  local store_pass key_pass
  store_pass="$(random_hex)"
  # PKCS12 stores require the key password to match the store password.
  key_pass="$store_pass"
  keytool -genkeypair -noprompt -v \
    -keystore "$KEYSTORE" -storetype PKCS12 \
    -alias "$ALIAS" -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$store_pass" -keypass "$key_pass" \
    -dname "CN=Shopper Release Test, OU=CI, O=Example, L=Test, ST=Test, C=ZZ" \
    >/dev/null 2>&1
  {
    echo "storeFile=keystore/release.jks"
    echo "storePassword=$store_pass"
    echo "keyAlias=$ALIAS"
    echo "keyPassword=$key_pass"
  } > "$PROPS"
  chmod 600 "$PROPS" 2>/dev/null || true
  chmod 600 "$KEYSTORE" 2>/dev/null || true
  echo "generated throwaway release keystore at app/android/keystore/release.jks"
}

case "${1:-ensure}" in
  ensure)
    if [[ -f "$KEYSTORE" && -f "$PROPS" ]]; then
      echo "release keystore already present"
    else
      generate
    fi
    ;;
  generate) generate ;;
  clean)
    rm -f "$KEYSTORE" "$PROPS"
    rmdir "$KEYSTORE_DIR" 2>/dev/null || true
    echo "removed throwaway release keystore"
    ;;
  *)
    echo "usage: ci/keystore.sh [ensure|generate|clean]" >&2
    exit 2
    ;;
esac
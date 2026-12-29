# Shared environment bootstrap for the CI scripts.
# Required tools: Flutter 3.24.5 (Dart 3.5), JDK 17, Android SDK with
# platform 34 and build-tools 34.0.0. Set ANDROID_HOME before building.
prepare_env() {
  if [[ -z "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" ]]; then
    echo "ANDROID_HOME (or ANDROID_SDK_ROOT) is not set" >&2
    return 2
  fi
  export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
  export ANDROID_SDK_ROOT="$ANDROID_HOME"

  if [[ -z "${JAVA_HOME:-}" ]]; then
    local java_bin
    java_bin="$(command -v java || true)"
    if [[ -n "$java_bin" ]]; then
      JAVA_HOME="$(cd "$(dirname "$java_bin")/.." && pwd)"
      export JAVA_HOME
    fi
  fi
  if ! command -v flutter >/dev/null 2>&1 && [[ -n "${FLUTTER_ROOT:-}" ]]; then
    export PATH="$FLUTTER_ROOT/bin:$PATH"
  fi
  command -v flutter >/dev/null 2>&1 || {
    echo "flutter is not on PATH; install Flutter 3.24.5 or set FLUTTER_ROOT" >&2
    return 2
  }
  export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$PATH"
  hash -r
}

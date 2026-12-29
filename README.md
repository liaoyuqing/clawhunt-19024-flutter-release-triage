# Shopper Release Triage — Flutter mobile deployment troubleshooting task

A self-contained benchmark task built on the real open-source Flutter
`provider_shopper` app (flutter/samples, pinned commit `66ab725`). The Dart
business code works and its widget tests are green, but the Android release
pipeline is broken in several realistic ways. The solver must repair the
release chain without touching the business tests.

## Repository layout

| Path | Purpose |
| --- | --- |
| `app/` | Flutter app (Dart UI, Android host, release build config, tests) |
| `ci/` | `build.sh` (release/debug APKs), `keystore.sh` (throwaway signing material), `env.sh` |
| `task/` | Task statement, metadata and acceptance mapping |
| `verifier/` | Independent 20-check grader (Python 3, no third-party packages) |
| `solution/` | Reference fix A and an independent alternative fix B |
| `mutants/` | Partial / evasive fixes used to prove the verifier rejects them |
| `evidence/` | Real command logs captured while validating the task |
| `SOURCES.md`, `sources.csv` | Provenance, licenses and authorization notes |

## Environment

- Flutter 3.24.5 (Dart 3.5.4), JDK 17, Android SDK platform 34,
  build-tools 34.0.0, Gradle 8.3 wrapper, AGP 8.1.0, Kotlin 1.8.22.
- No emulator, device or Docker daemon is required: grading inspects the
  real APKs produced by the Flutter/Gradle toolchain (signatures, merged
  manifest, compiled resources, native libraries, R8 output) and runs the
  Dart unit/widget tests plus `flutter analyze`.
- On Windows, Gradle rejects project paths containing non-ASCII characters.
  Map the checkout to an ASCII drive before building, for example:
  `subst Y: E:\path\to\checkout`, then run every command from `Y:\`.
  `app/android/gradle.properties` already sets `android.overridePathCheck=true`
  for the AGP path check; the Flutter AOT compiler still needs the ASCII
  checkout path.
- Set `ANDROID_HOME` (or `ANDROID_SDK_ROOT`) and `JAVA_HOME`; put Flutter
  on `PATH` or set `FLUTTER_ROOT`.
- Gradle 8.3 and Maven artifacts are downloaded on the first build. An
  offline runner can pre-seed `~/.gradle` and the pub cache.

## Quick start

```bash
export ANDROID_HOME=/path/to/android-sdk
export JAVA_HOME=/path/to/jdk-17
export PATH="$FLUTTER_ROOT/bin:$PATH"

bash ci/build.sh release     # staging + prod release APKs
bash ci/build.sh debug       # staging debug APK (x86_64 emulator target)
python verifier/verify.py    # 20 checks; exit 0 only for 20/20
```

The baseline is expected to fail the verifier; `solution/solve.sh` applies
reference fix A and must score 20/20. `solution/alt_b.sh` applies an
independently written fix B that must also score 20/20. Mutants under
`mutants/` each score below 20.

## Baseline symptoms

1. Release APKs are signed with the Android debug key instead of a release key.
2. Flavor resources never override the launcher label, and the CI environment
   map bakes the production API URL into the staging APK (and vice versa).
3. Release builds pass a single ABI target, so the x86_64 emulator image cannot
   install the APK; the debug APK's cleartext policy blocks the local dispatch
   endpoint and the release manifest lacks the INTERNET permission.
4. R8 is enabled but the Gson session model is not kept, so release builds
   lose the reflective session model (instantiation or JSON keys fail).
5. The app-link intent filter uses plain http, a www host, and lacks the
   browsable/auto-verify flags required for `https://shopper.example/orders/<id>`.

## Provenance

Upstream files keep their BSD-3-Clause headers and the repository ships the
upstream `LICENSE`. See `SOURCES.md` for the pinned commit, licenses and the
scope of task-authored changes.

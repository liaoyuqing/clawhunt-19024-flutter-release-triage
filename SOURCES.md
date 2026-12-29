# Sources, licenses and authorization

## Upstream baseline

- Project: `flutter/samples`, app `provider_shopper`
  (<https://github.com/flutter/samples/tree/66ab725924cbcbcb6af3d8902dbc8da75a08df86/provider_shopper>).
- Pinned commit: `66ab725924cbcbcb6af3d8902dbc8da75a08df86` (2024-11-22,
  "Remove io sample (#2490)").
- License: BSD-3-Clause; the full text is in `LICENSE`, copyright the Flutter
  Authors. Original source headers are preserved.
- Files reused: `lib/main.dart`, `lib/common/theme.dart`, `lib/models/{cart,catalog}.dart`,
  `lib/screens/{cart,catalog,login}.dart`, the four original widget tests,
  Android resources/launcher icons, and the Corben Bold font asset.
- Android/Gradle boilerplate follows the Flutter 3.24.5 app template.

## Task-authored changes (MIT, see LICENSE-TASK.md)

- Rebranding/build harness: Android Gradle config (flavors, minify, signing
  wiring, network security config, manifest, deep-link filter, Gson
  dependency), `ci/` scripts and the throwaway keystore generator.
- Kotlin host bridge `MainActivity.kt` (session persistence via Gson) and the
  Dart equivalents `lib/config/app_config.dart`, `lib/models/order.dart`,
  `lib/services/{order_repository,session_store}.dart`, `lib/screens/order.dart`.
- Added tests under `app/test/`; added `/orders/:id` route.
- Verifier, solutions, mutants, evidence and documentation.
- Deliberately injected deployment defects (see README).

## Runtime dependencies

| Component | Version | License / terms | Use |
| --- | --- | --- | --- |
| Flutter SDK | 3.24.5 | BSD-3-Clause | Build tool and framework |
| Dart SDK | 3.5.4 (bundled) | BSD-3-Clause | Language runtime |
| Android SDK | platform 34, build-tools 34.0.0 | Apache-2.0 / Android SDK terms | Compile, sign, inspect APKs |
| Gradle | 8.3 (wrapper) | Apache-2.0 | Build orchestration |
| Android Gradle Plugin | 8.1.0 | Apache-2.0 | Android build |
| Kotlin | 1.8.22 | Apache-2.0 | Android host language |
| Gson | 2.10.1 | Apache-2.0 | Session JSON in Kotlin host |
| provider | 6.1.6 (pub lock) | MIT | Dart state management |
| go_router | 14.8.1 (pub lock) | BSD-3-Clause | Dart routing, deep links |
| flutter_lints | 4.0.0 | BSD-3-Clause | Static analysis rules |
| Corben Bold font | upstream sample asset | SIL OFL 1.1 (see `app/fonts/Corben/OFL.txt`) | Login heading typeface |

Exact resolved Dart versions are recorded in `app/pubspec.lock`.

## Data and authorization

- No production data, real customer records, personal data or live credentials
  are included. The login screen is the upstream demo form; the session sample
  payload is synthetic (`demo-courier`).
- The throwaway release signing keystore and its passwords are generated
  locally by `ci/keystore.sh` with random values and are gitignored. Nothing
  in this repository contains a real key, token, or password.
- The upstream BSD-3-Clause and MIT authorizations permit use, modification,
  redistribution, and inclusion in AI model training and evaluation datasets,
  subject to retaining the copyright and license notices. The task-authored
  additions are released under MIT for the same purposes.

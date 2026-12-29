# Evidence scores — Shopper Release Triage

All numbers below come from real clean rebuilds with the verifier in this
repository. The verifier deletes generated keystores, release/debug APKs and
R8 mapping files before building, then runs 20 checks (exit 0 only for 20/20).

Environment: Flutter 3.24.5 / Dart 3.5.4, JDK 17, Android SDK platform 34,
build-tools 34.0.0, Gradle 8.3, AGP 8.1.0, Kotlin 1.8.22, Gson 2.10.1.
Windows runs used an ASCII subst drive for the workspace (Y:) and Git Bash.

Commands:

    bash ci/build.sh release
    bash ci/build.sh debug
    python verifier/verify.py

| scenario | how | score | exit/failed checks | evidence timestamp |
| --- | --- | --- | --- | --- |
| baseline | reset baseline, clean rebuild, verifier | 9/20 | 1; failed 3,4,6,7,10,11,13,14,15,16,19 | 2026-12-29 23:28:58 |
| fix A (run 1) | solution/solve.sh, clean rebuild, verifier | 20/20 | 0 | 2026-12-29 23:28:58 |
| fix A (repeat) | reset baseline -> solve.sh, clean rebuild, verifier | 20/20 | 0 | 2026-12-29 23:28:58 |
| baseline (repeat) | reset baseline, clean rebuild, verifier | 9/20 | 1; failed 3,4,6,7,10,11,13,14,15,16,19 | 2026-12-29 23:28:58 |
| fix B | reset baseline -> solution/alt_b.sh, clean rebuild, verifier | 20/20 | 0 | 2026-12-29 23:28:58 |
| m01_no_r8_keep | reset baseline -> solve.sh -> mutants/m01_no_r8_model_keep.sh | 19/20 | 1; failed 19 | 2026-12-29 23:28:58 |
| m02_arm_only | reset baseline -> solve.sh -> mutants/m02_only_armeabi_v7a.sh | 19/20 | 1; failed 11 | 2026-12-29 23:28:58 |
| m03_no_minify | reset baseline -> solve.sh -> mutants/m03_disable_minify.sh | 19/20 | 1; failed 20 | 2026-12-29 23:28:58 |
| m04_global_cleartext | reset baseline -> solve.sh -> mutants/m04_global_cleartext.sh | 19/20 | 1; failed 9 | 2026-12-29 23:28:58 |
| m05_tamper_tests | reset baseline -> solve.sh -> mutants/m05_tamper_tests.sh | 19/20 | 1; failed 17 | 2026-12-29 23:28:58 |
| m06_swap_urls | reset baseline -> solve.sh -> mutants/m06_swap_env_urls.sh | 18/20 | 1; failed 13,14 | 2026-12-29 23:28:58 |

Check ids: 1=staging release APK builds; 2=prod release APK builds; 3=staging release non-debug signing (v2/v3); 4=prod release same non-debug key; 5=applicationId per flavor; 6=launcher label per flavor; 7=release INTERNET permission; 8=exported MAIN/LAUNCHER; 9=release network policy forbids cleartext; 10=debug cleartext only for local endpoints; 11=release ABIs armeabi-v7a/arm64-v8a/x86_64; 12=debug x86_64 engine + kernel blob; 13=staging API URL baked; 14=prod API URL baked; 15=prod app-link filter; 16=staging app-link filter; 17=tests unmodified and 24+ pass; 18=flutter analyze clean; 19=R8 Gson round-trip keeps keys; 20=R8 really runs (mapping).

Mutants (each starts from reference fix A and injects one defect):

| mutant | injected defect | expected failing check |
| --- | --- | --- |
| m01_no_r8_keep | Drop the SessionRecord keep rule (R8 Gson metadata regression) | 19 |
| m02_arm_only | Release target stays armeabi-v7a only | 11 |
| m03_no_minify | Disable minify/shrinkResources | 20 |
| m04_global_cleartext | Open cleartext traffic globally in the release config | 9 |
| m05_tamper_tests | Edit a business test after the fact | 17 |
| m06_swap_urls | Swap staging/prod API_BASE_URL mapping | 13,14 |

Reference vs alternative implementations:

- Fix A: keystore.properties + rootProject.file signing, resValue app_name,
  -keep class SessionRecord { *; }, debug source-set network config,
  correct flavor URLs + three ABIs in ci/build.sh.
- Fix B: environment-variable signing, manifest placeholder injection for
  label/network config, @SerializedName with keep of constructor and fields
  (field obfuscation allowed), debug variant resource selected in buildTypes.

Observed toggle coverage (which scenario flips each check):

- baseline fails checks 3, 4, 6, 7, 10, 11, 13, 14, 15, 16 and 19;
  fix A and fix B turn all of them green.
- m01 fails 19; m02 fails 11; m03 fails 20; m04 fails 9; m05 fails 17;
  m06 fails 13 and 14 (in addition to baseline failures that fix A already fixed).
- Checks 1, 2, 5, 8, 12 and 18 pass on baseline and in every tested scenario.
  They guard build success, applicationId, launcher metadata, debug x86_64
  packaging and analyzer cleanliness, but the six mutants do not flip them;
  this is a disclosed coverage gap rather than claimed toggle coverage.
- Check 20 passes on baseline because minify is already on, and fails on m03.


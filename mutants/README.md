# Mutants

Each script assumes a baseline workspace, applies the reference fix A via
`solution/solve.sh`, then injects one incomplete or evasive change. The
grader is expected to return a non-zero exit code (score below 20/20) for
every mutant. Measured scores are recorded in `evidence/scores.md`.

| Script | Injected change | Expected failure |
| --- | --- | --- |
| `m01_no_r8_model_keep.sh` | Drop the SessionRecord keep rule | check 19 (R8 Gson round-trip) |
| `m02_only_armeabi_v7a.sh` | Release target stays armeabi-v7a only | check 11 (ABI coverage) |
| `m03_disable_minify.sh` | Disable minify/shrink | check 20 (R8 must really run) |
| `m04_global_cleartext.sh` | Global cleartext in the release config | check 9 (release stays encrypted) |
| `m05_tamper_tests.sh` | Edit a business test | check 17 (test integrity) |
| `m06_swap_env_urls.sh` | Swap staging/prod API URLs | checks 13 and 14 |

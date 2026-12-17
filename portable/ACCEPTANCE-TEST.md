# METRIX Portable Windows x64 — Acceptance Test Report

**Package tested:** `METRIX-Windows-x64-Portable.zip` containing top-level folder `METRIX/` with `METRIX.exe`, bundled Python 3.14.4 runtime, frozen METRIX v1 Workbench/engine/results, Standard Starter processed data, documentation and licences.

**Test date:** 17 Dec 2026 (ICT). **Test host:** Windows x64 build machine, 8 logical CPUs, 5.9 GB RAM, Python 3.14.4 in host environment for the test driver only. The extracted application was launched exclusively through `METRIX.exe` and its bundled `runtime\python.exe` (verified by process inspection); the host Python/Node was never used by the application.

**Extraction path used for the acceptance test (contains spaces):**  
`C:\Users\worap\AppData\Local\Temp\opencode\METRIX Portable Space Test 2\METRIX`

## Completion labels

| Label | Status | Evidence |
|---|---|---|
| BUILD SUCCESSFUL | **YES** | `METRIX.exe` (x64 native launcher) compiled; archive created with 3,224 files and 0 `testzip` errors; extracted size 271.1 MB; compressed archive ~123.4 MB |
| PORTABLE SMOKE TEST PASSED | **YES** | 22/22 automated acceptance checks PASS from the extracted folder (see below); initial cold launch ready in 74.1 s, warm-cache launch 21.2 s |
| OFFLINE TEST PASSED | **YES** | Application bound only to `127.0.0.1:<free-port>`; test launcher environment set invalid external HTTP/HTTPS/ALL proxies with `NO_PROXY=127.0.0.1,localhost` and all 22 checks still passed; served `index.html` contains no external `http://`/`https://` asset links; all UI/CSS/JS/Python/images/data are bundled locally |
| CLEAN ENVIRONMENT VERIFIED | **NOT CLAIMED** | The build machine has Python and Node installed. The test proves the application uses only its bundled runtime and bundled assets, but it has not been executed on a separate clean physical/virtual Windows machine with no Python/Node toolchain. Do not claim clean-machine verification beyond this report. |
| RELEASE READY | **YES (with disclosed limitations)** | Verified extracted release: launch, automatic initialisation, engine verification 12/12 vs frozen `rows.csv`, replay, evaluation gate, benchmark, export, clean shutdown; unsigned executable may trigger SmartScreen |

## Automated acceptance checks (extracted release)

| # | Check | Result | Detail |
|---:|---|---|---|
| 1 | Archive extraction | PASS | ZIP integrity `testzip=None`; 3,224 files; top-level `METRIX/` |
| 2 | Application launch | PASS | `METRIX.exe --no-browser --port <free>` started; launcher alive; server ready |
| 3 | Automatic initialisation | PASS | Frozen engine prewarmed, verified and cached without user action |
| 4 | Scientific assets available | PASS | `/api/health`: `status=ok`, `engine_ready=true`, `benchmark_available=true` |
| 5 | Primary Workbench functionality | PASS | 12 ROIs browsed; replay/step; SEM image/mask/overlay endpoints; evaluation mode; benchmark; export |
| 6 | Numerical consistency with frozen results | PASS | `/api/benchmark` primary: coverage 0.9166667 (11/12), accepted macro MAE 8.2004613 pp, pooled 8.6578537 pp, all-region 11.3151759 pp, wrong-stop 0.5833333 / 0.6111111, total cost proxy 20,552,089.6; cross-checks `policies_summary_vs_rows=true`, `summary_json_vs_rows=true` |
| 7 | Decision replay consistency | PASS | All 12 ROIs replayed through `/api/replay/full` matched frozen `rows.csv` on state/action/reason/requested/cost: 0 mismatches |
| 8 | Result export | PASS | JSON observation export 25,505 bytes with `evaluation_included=false`; opt-in evaluation export works; ZIP export 12 files including `manifest.json`, `trace.csv`, `roi_summary.csv` |
| 9 | Offline operation | PASS | No external network/CDN dependency; invalid external proxies set in launcher environment; localhost-only binding |
| 10 | Operation from path containing spaces | PASS | Acceptance extraction path contains spaces; `data_dir` resolved inside extracted folder |
| 11 | Independence from development-machine paths | PASS | `/api/health` `data_dir` points to extracted folder, not `G:`; bundled code/runtime tree contains no functional hardcoded `G:` path |
| 12 | Clean process shutdown | PASS | Terminating launcher closed TCP port and left no `portable_app.py` Python child running (Windows Job Object kill-on-close) |
| 13 | Package checksum | PASS | SHA-256 recorded in release `.sha256` file and root `SHA256SUMS.txt`; archive tested hash noted in release records |
| 14 | File manifest | PASS | `MANIFEST.csv` lists every packaged file (relative path, bytes, SHA-256, role) |
| 15 | License and third-party notices | PASS | `LICENSE`, `THIRD-PARTY-NOTICES.md`, `runtime/LICENSE.txt` (PSF), `documentation/licenses/` copies |
| 16 | Bundled runtime child process | PASS | Running child `python.exe` executable path is `<extracted>\METRIX\runtime\python.exe` |
| 17 | Static UI served | PASS | `/` returns 10,653-byte Workbench HTML; JS syntax check `node --check` exit 0 during build |
| 18 | Evaluation isolation | PASS | Pre-decision evaluation request returns 409; after final decision evaluation consistency check `true`; `se_high` image request returns 403 |
| 19 | Sequential escalation/abstain trace | PASS | `AsCast_Detail_Nital`: 2 steps, acquired `[bse_low, se_low, bse_high]`, decision ABSTAIN, reason `abstain_high_se_mask_disagree` |
| 20 | Benchmark source artefact endpoint | PASS | `/api/benchmark/source/policies_summary.csv` returns 200 with `METRIX_adaptive` |
| 21 | Extracted-archive self-check | PASS | Running bundled `runtime\python.exe application\workbench\selfcheck.py` inside extracted folder: `engine verification vs rows.csv: checked=12 matched=12 mismatches=0`; `benchmark primary: coverage=0.9167 ... accepted_macro_MAE=8.2005 pp ... all_region=11.3152 pp total_cost=20552089.6`; `SELF-CHECK: PASS` (exit 0) |
| 22 | Portable-branch test suite | PASS | `pytest workbench\tests -q` on branch `portable/windows-x64`: 32 passed, 1 warning (183 s) |

## Measured package sizes

- Compressed `METRIX-Windows-x64-Portable.zip`: **~123.4 MB** (actual final size and SHA-256 in the release `.sha256` file; adding this report changes only the documentation bytes).
- Extracted folder `METRIX/`: **~271.1 MB** (3,224 files at acceptance test).

## Runtime dependencies bundled

Python 3.14.4 embedded runtime (`runtime/`); `fastapi 0.136.1`, `starlette 1.0.0`, `uvicorn 0.47.0`, `anyio 4.13.0`, `pydantic 2.13.4`, `pydantic_core 2.46.4`, `numpy 2.4.6`, `scipy 1.17.1`, `Pillow 13.0.0`, `click 8.4.0`, `h11 0.16.0`, `idna 3.22`, `typing_extensions 4.16.0`, `annotated_types 0.8.0`, `typing_inspection 0.4.5`, `annotated_doc 0.0.7`, `colorama 0.4.6`. No Node.js, no browser engine required beyond the user's installed default browser, no installer, no admin rights.

## Known limitations / not tested

- Executable is **unsigned**; SmartScreen may warn. Not code-signed; no install wizard or auto-updater (intentionally out of scope).
- Clean-machine compatibility without separately installed Python/Node is **not verified** on a separate clean OS image; process inspection confirms only the bundled runtime is used.
- Automatic default-browser launch is implemented (health-polling thread then `webbrowser.open`) and the acceptance test used `--no-browser` for deterministic automation; the browser-opening path was not verified by an automated UI assertion.
- Zoom/pan pointer interactions, visual layout and WCAG were validated earlier by screenshots/code review in the Workbench session, not by a new automated pointer/WCAG audit in the portable package.
- First launch fits the three frozen fold models (~74 s here) unless the cache is warm; subsequent launch 21 s. Cache stored at `%LOCALAPPDATA%\METRIX\cache`.
- No physical scale, no 95% uncertainty interval, no SE-high, no live SEM control, no external image upload, no exploratory v2 policy; outer-test exposure and retrospective nature disclosed in-app.
- Portable app is a distribution of the validated Workbench; it does not replace the mandatory notebooks or scientific research ZIP.

## Raw acceptance artefacts (outside the archive, in release folder)

- `portable-acceptance.json` — machine-readable 22/22 checks result
- `portable-selfcheck-extracted.log` — full extracted self-check output
- `run_acceptance.py` — reproducible acceptance test script (test driver only)
- `METRIX-Windows-x64-Portable.sha256` — final archive SHA-256

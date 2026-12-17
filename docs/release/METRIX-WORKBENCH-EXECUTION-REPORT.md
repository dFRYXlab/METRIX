# METRIX Workbench — Actual Execution and Environment Comparison Report

**Version:** Workbench 1.0.0, scientific engine `metrix-reliable-sem v0.1.0 · frozen METRIX v1 (policy METRIX_adaptive, otsu, T=0.70)`; portable release SHA-256 `4b12373faf3ede7d8490293e70d917acd67122fbcb1821a3a4bcbb2efc1a2311` (123,429,659 bytes).
**Test window:** 17 Dec 2026 23:54 ICT to 18 Dec 2026 00:52 ICT. **Report compiled:** 2026-12-18 00:55 ICT.
**Overall status:** **VERIFIED — PASS** Environment A 12/12 checks, Environment B 14/14 checks. No critical application defect found; no scientific discrepancy.

## 1. Scope and test conditions
METRIX was executed as a real interactive local application, not as a static report. Both environments loaded the authorized Standard Starter processed data (3 specimens × 4 ROIs = 12 ROIs, 48 registered views), fit/verified the three specimen-held-out frozen v1 fold models, replayed sequential decisions, computed benchmark metrics, exposed retrospective evaluation only after final decisions, and exported real state JSON/ZIP with SEM images, masks and overlays.
- **Environment A (development):** existing Windows machine with system Python 3.14.4; command `C:\Python314\python.exe G:\michack3-wb\workbench\serve.py --host 127.0.0.1 --port 8771 --data-dir G:\michack3-work\data\processed --results-dir G:\michack3-wb\results --refit`. It uses development repo source, system-installed Python packages and frozen results; no permanent environment variables were modified.
- **Environment B (isolated runtime):** the verified portable ZIP was freshly extracted with Python zipfile to `G:\michack-portable-overnight\METRIX ENV B Isolated\fresh` (path contains spaces; 3,225 archive entries; 271.1 MB extracted). Launched `...\fresh\METRIX\METRIX.exe --no-browser --port 8772` from an isolated process environment with `PATH=C:\Windows\System32;C:\Windows`, `TEMP/TMP/LOCALAPPDATA/APPDATA` redirected inside the test output folder, fresh `METRIX_CACHE_DIR`, and `PYTHONPATH`, `PYTHONHOME`, `NODE_PATH`, `VIRTUAL_ENV` absent. HTTP/HTTPS/ALL_PROXY were set to dead loopback `127.0.0.1:9` with `NO_PROXY=127.0.0.1,localhost`. No Node.js is required or invoked. The dev toolchain was not on PATH; no software was uninstalled, moved or disabled.
- **Important distinction:** Environment B is a restricted-PATH, bundled-runtime isolation test on the same Windows computer, not a separate clean physical/virtual machine. A clean-machine label is NOT claimed. The executable remains unsigned; SmartScreen may warn interactive downloaders.

## 2. Actual commands and reproducible harness
```powershell
# Environment A
C:\Python314\python.exe G:\michack3-wb\workbench\serve.py --host 127.0.0.1 --port 8771 --data-dir G:\michack3-work\data\processed --results-dir G:\michack3-wb\results --refit

# Environment B (fresh extraction already performed)
G:\michack-portable-overnight\METRIX ENV B Isolated\fresh\METRIX\METRIX.exe --no-browser --port 8772

# Harness (restricted env created internally for isolated mode)
C:\Python314\python.exe -X utf8 scripts\metrix_exec_harness.py --mode dev --port 8771 --out-dir <out> --refit
C:\Python314\python.exe -X utf8 scripts\metrix_exec_harness.py --mode isolated --port 8772 --out-dir <out> --extracted "<fresh extracted METRIX folder>"
# GUI capture
node scripts\gui_capture.mjs http://127.0.0.1:8771 <screenshots>\METRIX-ENV-A metrix
```
The harness source is in `scripts\metrix_exec_harness.py`; per-environment raw JSON reports are in each `...-ENV-*` folder and copied into `WORKBENCH-TEST-LOGS\`; stdout logs are `WORKBENCH-TEST-LOGS\metrix-envA-harness-final.log` and `metrix-envB-harness-final.log` (plus earlier cold-run logs). Chrome headless captures used real rendered UI at 1920×1080; computer-control OS clicks were performed through OpenCode computer-use tools as documented below.

## 3. Verification results (actual)
| Check | Environment A | Environment B |
|---|---|---|
| Application launch & health (`/api/health`: status ok, engine_ready true) | PASS, cold 22.62 s first run / 39.637 s confirmation rerun | PASS, cold 47.495 s fresh cache; warm-cache rerun 12.633 s |
| Dataset & frozen meta (12 ROIs, METRIX_adaptive, T=0.70) | PASS, engine label verified | PASS; data_dir/results_dir inside extracted folder |
| Benchmark numerical consistency + source CSV export | PASS, 0 mismatches; CSV 5,367 bytes SHA-256 `a670f4e4…ff5ce` | PASS, 0 mismatches; identical CSV SHA-256 |
| Stepwise replay all 12 ROIs vs frozen `rows.csv` | PASS 12/12 (2.429 s first / 2.618 s rerun) | PASS 12/12 (1.775 s) |
| Nital sequential REQUEST→ABSTAIN after bse_low,se_low,bse_high | PASS; cost proxy 11,114,905.6; reason `abstain_high_se_mask_disagree` | PASS; identical decision, requested views, reason and cost |
| Evaluation isolation | PASS: HTTP 409 before final decision; HTTP 200 consistent after final decision | PASS: same |
| Acquired images/mask/overlay & unacquired `se_high` guard | PASS: PNGs 200; overlay 200; `se_high` HTTP 403 | PASS: same |
| Observation JSON export (no evaluation leak) | PASS, 25,061 bytes, `evaluation_included=false` | PASS, 25,397 bytes, same |
| Evaluation JSON opt-in | PASS, 36,432 bytes, `evaluation_included=true` | PASS, 36,768 bytes, same |
| Observation ZIP export with real assets | PASS, 12 files incl. manifest.json, trace.csv, roi_summary.csv, observation/mask/overlay PNGs; extracted and opened | PASS, 12 files; extracted and opened |
| Restricted env/bundled runtime verification | n/a development environment | PASS via live runtime-evidence.json: child PID 3476 `...\fresh\METRIX\runtime\python.exe`, parent 23416 `...\fresh\METRIX\METRIX.exe`; env PATH minimal, Python/Node/VIRTUAL_ENV vars absent |
| Clean shutdown | PASS: server terminated, port 8771 closed | PASS: launcher terminated, Job Object killed child, port 8772 closed |
| **Final** | **PASS 12/12 — VERIFIED** | **PASS 14/14 — VERIFIED** |

### Canonical numerical outputs (identical both environments)
Accepted coverage 11/12 = 0.9166666666666666; accepted macro MAE 8.200461334652372 pp; pooled accepted MAE 8.657853711735118 pp; all-region macro MAE 11.315175890922546 pp; accepted macro IoU 0.5209020509828342; total cost proxy 20,552,089.6; wrong-stop fraction of all 0.5833333333333334; wrong-stop fraction of accepted macro 0.611111111111111. The 12 replay rows matched frozen action, reason, requested views and cumulative cost with tolerance 1e-9. These remain retrospective/post-hoc values because the outer test was exposed before freeze.

## 4. Real GUI interaction and screenshot evidence
- **METRIX Environment A (visible Chrome window, OpenCode computer-control SendInput):** after scrolling the live app, a real cursor click on **Start replay** changed URL/state from `ready` to `replay=0`, state `awaiting_se_low`, BSE-low acquired, cost 314,572.8. A foreground click on **Step: acquire SE-low + Stage-1 gate** changed to `replay=1`, state `awaiting_bse_high`, decision **REQUEST**, cost 629,145.6. A final click on **Step: acquire BSE-high + Stage-2 gate** produced final **ABSTAIN**, state `decided`, cost proxy **11,114,905.6**. Desktop evidence: `WORKBENCH-TEST-SCREENSHOTS\METRIX-ENV-A\computer_use_gui_step1_awaiting_se_low.png`, `...step2_request_bse_high.png`, `...step3_final_abstain.png`.
- **Programmatic real-browser GUI runs (headless Chrome CDP at 1920×1080):** both A and B folders contain 12 PNGs covering launch ready, Step 1/2/3, evaluation on after final decision, Benchmark top and scrolled charts, Dataset & ROIs, Methods & disclosures, accepted AsCast_Detail_Vilella overview, zoom-in interaction, zoom reset and Next-ROI interaction, plus `gui-capture-log.json`. Contact sheets `contact-sheet-1.jpg` / `contact-sheet-2.jpg` were visually inspected: UI rendered correctly with real SEM images/overlays; no blank/broken panels, no clipping observed in tested views.
- **Evaluation timing:** the screenshot sequence confirms evaluation data appears only after final decision; API independently returns 409 before and 200 after with consistency check true.

## 5. Environment comparison
| Metric | Environment A — existing development runtime | Environment B — isolated packaged runtime |
| Application launch | PASS — local server launched from source with system Python 3.14.4 workbench\serve.py | PASS — freshly extracted verified portable v1.0 ZIP (123,429,659 bytes) launched via METRIX.exe from path with spaces |
| Cold-start duration | 22.62 s first clean cold run; 39.637 s confirmation rerun with --refit (cache bypassed) | 47.495 s cold run with fresh cache; 12.633 s warm-cache rerun |
| Dataset loading duration | 0.0083 s first run; 0.0182 s rerun to GET /api/rois; /api/meta 0.0054–0.0097 s | 0.0166 s GET /api/rois; /api/meta 0.0092 s; bundled processed data under extracted app |
| Scientific processing duration | All 12 ROIs stepwise replay 2.429 s first run; 2.618 s rerun. Benchmark API 0.017–0.0287 s. Evaluation blocked pre-decision then allowed post-decision. | All 12 ROIs stepwise replay 1.775 s. Benchmark API 0.0198 s. Evaluation blocked pre-decision (409) then allowed post-decision (200 consistent). |
| Total workflow duration | 28.138 s first run; 45.593 s confirmation rerun (launch + dataset + benchmark + all-12 replay + exports) | 52.213 s cold run; 17.318 s warm-cache rerun |
| Report export duration | 3.0637 s first run; 3.2916 s rerun for observation JSON + evaluation JSON + observation ZIP (12 files) | 2.906 s for observation JSON + evaluation JSON + observation ZIP (12 files) |
| CPU usage | Not captured reliably: psutil process-tree sampling in harness returned empty (instrumentation gap); app executed and shut down cleanly. | Cumulative process-tree CPU ≈30.03 s recorded at live follow-up (23.14 s user + 6.66 s system for bundled Python; plus launcher 0.23 s); includes startup fold fitting. Instantaneous CPU % not sampled. |
| Peak RAM usage | Not captured reliably (same harness instrumentation gap). | Peak working set sum ≈355.9 MB (bundled Python 340.6 MB + launcher 15.3 MB); post-workflow RSS 18.0 MB (Python 15.3 MB + launcher 2.7 MB). |
| Runtime executable paths | C:\Python314\python.exe (Python 3.14.4) running G:\michack3-wb\workbench\serve.py; code from G:\michack3-wb; data G:\michack3-work\data\processed; results G:\michack3-wb\results. | G:\michack-portable-overnight\METRIX ENV B Isolated\fresh\METRIX\METRIX.exe (PID 23416) → bundled child PID 3476: ...\fresh\METRIX\runtime\python.exe -X utf8 ...\fresh\METRIX\application\workbench\portable_app.py --no-browser --port 8772. Both executable paths inside extracted folder. |
| External dependencies | System Python 3.14.4 + installed repo dependencies (FastAPI/uvicorn/numpy/scipy/Pillow etc.); source repo and frozen results on G:. No network/CDN calls; localhost only. | None outside extracted bundle. Restricted process environment: PATH=C:\Windows\System32;C:\Windows; PYTHONPATH/PYTHONHOME/NODE_PATH/VIRTUAL_ENV absent; bundled Python 3.14.4 and pinned site-packages used; Node not required; external HTTP/HTTPS/ALL_PROXY pointed to dead 127.0.0.1:9 while NO_PROXY=127.0.0.1,localhost; UI served offline. |
| Scientific numerical outputs | Benchmark key checks match canonical exactly (0 mismatches): coverage 11/12, accepted macro MAE 8.200461334652372 pp, pooled 8.657853711735118 pp, all-region 11.315175890922546 pp, cost 20,552,089.6, wrong-stop/all 0.5833333333333334, wrong-stop/accepted 0.611111111111111. Replay decisions/requested/cost 12/12 matched frozen rows. Nital sequence ended ABSTAIN after bse_low,se_low,bse_high; cost proxy 11,114,905.6. | Identical canonical values and 12/12 replay match; Nital sequence same REQUEST→ABSTAIN, cost proxy 11,114,905.6. Benchmark CSV SHA-256 a670f4e4fbf77d83a2fb97fe417bd1449c5bf2559342f827c19182462d0ff5ce same as Env A. No scientific discrepancy. |
| Exported files | Saved in WORKBENCH-EXPORTED-RESULTS\METRIX-ENV-A-DEV: benchmark.json, benchmark_policies_summary.csv, replay_all_12_states.json, AsCast_Detail_Nital_observation.json (25,061 B), _evaluation.json (36,432 B), _observation.zip (12 files), extracted ZIP, real SEM PNGs/mask overlays. | Saved in WORKBENCH-EXPORTED-RESULTS\METRIX-ENV-B-ISOLATED: same set; observation JSON 25,397 B, evaluation JSON 36,768 B, ZIP 12 files incl. manifest.json, trace.csv, roi_summary.csv, observations/masks/overlays PNGs; extracted and opened. |
| Errors and warnings | Harness bug (one http helper unpack) fixed before successful runs; application checks 12/12 PASS, no app errors. No runtime-fatal warnings. | Initial process-sampling instrumentation gap corrected via live process_iter follow-up (runtime-evidence.json); application checks 14/14 PASS, no app errors. Unsigned executable may trigger SmartScreen on interactive download; CLI launch not blocked. |
| Final execution status | VERIFIED — PASS 12/12 checks; real GUI interaction completed full Start→Step→REQUEST→Step→ABSTAIN; 12 browser screenshots + 3 desktop screenshots. | VERIFIED — PASS 14/14 checks; full API execution, exports, restricted environment, clean Job Object shutdown (port 8772 closed, child gone); 12 browser screenshots. |

## 6. Issues, corrections and limitations
- Two harness-only bugs were found and corrected before final runs: `http()` returned four values while one line unpacked three; psutil process sampling inside the harness returned empty. The first was fixed; the second was corrected by an independent live `process_iter` follow-up saved in `METRIX-ENV-B-ISOLATED\runtime-evidence.json` for the same PIDs. These are test-harness instrumentation issues, not application defects.
- **Resource limitation:** CPU/RAM for Environment A and cold-start RSS for Environment B were not captured reliably because of the sampling gap. Environment B post-workflow RSS (18.0 MB) and peak working set (355.9 MB) are recorded from the live follow-up; they are RSS/working-set memory, not a formal peak-memory benchmark. Only one cold + one warm launch per environment were measured; directive's optional three-run median was not performed because complete functional verification was prioritized. Timings vary with machine load (Env A cold 22.62 vs 39.637 s; both passed).
- No clean physical/virtual Windows machine was available/tested; Windows Sandbox was not enabled because that requires system changes/restart and was prohibited. Restricted-PATH Environment B is the strongest isolation actually performed.
- The app is unsigned; SmartScreen warning was not encountered in CLI/headless launches and is disclosed for interactive use.
- No frozen scientific code, benchmark values or validated outputs were modified. No new UI polish was applied; the tested release is the previously validated v1.0 portable ZIP. Any post-overnight UI polish would require a new package and fresh extracted-ZIP acceptance test.

## 7. Evidence inventory
- Raw execution reports: `METRIX-ENV-A-DEV\execution-report.json`, `METRIX-ENV-A-DEV\execution-report-firstrun-22.6s.json`, `METRIX-ENV-B-ISOLATED\execution-report.json`, `...\runtime-evidence.json`, `...\execution-report-warmcache-rerun.json`.
- Logs: `WORKBENCH-TEST-LOGS\metrix-envA-*.log`, `metrix-envB-*.log`, `metrix-dom-inspect.json`, copied raw JSON reports.
- Exports: `WORKBENCH-EXPORTED-RESULTS\METRIX-ENV-A-DEV` and `METRIX-ENV-B-ISOLATED` (JSON, ZIP, extracted real PNGs/CSV/HTML).
- Screenshots: `WORKBENCH-TEST-SCREENSHOTS\METRIX-ENV-A` (12 browser + 3 desktop) and `METRIX-ENV-B` (12 browser + 2 contact sheets).

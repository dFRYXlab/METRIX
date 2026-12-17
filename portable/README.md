# METRIX — Portable Windows x64 Workbench (offline)

**METRIX — Cost-Aware Sequential SEM Metrology for Eutectic Carbide Quantification: Evaluating Detector Utility and Stopping Reliability**  
Challenge 3.19 “Know When to Stop” · dFRYX LAB · Microscopy Hackathon 3

This is the **same validated interactive scientific Workbench** already merged in `dFRYXlab/METRIX` (`workbench/`, commit `d9e1d9b`), packaged with its own Python runtime and frozen scientific data so that it runs on Windows x64 without installing Python, Node.js, an installer, or using the internet. Portable packaging changes **how the Workbench is distributed**, not its scientific scope or interactive capabilities.

## Quick start

1. Extract `METRIX-Windows-x64-Portable.zip` into a normal writable folder (paths with spaces are supported; do not run from inside the ZIP).
2. Double-click **`METRIX.exe`**.
3. Keep the console window open while using METRIX. Your default browser opens `http://127.0.0.1:<free-port>/` automatically.
4. Close the console window (or press `Ctrl+C`) to stop the local server cleanly. The launcher uses a Windows Job Object so the bundled Python process is terminated when the window closes.

The application binds only to `127.0.0.1` (localhost). No account, API key, network connection, administrator privilege, or external CDN is needed.

First launch may take about 30–90 s while the three frozen specimen-held-out fold models are fitted and verified against `results/v1_outer/rows.csv` (reported: `frozen rows matched 12/12`, `mismatches=0`). Fitted parameters are cached in `%LOCALAPPDATA%\METRIX\cache\fold_models_v1.pkl`; later launches are faster. Passing `--refit` or `--no-cache` to `METRIX.exe` bypasses/refits the cache.

## Preserved interactive Workbench capabilities

The full validated Workbench is present and interactive (not a static dashboard or benchmark viewer):

- **Dataset & ROI browser:** 3 specimens × 4 standard ROIs = 12 ROIs; held-out fold, training specimens, recomputed fold SE offset, crop dimensions, dwell, file ids, per-view cost proxy.
- **SEM observation viewer:** acquired-only views (BSE-low, SE-low, eventually BSE-high), detector/dwell/file id, zoom/pan, approximate pixel dimensions; `se_high` is not part of frozen v1 and is unavailable.
- **Measurement & segmentation overlay:** live frozen-engine fused fraction and real Otsu mask overlay; explicit distinction between fused fraction and displayed BSE mask area.
- **Reliability indicators:** stage-specific D_low = 1 − IoU(BSE-low, SE-low), later D_high, fractions, gate values; labelled mask disagreement, not an error probability or confidence interval.
- **Acquisition replay:** server-side sequential state machine, Start / Step / Replay all / Reset; ACCEPT, REQUEST or ABSTAIN with engine reason codes and real cost proxy.
- **Decision trace:** per-step observation, evidence, decision, step/cumulative cost; evaluation-only column stays off by default.
- **Evaluation mode (retrospective, opt-in after decision is final):** reference mask/fraction, error, wrong-stop flag, IoU, counterfactual candidates and frozen controls; never fed back into decisions.
- **Benchmark:** frozen `results/v1_outer` artefacts, 8 KPI cards, per-specimen table, functional SVG charts, threshold sensitivity, random budget sweep, cross-checks and disclosures.
- **Export:** actual selected state as JSON or ZIP with trace, ROI summary, acquired PNGs, masks, overlays and provenance; evaluation files only if explicitly requested after a decision.
- **Methods & disclosures:** engine version, definitions, N/A items, outer-test exposure, unequal-coverage disclosure, limitations and launch notes.

Scientific engine label displayed by the app: `metrix-reliable-sem v0.1.0 · frozen METRIX v1 (policy METRIX_adaptive, method otsu, T = 0.70)`.

## What is bundled

```
METRIX/
  METRIX.exe                      native launcher (compiled from portable/Launcher.cs, x64)
  runtime/                        Python 3.14.4 embedded (python.exe + stdlib + dependencies)
  application/
    workbench/                    validated Workbench code + portable_app.py + static UI
    src/reliable_sem/             frozen METRIX v1 scientific engine
    scripts/run_outer.py          frozen control decisions used by Evaluation mode (read-only)
    results/                      frozen v1 + supplementary outputs (read-only)
    pyproject.toml, LICENSE
  data/processed/                 Standard Starter processed data (index.json, images/, labels/)
  documentation/                  licenses, third-party notices, acceptance test report
  README.md, LICENSE, THIRD-PARTY-NOTICES.md
```

Runtime dependencies bundled in `runtime/Lib/site-packages` (versions pinned to the validated environment): fastapi 0.136.1, starlette 1.0.0, uvicorn 0.47.0, anyio 4.13.0, pydantic 2.13.4, pydantic_core 2.46.4, numpy 2.4.6, scipy 1.17.1, Pillow 13.0.0, click 8.4.0, h11 0.16.0, idna 3.22, typing_extensions 4.16.0, annotated_types 0.8.0, typing_inspection 0.4.5, annotated_doc 0.0.7, colorama 0.4.6.

No physical scale is verified for the processed crops, so no scale bar is shown. Cost is a dwell-based proxy, not measured acquisition time or electron dose. Outer test was previously exposed: all benchmark/evaluation numbers are retrospective/post-hoc.

## Source changes in the portable branch

Relative to the validated `main` (`d9e1d9b`), the `portable/windows-x64` branch adds only packaging/path plumbing; scientific logic and frozen results are untouched:

- `workbench/portable_app.py` — launcher: resolves bundled paths, sets a writable cache directory, prewarms the frozen engine, starts localhost uvicorn on a free port, opens the browser when ready.
- `workbench/engine_adapter.py` — default data path is repo-relative (`<repo>/data/processed`), optional `METRIX_CACHE_DIR` override; no hardcoded drive paths.
- `workbench/serve.py` — help text updated for the relative default data path.
- `workbench/static/app.js` — Methods & disclosures launch note mentions `METRIX.exe`.
- `portable/Launcher.cs` — console launcher that runs the bundled runtime and assigns it to a kill-on-close Job Object.

## Safety and limitations

- The executable is **unsigned**; Windows SmartScreen may warn on first launch. Choose “Run anyway” only if you obtained the ZIP from the authorized METRIX release and the SHA-256 matches the release checksum.
- Tested on Windows x64 in the build environment and from an extracted path containing spaces, using only the bundled runtime. It has not been tested on a separate clean physical/virtual Windows machine without the development toolchain installed; do not claim clean-machine verification beyond what `documentation/PORTABLE-ACCEPTANCE-TEST.md` reports.
- No MSI installer, auto-updater, login, database, cloud service, live SEM control, arbitrary external SEM image upload, or exploratory v2 methods are included. `se_high` and physical scale remain N/A.
- Portable packaging does not replace the mandatory notebooks or scientific reproduction evidence in `G:\michack3-work` and `dFRYXlab/METRIX`.

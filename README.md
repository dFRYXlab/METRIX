# METRIX — Reliability-Aware Microstructure Analysis

**dFRYX LAB · Microscopy Hackathon 3 · Challenge 3.19 — Know When to Stop**

Can an SEM workflow tell when a microstructure measurement is reliable — and when another image would actually help?

METRIX measures the **eutectic-carbide area fraction** in high-chromium cast iron from registered SEM views, then decides whether to **accept** the measurement from a cheap detector pair or **escalate** to a high-dwell view and possibly **abstain**. The contribution is a reliability-aware metrology loop with an explainable per-region decision trace, evaluated under specimen-held-out folds against fixed acquisitions and equal-cost random escalation.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dFRYXlab/METRIX/blob/main/notebooks/01_getting_started.ipynb)

## Headline result (frozen METRIX v1, Standard Starter data)

Frozen protocol: [`docs/v1-freeze.md`](docs/v1-freeze.md). Full tables, traces and sensitivity: [`docs/METRIX-v1-results.md`](docs/METRIX-v1-results.md). **2-page project documentation:** [`docs/PROJECT-SUMMARY.pdf`](docs/PROJECT-SUMMARY.pdf) ([Markdown source](docs/PROJECT-SUMMARY.md)). **Presentation:** [`docs/METRIX-Presentation.pdf`](docs/METRIX-Presentation.pdf) ([PowerPoint](docs/METRIX-Presentation.pptx)). Figures (all in `results/v1_outer/`): `error_cost_coverage.png`, `decision_trace.png`, `segmentation_overlays.png`, `risk_coverage.png`, `per_specimen_performance.png`, and `decision_trace_examples.png`.

| Policy | Coverage | Accepted MAE (pp) | IoU | Wrong-stop / all | Wrong-stop / accepted | Total cost proxy |
|---|---:|---:|---:|---:|---:|---:|
| Training mean (control) | 1.00 | 14.26 | — | 1.00 | 1.00 | 5,033,165 |
| Always low BSE | 1.00 | 15.67 | 0.480 | 0.75 | 0.75 | 5,033,165 |
| Always high BSE | 1.00 | 14.41 | 0.566 | 0.67 | 0.67 | 130,862,285 |
| METRIX pair (`bse_low + se_low`, fused) | 1.00 | 11.30 | 0.480 | 0.67 | 0.67 | 10,066,330 |
| Equal-cost random escalation (20 seeds) | 1.00 | 11.27 ± 0.06 | 0.487 | 0.67 | 0.67 | 20,552,090 |
| **METRIX adaptive (frozen primary, T = 0.70)** | **0.92** | **8.20** | **0.521** | **0.58** | **0.61** | **20,552,090** |

- **Positive finding:** adding the cheap complementary `se_low` view plus a single training-fitted additive SE offset is far more cost-effective than escalating to high-dwell BSE. Total cost is 7.7% of always-high.
- **Adaptive gate:** on the frozen outer run it escalates exactly one region (`AsCast_Detail_Nital`, mask disagreement `D = 0.925`) and correctly abstains after high-dwell confirmation (`D_high = 0.924`), avoiding a ~40 pp accepted error at 15.7% of always-high cost.
- **Negative / weak-gate finding:** the gate misses systematic specimen-level bias. On `Q980_9h_AC` all four accepted regions exceed the 5 pp tolerance. Wrong-stop remains 0.61 of accepted regions. This is **not** a solved reliability model; it is an honest mixed result with a transparent negative result included.
- **No LLM in the results:** METRIX v1 is deterministic, API-key-free, and spent **$0** on Claude or any paid API. See [`docs/AGENT-EXECUTION-LOG.md`](docs/AGENT-EXECUTION-LOG.md).

> **Outer-test exposure disclosure.** An earlier evaluator-only diagnostic (`scripts/diagnose_views.py`) printed outer-test view predictions and labels for all 12 ROIs. The outer test is therefore **not pristine**. T = 0.70 and all modeling choices were fixed on training-only inner validation before the frozen outer run, but the team had seen outer summaries. Treat these numbers as retrospective validation, not pristine held-out confirmation.

## Method in one minute

1. **Image-only normalization + Otsu segmentation** per view; bright/dark polarity is fitted on training masks only (all views select dark carbide).
2. **Calibration:** `bse_low` and `bse_high` fractions are used raw; `se_low` gets a single additive offset fitted on cross-fitted training-specimen records only (outer-fold offsets: −26.0 / −23.0 / −17.8 pp).
3. **Stage 1 — cheap pair:** always acquire `bse_low` + `se_low`, fuse their fractions by the mean, and compute cross-detector mask disagreement `D = 1 − IoU(mask_bse, mask_se)`.
4. **Decision:** if `D ≤ T` (T = 0.70), stop and accept. Otherwise acquire `bse_high`, fuse `bse_high` with calibrated `se_low`, accept only if `D_high ≤ T`; otherwise **abstain**. The decision uses no labels; the evaluator reads labels only after the decision.
5. **Controls:** training mean, fixed low/high BSE, starter fitted/quality-gate/abstention baselines, random upgrades at equal cost (seeds 0–19), budget sweep, full threshold sensitivity 0.50–0.95.

## Reproduce

Requirements: Python 3.10+, `numpy`, `scipy`, `Pillow`, `openpyxl`, `matplotlib`; `pytest` for tests. The commands below use bash syntax for `PYTHONPATH`; in PowerShell set `$env:PYTHONPATH = "src"` once instead.

```bash
git clone https://github.com/dFRYXlab/METRIX.git
cd METRIX
pip install -r requirements.txt    # installs package + dev extras (pytest, jupyterlab)
export PYTHONPATH=src

# 1) Download and check only the 48 starter images (HTTP Range, ~290 MiB)
python scripts/download_data.py

# 2) Frozen METRIX v1: training-only inner validation, then one frozen outer run
python scripts/run_v1_inner.py --data data/processed --output results/v1_inner
python scripts/run_outer.py --data data/processed --output results/v1_outer

# 3) Figures
# plot_v1_results.py uses frozen tables only; plot_v1_scientific.py re-derives the frozen
# training-only fold models to draw real-crop masks and asserts every prediction/decision
# against rows.csv (no refit of methodology, no new choices, frozen outputs not modified).
python scripts/plot_v1_results.py
python scripts/plot_v1_scientific.py

# 4) Starter controls (optional; frozen copies are included under results/public*)
python scripts/run_baseline.py --data data/processed --output results/public --abstain --method otsu
```

Full test suite verified: **33 passed** (11 METRIX tests covering cost, fold guards, evidence, and decision logic + 22 existing starter tests):

```bash
python -m pytest tests -q
```

**Clean-clone verification (17 Dec 2026):** a fresh clone of this public repository at commit `c13031b` passed all 33 tests and reproduced the frozen `results/v1_outer` and `results/v1_inner` `summary.json` and all CSV files exactly from the local processed starter data (data are not tracked). Notebook 01 was executed cell-by-cell on both the synthetic demo and the real public starter subset (real segmentation, policy evaluation and plots, not just display); notebook 02 recomputed all seven policy summaries and the 20-seed equal-cost random distribution from `rows.csv`/`random_rows.csv` and matched `summary.json` to relative tolerance 1e-9. Its optional live replay (`METRIX_RUN_REPLAY=1`) refits and reruns inner + outer into a temporary directory without touching frozen outputs.

> Outputs in `results/` are frozen artifacts included for transparency; `results/` and raw/processed data are git-ignored by the starter `.gitignore`. Re-running `run_outer.py` overwrites the frozen outputs, so archive them first if you need an audit copy.

## Repository map

| Path | Contents |
|---|---|
| `src/reliable_sem/v1_final.py` | Frozen METRIX v1 estimator, calibration, evidence, policies (`FinalConfig`, `fit_final_v1`, `decide_final`) |
| `scripts/run_outer.py` | Frozen outer evaluation: fixed/pair/adaptive policies, threshold sensitivity, random equal-cost comparator, budget sweep |
| `scripts/run_v1_inner.py` | Training-only inner validation used for design selection |
| `scripts/plot_v1_results.py` | Error–cost–coverage and decision-trace figures from frozen tables |
| `scripts/plot_v1_scientific.py` | Real-crop segmentation overlays, risk–coverage curve, per-specimen performance, success/failure decision traces |
| `docs/v1-freeze.md` | Pre-outer-run freeze record and disclosure |
| `docs/METRIX-v1-results.md` | Full results tables, per-ROI decision traces, sensitivity, limitations |
| `docs/PROJECT-SUMMARY.pdf` / `.md` | Rendered 2-page project documentation and Markdown source |
| `docs/METRIX-Presentation.pptx` / `.pdf` | 11-slide presentation |
| `docs/VIDEO-SCRIPT.md`, `docs/TALLY-SUBMISSION.md` | 2:40 video script; Tally form draft answers |
| `scripts/build_presentation.py`, `scripts/build_project_summary.py` | Reproducible builders for the presentation and 2-page PDF |
| `docs/FULL-DATASET-FEASIBILITY.md` | 8-part Extended Track feasibility assessment (not adopted) |
| `docs/AGENT-EXECUTION-LOG.md` | Free-model/subagent record and Claude $0 ledger |
| `docs/LOCAL-DATASET-AUDIT.md`, `docs/baseline-results.md`, `docs/evaluation.md` | Starter dataset audit, reproduced baseline controls, evaluation protocol |
| `notebooks/01_getting_started.ipynb` | Starter walkthrough (unchanged mechanics; METRIX branding note added) |
| `notebooks/02_METRIX_v1_results.ipynb` | Frozen results summary + independent metric recomputation from rows + optional live replay |
| `data/selection.csv` | The 48 starter image IDs (3 specimens × 4 ROIs × 4 views) |

## Data, provenance and rights

- Starter code and challenge materials: MIT license (see `LICENSE`); original starter repository `DL4EM/michack3-reliable-sem`. METRIX builds on that starter in this repository under dFRYX LAB; no pre-hackathon METRIX work is claimed.
- Dataset: **CC BY 4.0**, Bachmann, Stiefel, Müller and Mücklich, *A Systematically Designed Open-Access SEM Dataset and Robustness Benchmark for Machine Learning-Based Microstructure Segmentation: A High-Chromium Cast Iron Case Study*, Zenodo v1, DOI [10.5281/zenodo.21931379](https://doi.org/10.5281/zenodo.21931379). Subsetting/cropping/derived annotations are changes; dataset rights are separate from the code license.
- **Standard Starter Evaluation only:** METRIX v1 uses exactly the 48 starter images and 12 starter anchors. The 774-image Full Dataset was inspected read-only for feasibility only; nothing from it was extracted, trained on, or tuned on. Full Dataset assessment and recommendation: [`docs/FULL-DATASET-FEASIBILITY.md`](docs/FULL-DATASET-FEASIBILITY.md).
- **Cost proxy:** `dwell_seconds × 1e6 × pixel_count` summed over distinct requested views on the 1024×1024 crop. This is a dwell-based replay cost, **not** instrument time or electron dose.
- **Limitations:** 3 specimens, 12 ROIs, roughly approximate annotations, one target class (magenta `EutecticCarbides_all`), single frozen run; results are a controlled proof of concept on recorded views, not a clinical/industrial metrology system.

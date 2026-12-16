# METRIX — Reliability-Aware Microstructure Analysis

**dFRYX LAB · Microscopy Hackathon 3 · Challenge 3.19 — Know When to Stop**

> Rendered 2-page PDF: [`PROJECT-SUMMARY.pdf`](PROJECT-SUMMARY.pdf). This Markdown file is the editable source.

**One-line pitch:** METRIX is a reliability-aware SEM metrology loop that buys a cheap cross-detector check before expensive high-dwell imaging, accepts what it can defend, abstains when detectors disagree — and reports honestly where its reliability gate still fails.

## 1. Problem and objective

Measuring eutectic-carbide area fraction in high-chromium cast iron is a simple pixel count with an unreliable tail: contrast changes with detector, dwell time, specimen state and etching, so a plausible segmentation can be systematically wrong on an unseen specimen. Challenge 3.19 asks a method to estimate the fraction, report reliability, and decide whether to **accept**, **acquire another recorded view**, or **abstain**. METRIX answers this with a controlled, specimen-held-out replay on the public HCCI starter data (3 specimens, 12 ROIs, 4 views each; 1024×1024 crops; dwell-based cost proxy).

## 2. Method (frozen before the single outer run)

1. **Image-only normalization + Otsu segmentation** for every view. Bright/dark polarity is fitted on training masks only; all four views select dark carbide below threshold.
2. **One-parameter calibration:** `bse_low` and `bse_high` fractions are used raw; `se_low` gets a single additive offset fitted on cross-fitted training-specimen records only (outer-fold offsets −26.0 / −23.0 / −17.8 pp).
3. **Stage 1 — cheap detector pair:** always acquire `bse_low + se_low` (cost 3,355,443 proxy units per 4-ROI specimen fold; 10,066,330 over all 12 ROIs = 7.7% of always-high), fuse their fractions by the mean, and compute cross-detector mask disagreement `D = 1 − IoU(mask_bse, mask_se)`.
4. **Decision:** if `D ≤ T` (frozen primary T = 0.70), stop and accept. Otherwise acquire `bse_high`, fuse `bse_high` with calibrated `se_low`, accept only if `D_high ≤ T`; otherwise **abstain**. No label enters the evidence or decision; labels are read only by the evaluator after the decision.
5. **Controls:** training mean, fixed low/high BSE, starter fitted quality-gate and abstention baselines, Otsu starter controls, equal-cost random escalation over seeds 0–19, random budget sweep, and full threshold sensitivity 0.50–0.95. All design choices, including T = 0.70, were fixed on training-only inner validation before the outer run. Two earlier candidate families (fitted thresholds and ridge risk heads) were rejected on inner validation because they overfit tiny folds.

## 3. Frozen outer results (3 specimen-held-out folds, 12 ROIs, tolerance 5 pp)

| Policy | Coverage | Accepted MAE (pp) | IoU | Wrong-stop / all | Wrong-stop / accepted | Total cost proxy |
|---|---:|---:|---:|---:|---:|---:|
| Training mean (control) | 1.00 | 14.26 | — | 1.00 | 1.00 | 5,033,165 |
| Always low BSE | 1.00 | 15.67 | 0.480 | 0.75 | 0.75 | 5,033,165 |
| Always high BSE | 1.00 | 14.41 | 0.566 | 0.67 | 0.67 | 130,862,285 |
| METRIX calibrated SE alone | 1.00 | 10.19 | 0.361 | 0.67 | 0.67 | 10,066,330 |
| METRIX pair (`bse_low + se_low`, fused) | 1.00 | 11.30 | 0.480 | 0.67 | 0.67 | 10,066,330 |
| METRIX high pair (all three views, fused) | 1.00 | 10.46 | 0.566 | 0.67 | 0.67 | 135,895,450 |
| Equal-cost random escalation (seeds 0–19) | 1.00 | 11.27 ± 0.06 | 0.487 | 0.67 | 0.67 | 20,552,090 |
| **METRIX adaptive (T = 0.70, primary)** | **0.92** | **8.20** | **0.521** | **0.58** | **0.61** | **20,552,090 (15.7%)** |

**What is genuinely positive.** Adding the cheap complementary `se_low` view plus a single training-fitted offset is far more cost-effective than escalating to high-dwell BSE: pair fusion reaches 11.30 pp at 7.7% of always-high cost, versus 15.67 pp for always-low and 14.41 pp for always-high. At equal realized cost, adaptive METRIX lowers accepted MAE to 8.20 pp and wrong-stop-of-all to 0.58 versus 11.27 pp and 0.67 for equal-cost random (which accepts all 12 ROIs).

**What is honestly weak.** The mask-disagreement gate is not a solved reliability model. It triggers on exactly one ROI — `AsCast_Detail_Nital` (D_low = 0.925) — and correctly abstains after high-dwell confirmation (D_high = 0.924), avoiding a gross ~40 pp error. But it accepts all four `Q980_9h_AC` ROIs although every one exceeds 5 pp (accepted MAE 13.11 pp on that specimen); specimen-level systematic bias is invisible to mask disagreement. Wrong-stop remains 0.61 of accepted ROIs, and with only 12 ROIs one case moves coverage by 8.3 pp. Thresholds 0.50–0.95 are reported in full: T = 0.50 escalates all ROIs for 2.07 pp at near always-high cost and 0.25 coverage; T = 0.70–0.90 form an identical plateau; T = 0.95 becomes plain pair fusion.

## 4. Decision trace explains the trade-off

For `METRIX_adaptive`, the trace records every ROI's low-BSE, raw-SE, calibrated-SE, high-BSE and reference fractions, the disagreements before and after escalation, the requested views, cumulative cost and final accept/abstain reason. Example: `AsCast_Detail_Nital` low BSE 11.0%, raw SE 58.3%, calibrated SE 32.3%, high BSE 10.7%, reference 62.0% → D_low 0.925 → acquire high → D_high 0.924 → **abstain** (reported fused estimate 21.5%, 40.5 pp error avoided as an accepted stop). The full 12-ROI table and trace figure are in `docs/METRIX-v1-results.md` and `results/v1_outer/decision_trace.png`.

## 5. Limitations, disclosure and reproducibility

- **Outer-test exposure:** an earlier evaluator-only diagnostic (`scripts/diagnose_views.py`) printed held-out predictions and labels for all 12 ROIs. The outer test is therefore **not pristine**; results are retrospective validation, not pristine held-out confirmation. T = 0.70 and all modeling choices were fixed before the frozen run.
- **Tiny benchmark:** 3 specimens, 12 ROIs, approximate masks, single frozen run; no confidence-interval or significance claims.
- **Cost proxy:** `dwell_s × 1e6 × pixels` over distinct requested views; not real instrument time or electron dose.
- **Data scope:** Standard Starter Evaluation only (48 starter images). The 774-image Full Dataset was inspected read-only for an 8-part feasibility assessment; Extended Track is **not adopted**, its alignment remains **UNCONFIRMED**, and no Extended data were extracted, trained on, or tuned on.
- **Reproducibility:** `$env:PYTHONPATH='src'`; `python scripts/run_v1_inner.py --data data/processed --output results/v1_inner`; `python scripts/run_outer.py --data data/processed --output results/v1_outer`; `python scripts/plot_v1_results.py`. Full test suite: 33 passed (11 METRIX + 22 starter). Notebooks `01_getting_started.ipynb` and `02_METRIX_v1_results.ipynb`.
- **Models and cost:** no Claude API/Code was used in v1; 0 prompts, 0 tokens, **$0 actual spend**; pipeline is deterministic and API-key-free. Free-model subagents and failures (including GLM 5.3 Flash timeout and DeepSeek 1017 transfer cap) are recorded in `docs/AGENT-EXECUTION-LOG.md`.

## 6. Why this is an outstanding contribution

METRIX delivers the required executable proof of concept plus a memorable, visually explainable reliability trace and a rigorous negative result: a cheap cross-detector pair is a strong metrology buy, but cross-detector mask disagreement alone is a weak reliability gate that misses systematic bias. That distinction — separating what extra observation buys from what a reliability signal can actually detect — is useful beyond this dataset and directly serves the challenge's central question of when a microscope has enough evidence.

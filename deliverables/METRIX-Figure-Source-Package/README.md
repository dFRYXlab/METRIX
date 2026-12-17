# METRIX — Figure Source Package

**dFRYX LAB · Microscopy Hackathon 3 · Challenge 3.19 — Know When to Stop**

Package version `METRIX-figure-source-package-1.0`. This is the canonical source package for preparing METRIX figures: full-precision raw results, plot-ready CSVs per figure/panel, real SEM image panels without text/axes, original figures, plot-generation scripts, a file-level `FIGURE-MANIFEST.csv` (298 entries) and a complete `DATA-DICTIONARY.md`.

> **Disclosure.** Supplementary/post-hoc and retrospective: outer test previously exposed (scripts/diagnose_views.py printed evaluator-only outer predictions/labels for all 12 ROIs). METRIX v1 frozen results remain immutable; Standard Starter data only (3 specimens, 12 ROIs, 48 starter images, 1024x1024 crops); Extended Dataset not used.

## Contents
- `raw/frozen_v1_outer/`, `raw/frozen_v1_inner/` — byte-identical copies of frozen METRIX v1 results (SHA256 in `raw/frozen_sha256.txt`).
- `raw/supplementary/` — all supplementary/post-hoc analysis outputs (measurement checks, boundary decomposition, specimen bias/calibration, reliability associations, per-ROI view effects, policy comparison, exact matched-cost/matched-coverage controls, strict replay trace, provenance audit, annotation-boundary sensitivity, LOSO/jackknife).
- `plot_data/` — plot-ready CSV per figure/panel, including a joined `per_roi_evidence_table.csv`.
- `originals/frozen_v1_outer_figures/` — original frozen figures (untouched).
- `originals/supplementary_figures/` — supplementary figures including `error_cost_coverage_v2.png` (label-overlap-fixed version of the frozen error–cost–coverage figure; the canonical frozen figure `results/v1_outer/error_cost_coverage.png` was NOT modified).
- `images/` — real 1024x1024 SEM crops (`sem_crops/`, 48), reference masks (12), Otsu predicted masks (48), 4-class segmentation label maps (48), XOR disagreement maps (24), reference boundary-band maps (12), and text-free 12-panel per-ROI strips (12). Counts: `{"sem_crops": 48, "reference_masks": 12, "predicted_masks": 48, "segmentation_labels": 48, "disagreement_maps": 24, "boundary_evidence": 12, "per_roi_strips": 12}`.
- `scripts/` — frozen plot scripts + supplementary plot/build/reproduction scripts.
- `FIGURE-MANIFEST.csv`, `DATA-DICTIONARY.md`, `SHA256SUMS.txt`.

## Reproduction
```powershell
$env:PYTHONPATH='src'
python scripts/supp_run_all.py          # supplementary tables -> results/supplementary (re-derives fold models, guards labels, verifies frozen rows)
python scripts/supp_plot_fixes.py       # supplementary figures -> results/supplementary/figures
python scripts/supp_build_figure_package.py  # rebuilds this package + ZIP
```
All supplementary outputs are deterministic (fixed seeds for Monte-Carlo permutation p only; exact enumeration for controls). Frozen results (`results/v1_outer/**`, `results/v1_inner/**`) are read-only and verified unchanged by SHA256.

## Key numbers (frozen v1 + supplementary)
- Frozen primary `METRIX_adaptive` (T=0.70): coverage 0.9167 (11/12), accepted MAE 8.2005 pp, accepted IoU 0.5209, wrong-stop/all 0.5833, wrong-stop/accepted 0.6111, total cost proxy 20,552,089.6 (15.7% of always-high 130,862,284.8). **All-region MAE 11.3152 pp**, approximately the always-accept pair 11.3020 pp — abstention avoids *accepting* the 40.55 pp error on `AsCast_Detail_Nital`, it does not remove that reported estimate/error.
- Post-hoc `pair_gate_immediate_abstain_no_upgrade` (no high-dwell upgrade) matches adaptive's accepted MAE/coverage/wrong-stop at half the cost (10,066,329.6 = 7.7%).
- Exact matched-cost+matched-coverage controls (144): adaptive accepted MAE percentile 0.052, all-region MAE percentile 0.708 (96/144 controls better on all-region MAE). Equal-cost random seeds 0-19 are coverage 1.00, NOT matched coverage.
- D_low reliability signal: AUROC 0.875 (exact permutation one-sided p=0.0242, two-sided 0.0485), but no-Nital AUROC 0.667 and Spearman permutation p=0.109 — real but fragile, driven partly by one gross outlier ROI out of 12. Effective n is about 3 specimens.
- Specimen bias: single training-fitted SE offset removes pooled SE bias (+22.26 pp → 0.0 pp, zero by fold-mean construction) but leaves per-specimen calibrated-SE bias −11.27 / −2.23 / +13.50 pp.
- Boundary decomposition (±2 px): only 4.8–12.3% of XOR error pixels are in the boundary band; 62–84% are exterior false positives, 11–30% interior false negatives.
- Annotation-boundary sensitivity (±1–2 px reference erosion/dilation): adaptive accepted MAE 7.51–9.66 pp (vs 8.20 original), coverage unchanged, 0–3 tolerance crossings.

## Provenance and rights
- Starter code MIT; dataset CC BY 4.0 (DOI 10.5281/zenodo.21931379). No Extended Dataset data used (HOLD / CONDITIONAL GO; no downloads/processing). No raw data beyond the 48 starter crops is included. No Claude or paid API was used to generate any result in this package.

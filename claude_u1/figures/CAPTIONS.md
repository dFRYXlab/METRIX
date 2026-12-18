# METRIX figure captions (Challenge 3.19 "Know when to stop")

All figures come from `claude_u1/make_figures.py` (run with `C:\Python314\python.exe claude_u1\make_figures.py`, optionally passing figure numbers).
Masks are recomputed with the frozen METRIX v1 fold models. Each specimen-held-out fold uses `fit_final_v1` on the other two specimens, loaded through `workbench/engine_adapter.py` (cache `workbench/.cache/fold_models_v1.pkl`), and then `model.base.predict_mask(NormalizedStore(roi, view), view)`.
Verification (`figures/verification.json`) checks the recomputed values against `results/v1_outer/rows.csv` for BSE-low, SE-low (raw), and BSE-high mask fractions, reference fractions, and BSE-low IoU (METRIX_fixed_low). The maximum absolute difference is 0.0 for every field. The engine's own row check matched 12/12 ROIs.
Image data: `G:\michack3-work\data\processed\images\<ROI>__<view>.npy`. Reference annotation: `labels\<ROI>.npy`. Dwell and crop values come from `index.json`.
Cost proxy = dwell [µs] × pixel count, summed over the requested views. It is a proxy, not time or dose.
Tolerance is 5 pp throughout. A *wrong stop* is an ACCEPT with |error| > 5 pp.
"Error" always means disagreement with the reference annotation. No figure can establish whether the annotation or the segmentation is physically correct.

## Fig. 1 — `fig1_modalities.png`
The same ROI under SE-low, SE-high, BSE-low and BSE-high, plus the binary reference annotation. There is one ROI per specimen: AsCast_Detail_Nital, Q980_0h_WC_Overview_Nital and Q980_9h_AC_Detail_Vilella. Each panel title gives the detector, the dwell (µs) and the per-view cost proxy:
- low dwell is 0.3 or 0.5 µs, which costs 314,573 or 524,288;
- 10 µs costs 10,485,760.

SE-high (dashed grey) is **not used by frozen METRIX v1**. Images are display-normalised (1st–99th percentile).
Sources: processed images/labels, `index.json`, `reliable_sem.v1.view_cost`.
Cannot establish: any physical scale (no pixel size is used), or which modality is "correct".

## Fig. 2 — `fig2_segmentation.png`
One ROI per held-out specimen: AsCast_Detail_Vilella, Q980_0h_WC_Overview_Nital and Q980_9h_AC_Overview_Vilella. Columns:
- the BSE-low input;
- the predicted BSE-low Otsu mask (yellow overlay);
- the reference annotation;
- an error map (TP light grey, FP vermillion = predicted only, FN blue = reference only, TN black).

The displayed mask is a **single view**. The v1 measurement is the **fused** estimate, (BSE + calibrated SE)/2, and the side box gives both. Values (mask fraction → fused → reference):

| ROI | Single-view mask (error) | Fused estimate (error) | Reference |
|---|---|---|---|
| AsCast_Detail_Vilella | 0.491 (3.3 pp) | 0.455 (0.3 pp) | 0.458 |
| Q980_0h_WC_Overview_Nital | 0.488 (27.0 pp) | 0.389 (17.1 pp) | 0.218 |
| Q980_9h_AC_Overview_Vilella | 0.331 (11.5 pp) | 0.316 (10.0 pp) | 0.216 |

The IoU values (0.59 / 0.32 / 0.41) are for the BSE-low mask.
Sources: recomputed masks; `results/v1_outer/rows.csv` (METRIX_adaptive prediction_fraction, error_pp, accepted).
Cannot establish: the fused estimate has no pixel mask of its own, so no IoU exists for it.

## Fig. 3 — `fig3_success.png`
All ROIs where frozen v1 METRIX_adaptive ACCEPTS with |error| ≤ 5 pp: **4 of 12**. Each row shows:
- the BSE-low image;
- the BSE-low mask error map vs the reference;
- the acquisition history (BSE-low → SE-low with cumulative cost);
- D_low and the decision;
- the fused estimate, the reference and the error.

| ROI | Estimate | Reference | Error |
|---|---|---|---|
| AsCast_Detail_Vilella | 0.455 | 0.458 | 0.3 pp |
| AsCast_Overview_Vilella | 0.345 | 0.325 | 1.9 pp |
| Q980_0h_WC_Detail_Nital | 0.457 | 0.417 | 4.0 pp |
| Q980_0h_WC_Detail_Vilella | 0.436 | 0.400 | 3.6 pp |

All four stopped at low dwell (D_low 0.50–0.66 ≤ T = 0.70). None is from Q980_9h_AC.
Source: `rows.csv` (METRIX_adaptive).
Cannot establish: that the policy *knew* these were good. Wrong stops have D values in the same range (Fig. 4a).

## Fig. 4 — `fig4_failures.png`
(a) Low-dwell mask disagreement D_low (1 − IoU between the BSE-low and SE-low masks) against the |error| of the low-dwell fused estimate.
- The 7 wrong stops (red edge) all have D_low between 0.54 and 0.68, below T = 0.70. Low D does not imply low error.

(b) Signed BSE-low error against signed calibrated-SE error.
- 6 of the 7 wrong stops lie in a same-sign quadrant: shared error, which detector agreement cannot detect. The exception is Q980_0h_WC_Overview_Vilella (BSE about +20 pp, SE about -2 pp).

(c) Per-specimen |error| of the v1 output (hatched = abstained). Accepted MAE is:
- AsCast 3.2 pp;
- Q980_0h_WC 8.3 pp;
- Q980_9h_AC 13.1 pp.

(d) Gross segmentation failure on AsCast_Detail_Nital.
- The BSE-low mask (0.110) captures only the dark boundary phase. The SE-low raw mask is 0.583 (calibrated 0.323). The reference is 0.620.
- D_low = 0.92, so v1 requested BSE-high (D_high = 0.92) and then ABSTAINED.
- Always-accept pair fusion accepts 0.217, a 40.4 pp wrong stop.

Wrong-stop list (v1):

| ROI | Error |
|---|---|
| AsCast_Overview_Nital | 7.3 pp |
| Q980_0h_WC_Overview_Nital | 17.1 pp |
| Q980_0h_WC_Overview_Vilella | 8.6 pp |
| Q980_9h_AC_Detail_Nital | 6.8 pp |
| Q980_9h_AC_Detail_Vilella | 20.9 pp |
| Q980_9h_AC_Overview_Nital | 14.8 pp |
| Q980_9h_AC_Overview_Vilella | 10.0 pp |

Label codes: Cast/0h/9h = specimen; D/O = Detail/Overview; N/V = Nital/Vilella.
Sources: `rows.csv` (METRIX_adaptive, METRIX_pair), recomputed masks.
**The images support "the measurement disagrees with the reference annotation". They cannot establish the physical cause (annotation error vs segmentation bias).**

## Fig. 5 — `fig5_additional_acquisition.png`
(a) For each ROI:
- the initial low-dwell estimate (fused_low_se, open circle);
- the estimate updated with BSE-high (fused_high_se, square);
- the reference (star).

(b) Change in |error| after BSE-high, labelled before→after in pp.

(c) Cost of the BSE-low + SE-low pair (629,146 at 0.3 µs or 1,048,576 at 0.5 µs) and of adding BSE-high (+10,485,760).

Grey hatched rows/bars are **RETROSPECTIVE – not acquired by policy**. Frozen v1 escalated only AsCast_Detail_Nital (40.4 → 40.5 pp, then abstain).
The largest retrospective change is Q980_9h_AC_Overview_Nital (14.8 → 7.3 pp). Its BSE-low/BSE-high pair, with 256 × 256 px zooms, is shown in (d): mask fraction 0.339 → 0.189.
Across all 12 ROIs, adding BSE-high changes the within/outside-5 pp status for **0** ROIs.
Sources: `rows.csv` (fused_low_se, fused_high_se, requested); `claude_u1/results/u1_voi_retrospective.csv` (same values); `view_cost`.
Cannot establish: prospective value of acquisition. Rows not acquired by the policy are counterfactual replays of existing images.

## Fig. 6 — `fig6_uncertainty.png`
**Non-probabilistic ranges, not confidence intervals.** The U1 trace is at τ = 5 pp. Per ROI, grouped by specimen, the panel shows:
- the estimate f (pair fusion);
- the image-only range f ± u_meas, where u_meas = max(u_sens, u_det);
- the U1 envelope f ± half-width (u_meas + training bias envelope, clipped to [0, 1]);
- the reference (green = inside both, red = miss).

Misses:
- image-only range: 6/12;
- U1 envelope: 2/12 (AsCast_Detail_Nital, Q980_9h_AC_Detail_Vilella).

Panel (b) gives half-width and u_meas in pp. Mean U1 half-width is 21.6 pp, mean image-only 8.7 pp, against τ = 5 pp. This is why U1 τ = 5 certifies nothing.
Source: `claude_u1/results/u1_decision_traces.csv` (tau_pp = 5 rows), `u1_comparison.csv`.
Cannot establish: coverage probability. The bias envelope is estimated from n = 2 training specimens per fold.

## Fig. 7 — `fig7_policy_comparison.png`
Per policy:
- all-region macro MAE (pp; abstentions scored with the fallback estimate);
- accepted coverage;
- wrong stops at 5 pp (count of 12);
- cumulative cost proxy over the 12 ROIs (×10⁶).

| Policy | MAE (pp) | Coverage | Wrong stops | Cost (×10⁶) |
|---|---|---|---|---|
| Frozen v1 adaptive | 11.32 | 0.92 | 7 | 20.6 |
| Pair | 11.30 | 1 | 8 | 10.1 |
| Always BSE-low | 15.67 | 1 | 9 | 5.0 |
| Always BSE-high | 14.41 | 1 | 8 | 130.9 |
| Calibrated SE | 10.19 | 1 | 8 | 10.1 |
| Training mean | 14.26 | 1 | 12 | 5.0 |
| Equal-cost random (20 seeds) | 11.27 ± 0.06 | 1 | 8.0 ± 0.0 | 20.6 |
| U1 τ = 5 | 11.30 | 0 | 0 | 10.1 |
| U1 τ = 20 | 11.35 | 0.58 | 5 | 41.5 |
| U1 τ = 25 | 11.19 | 0.92 | 8 | 31.0 |

U1 τ = 5 is annotated "0 wrong stops at 0 coverage – not superior".
Sources: `claude_u1/results/u1_comparison.csv` (all named policies, exact values), plus `results/v1_outer/policies_summary.csv` and `random_rows.csv` (per-seed random MAE, wrong stops, cost).
Cannot establish: statistical significance. n = 12 ROIs from 3 specimens.

## Fig. 8 — `fig8_requirements.png`
A requirements trace mapping each official Challenge 3.19 requirement to the measured number and the figure that shows it. PASS is used only where a number exists. Honest statuses:
- Wrong stops: "REPORTED (high)", 7/12.
- vs equal-budget random: **NOT BETTER on MAE** (11.32 vs 11.27 ± 0.06), with 1 fewer wrong stop (7 vs 8.0).
- "Recognize difficult cases, not discard nearly everything": PARTIAL for v1 (abstains only on the gross failure but makes 7 wrong stops) and FAIL for U1 τ = 5 (abstains on 12/12).
- Confidence/reliability score: PARTIAL (reliability = 1 − D is not calibrated, and U1 ranges are non-probabilistic).

Sources: as for Figs 2–7.
Cannot establish: compliance with any requirement not quantified in the frozen results.

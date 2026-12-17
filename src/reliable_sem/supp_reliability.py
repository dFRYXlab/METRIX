"""Supplementary (b, h): fraction-specific reliability diagnostics,
exact-permutation AUROC, Spearman association, leave-one-specimen-out and
cluster-jackknife descriptive sensitivity.

Exploratory / post-hoc only.  No confidence-interval claim beyond what the
tiny n=3 specimen clusters can support; intervals are labelled descriptive.
"""

from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, spearmanr, t as student_t

from .supp_common import (
    DEFAULT_TOLERANCE_PP,
    OUTER_EXPOSURE_NOTE,
    SUPP_VERSION,
    NITAL_OUTLIER_ROI,
    read_csv,
    write_csv,
    write_json,
)
from .v1 import auroc

LEVEL_BINS = ((0.0, 0.25, "lt_0.25"), (0.25, 0.35, "0.25_to_0.35"), (0.35, 0.45, "0.35_to_0.45"), (0.45, 1.0001, "ge_0.45"))


def exact_permutation_auroc(scores, positive, max_permutations=200000):
    """Exact permutation test for AUROC (one-sided greater and two-sided)."""
    scores = np.asarray(scores, dtype=float)
    positive = np.asarray(positive, dtype=bool)
    n = len(scores)
    n_pos = int(positive.sum())
    n_neg = n - n_pos
    if n_pos == 0 or n_neg == 0:
        return {
            "n": n, "n_pos": n_pos, "n_neg": n_neg, "auroc": None,
            "n_permutations": 0, "perm_p_greater": None, "perm_p_two_sided": None,
        }
    obs = float(auroc(scores, positive))
    n_comb = 1
    for i in range(n_pos):
        n_comb = n_comb * (n - i) // (i + 1)
    if n_comb > max_permutations:
        raise ValueError(f"Exact permutation too large: C({n},{n_pos})={n_comb}")
    # ranks once; AUROC for any label assignment = (sum ranks of positives - n_pos(n_pos+1)/2)/(n_pos*n_neg)
    ranks = rankdata(scores, method="average")
    base = n_pos * (n_pos + 1) / 2.0
    count_greater = 0
    count_two = 0
    count_less = 0
    eps = 1e-12
    for combo in itertools.combinations(range(n), n_pos):
        idx = np.fromiter(combo, dtype=int)
        auc = (ranks[idx].sum() - base) / (n_pos * n_neg)
        if auc >= obs - eps:
            count_greater += 1
        if auc <= obs + eps:
            count_less += 1
        if abs(auc - 0.5) >= abs(obs - 0.5) - eps:
            count_two += 1
    return {
        "n": n, "n_pos": n_pos, "n_neg": n_neg, "auroc": obs,
        "n_permutations": int(n_comb),
        "perm_p_greater": count_greater / n_comb,
        "perm_p_less": count_less / n_comb,
        "perm_p_two_sided": count_two / n_comb,
    }


def spearman_with_mc(x, y, n_mc=20000, seed=20261217):
    """Spearman rho with asymptotic p and deterministic Monte-Carlo permutation p.

    Vectorised: ranks of a permuted sample equal permuted ranks, so all n_mc
    permutations are evaluated with one matrix multiplication.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(set(x.tolist())) < 2 or len(set(y.tolist())) < 2:
        return {"rho": None, "p_asymptotic": None, "p_perm_mc": None, "n_mc": 0}
    res = spearmanr(x, y)
    rho = float(res.statistic)
    p_asym = float(res.pvalue)
    rx = rankdata(x, method="average")
    ry = rankdata(y, method="average")
    rx_c = rx - rx.mean()
    ry_c = ry - ry.mean()
    denom = np.sqrt(np.sum(rx_c ** 2) * np.sum(ry_c ** 2))
    rng = np.random.default_rng(seed)
    # random permutations: each row is a permutation of 0..n-1
    perms = np.argsort(rng.random((int(n_mc), len(y))), axis=1)
    rho_perm = (ry_c[perms] @ rx_c) / denom
    hits = int(np.sum(np.abs(rho_perm) >= abs(rho) - 1e-12))
    return {
        "rho": rho,
        "p_asymptotic": p_asym,
        "p_perm_mc": (1 + hits) / (1 + n_mc),
        "n_mc": int(n_mc),
        "mc_seed": seed,
    }


def _roi_diagnostics_table(evidence_bundle, tolerance_pp=DEFAULT_TOLERANCE_PP):
    frozen_rows = read_csv(Path(evidence_bundle["outer_dir"]) / "rows.csv")
    adaptive_by_roi = {r["roi"]: r for r in frozen_rows if r["policy"] == "METRIX_adaptive"}
    rows = []
    for rec in evidence_bundle["records"]:
        ev = rec["evidence"]
        ref = rec["truth_fraction"]
        thr_low = rec["threshold_sens"]["bse_low"]
        thr_se = rec["threshold_sens"]["se_low"]
        raw_views = [ev.low_pred, ev.se_raw, ev.high_pred, rec["view_raw"]["se_high"]]
        ad = adaptive_by_roi[rec["roi"]]
        rows.append(
            {
                "roi": rec["roi"],
                "specimen": rec["specimen"],
                "held_out_specimen": rec["held_out_specimen"],
                "reference_fraction": float(ref),
                "bse_low_fraction": float(ev.low_pred),
                "se_low_raw_fraction": float(ev.se_raw),
                "se_low_calibrated_fraction": float(ev.se_pred),
                "bse_high_fraction": float(ev.high_pred),
                "se_high_raw_fraction": float(rec["view_raw"]["se_high"]),
                "fused_low_se_fraction": float(ev.fused_low_se),
                "fused_high_se_fraction": float(ev.fused_high_se),
                "adaptive_reported_fraction": float(ad["prediction_fraction"]),
                "adaptive_accepted": ad["accepted"] == "True",
                "D_low": float(ev.mask_risk_low_se),
                "D_high": float(ev.mask_risk_high_se),
                "iou_low_se_masks": float(ev.mask_iou_low_se),
                "iou_high_se_masks": float(ev.mask_iou_high_se),
                "abs_se_cal_minus_low_pp": 100.0 * abs(ev.se_pred - ev.low_pred),
                "abs_se_cal_minus_high_pp": 100.0 * abs(ev.se_pred - ev.high_pred),
                "raw_view_range_pp": 100.0 * (max(raw_views) - min(raw_views)),
                "se_raw_bias_pp": 100.0 * (ev.se_raw - ref),
                "se_cal_bias_pp": 100.0 * (ev.se_pred - ref),
                "bse_low_bias_pp": 100.0 * (ev.low_pred - ref),
                "bse_high_bias_pp": 100.0 * (ev.high_pred - ref),
                "threshold_spread_bse_low_pp": 100.0 * abs(
                    thr_low["plus_0.02"]["fraction"] - thr_low["minus_0.02"]["fraction"]
                ),
                "threshold_spread_se_low_pp": 100.0 * abs(
                    thr_se["plus_0.02"]["fraction"] - thr_se["minus_0.02"]["fraction"]
                ),
                "error_bse_low_pp": 100.0 * abs(ev.low_pred - ref),
                "error_se_low_cal_pp": 100.0 * abs(ev.se_pred - ref),
                "error_bse_high_pp": 100.0 * abs(ev.high_pred - ref),
                "error_fused_low_se_pp": 100.0 * abs(ev.fused_low_se - ref),
                "error_fused_high_se_pp": 100.0 * abs(ev.fused_high_se - ref),
                "error_adaptive_final_pp": float(ad["error_pp"]),
                "fused_low_signed_error_pp": 100.0 * (ev.fused_low_se - ref),
                "fused_high_signed_error_pp": 100.0 * (ev.fused_high_se - ref),
                "adaptive_signed_error_pp": 100.0 * (float(ad["prediction_fraction"]) - ref),
                "error_bse_low_gt_5pp": bool(100.0 * abs(ev.low_pred - ref) > tolerance_pp),
                "error_se_low_cal_gt_5pp": bool(100.0 * abs(ev.se_pred - ref) > tolerance_pp),
                "error_bse_high_gt_5pp": bool(100.0 * abs(ev.high_pred - ref) > tolerance_pp),
                "error_fused_low_se_gt_5pp": bool(100.0 * abs(ev.fused_low_se - ref) > tolerance_pp),
                "error_fused_high_se_gt_5pp": bool(100.0 * abs(ev.fused_high_se - ref) > tolerance_pp),
                "error_adaptive_final_gt_5pp": bool(float(ad["error_pp"]) > tolerance_pp),
            }
        )
    return rows


# score columns are expressed so that higher score = higher predicted risk
SCORE_SPECS = {
    "fused_low_se": ("error_fused_low_se_gt_5pp", "error_fused_low_se_pp", [
        ("D_low", "D_low", "online (stage-1 mask disagreement, observed)"),
        ("abs_se_cal_minus_low_pp", "abs_se_cal_minus_low_pp", "online (stage-1 fraction gap, observed)"),
        ("fused_low_predicted_fraction", "fused_low_se_fraction", "online (fraction level, observed)"),
        ("raw_view_range_pp", "raw_view_range_pp", "NOT online (uses all 4 recorded views; diagnostic only)"),
        ("threshold_spread_bse_low_pp", "threshold_spread_bse_low_pp", "online (BSE-low image only)"),
        ("threshold_spread_se_low_pp", "threshold_spread_se_low_pp", "online (SE-low image only)"),
        ("reference_fraction", "reference_fraction", "evaluation-only (not available online)"),
    ]),
    "fused_high_se": ("error_fused_high_se_gt_5pp", "error_fused_high_se_pp", [
        ("D_high", "D_high", "online only AFTER high-dwell acquisition"),
        ("abs_se_cal_minus_high_pp", "abs_se_cal_minus_high_pp", "online only AFTER high-dwell acquisition"),
        ("fused_high_predicted_fraction", "fused_high_se_fraction", "online only AFTER high-dwell acquisition"),
        ("reference_fraction", "reference_fraction", "evaluation-only (not available online)"),
    ]),
    "adaptive_final": ("error_adaptive_final_gt_5pp", "error_adaptive_final_pp", [
        ("D_low", "D_low", "online (stage-1 mask disagreement, observed before any escalation)"),
        ("abs_se_cal_minus_low_pp", "abs_se_cal_minus_low_pp", "online (stage-1 fraction gap)"),
        ("adaptive_reported_fraction", "adaptive_reported_fraction", "reported fraction (final)"),
        ("fused_low_se_fraction_unused_if_escalated", "fused_low_se_fraction", "stage-1 fraction; not the final estimate if escalated"),
        ("reference_fraction", "reference_fraction", "evaluation-only (not available online)"),
    ]),
    "bse_low": ("error_bse_low_gt_5pp", "error_bse_low_pp", [
        ("threshold_spread_bse_low_pp", "threshold_spread_bse_low_pp", "online (BSE-low image only)"),
        ("bse_low_predicted_fraction", "bse_low_fraction", "online (fraction level)"),
        ("reference_fraction", "reference_fraction", "evaluation-only"),
    ]),
    "se_low_cal": ("error_se_low_cal_gt_5pp", "error_se_low_cal_pp", [
        ("threshold_spread_se_low_pp", "threshold_spread_se_low_pp", "online (SE-low image only)"),
        ("se_low_calibrated_fraction", "se_low_calibrated_fraction", "online (fraction level)"),
        ("reference_fraction", "reference_fraction", "evaluation-only"),
    ]),
    "bse_high": ("error_bse_high_gt_5pp", "error_bse_high_pp", [
        ("bse_high_predicted_fraction", "bse_high_fraction", "online after high-dwell acquisition"),
        ("reference_fraction", "reference_fraction", "evaluation-only"),
    ]),
}


def run_reliability_analysis(evidence_bundle, output_dir=None, n_mc=20000):
    roi_rows = _roi_diagnostics_table(evidence_bundle)
    by_roi = {r["roi"]: r for r in roi_rows}
    specimens = sorted({r["specimen"] for r in roi_rows})
    nital_rois = [r["roi"] for r in roi_rows if r["roi"].endswith("_Nital")]

    assoc_rows = []
    for family, (target_col, error_col, scores) in SCORE_SPECS.items():
        y = np.asarray([bool(r[target_col]) for r in roi_rows])
        err = np.asarray([r[error_col] for r in roi_rows], dtype=float)
        for score_name, col, availability in scores:
            x = np.asarray([r[col] for r in roi_rows], dtype=float)
            perm = exact_permutation_auroc(x, y)
            sp = spearman_with_mc(x, err, n_mc=n_mc)
            # sensitivity excluding the Nital outlier ROI (single escalated ROI)
            keep_outlier = np.asarray([r["roi"] != NITAL_OUTLIER_ROI for r in roi_rows])
            perm_ex = exact_permutation_auroc(x[keep_outlier], y[keep_outlier])
            keep_nital = np.asarray([r["roi"] not in nital_rois for r in roi_rows])
            perm_no_nital = exact_permutation_auroc(x[keep_nital], y[keep_nital])
            loso = {}
            for specimen in specimens:
                keep = np.asarray([r["specimen"] != specimen for r in roi_rows])
                a = exact_permutation_auroc(x[keep], y[keep])
                loso[specimen] = a["auroc"]
            assoc_rows.append(
                {
                    "prediction_family": family,
                    "score": score_name,
                    "score_column": col,
                    "availability": availability,
                    "target": "abs_error_gt_5pp",
                    "n": perm["n"],
                    "n_positive": perm["n_pos"],
                    "n_negative": perm["n_neg"],
                    "auroc": perm["auroc"],
                    "exact_perm_p_greater": perm["perm_p_greater"],
                    "exact_perm_p_two_sided": perm["perm_p_two_sided"],
                    "n_permutations": perm["n_permutations"],
                    "spearman_rho_score_vs_abs_error": sp["rho"],
                    "spearman_p_asymptotic": sp["p_asymptotic"],
                    "spearman_p_perm_mc": sp["p_perm_mc"],
                    "n_mc": sp["n_mc"],
                    "auroc_excl_nital_outlier": perm_ex["auroc"],
                    "n_positive_excl_nital_outlier": perm_ex["n_pos"],
                    "exact_perm_p_two_sided_excl_nital_outlier": perm_ex["perm_p_two_sided"],
                    "auroc_excl_all_nital_rois": perm_no_nital["auroc"],
                    "n_positive_excl_all_nital_rois": perm_no_nital["n_pos"],
                    "auroc_loso_min": float(np.nanmin([v for v in loso.values() if v is not None])) if any(v is not None for v in loso.values()) else None,
                    "auroc_loso_max": float(np.nanmax([v for v in loso.values() if v is not None])) if any(v is not None for v in loso.values()) else None,
                    "auroc_loso_by_held_out_specimen": loso,
                }
            )

    # Fraction-level bins
    bin_rows = []
    for family in ("bse_low", "se_low_cal", "bse_high", "fused_low_se", "fused_high_se", "adaptive_final"):
        error_col = {
            "bse_low": "error_bse_low_pp",
            "se_low_cal": "error_se_low_cal_pp",
            "bse_high": "error_bse_high_pp",
            "fused_low_se": "error_fused_low_se_pp",
            "fused_high_se": "error_fused_high_se_pp",
            "adaptive_final": "error_adaptive_final_pp",
        }[family]
        pred_col = {
            "bse_low": "bse_low_fraction",
            "se_low_cal": "se_low_calibrated_fraction",
            "bse_high": "bse_high_fraction",
            "fused_low_se": "fused_low_se_fraction",
            "fused_high_se": "fused_high_se_fraction",
            "adaptive_final": "adaptive_reported_fraction",
        }[family]
        signed_col = {
            "bse_low": "bse_low_bias_pp",
            "se_low_cal": "se_cal_bias_pp",
            "bse_high": "bse_high_bias_pp",
            "fused_low_se": "fused_low_signed_error_pp",
            "fused_high_se": "fused_high_signed_error_pp",
            "adaptive_final": "adaptive_signed_error_pp",
        }[family]
        for binning_col in (pred_col, "reference_fraction"):
            for lo, hi, label in LEVEL_BINS:
                group = [r for r in roi_rows if lo <= r[binning_col] < hi]
                if not group:
                    continue
                err = np.asarray([r[error_col] for r in group], dtype=float)
                bin_rows.append(
                    {
                        "prediction_family": family,
                        "binning_variable": "predicted_fraction" if binning_col == pred_col else "reference_fraction_evaluation_only",
                        "fraction_bin": label,
                        "bin_low": lo,
                        "bin_high_inclusive": hi,
                        "n_rois": len(group),
                        "mean_abs_error_pp": float(err.mean()),
                        "mean_signed_error_pp": float(np.mean([r[signed_col] for r in group])),
                        "mean_D_low": float(np.mean([r["D_low"] for r in group])),
                        "n_over_5pp": int(np.sum(err > 5.0)),
                        "rois": ";".join(sorted(r["roi"] for r in group)),
                    }
                )

    result = {
        "supp_version": SUPP_VERSION,
        "outer_exposure_note": OUTER_EXPOSURE_NOTE,
        "units": "AUROC unitless; Spearman rho unitless; errors in pp; n=12 outer ROIs (3 specimens x 4 ROIs) unless stated; tolerance 5 pp",
        "n_rois": len(roi_rows),
        "nital_outlier_roi": NITAL_OUTLIER_ROI,
        "nital_rois": nital_rois,
        "roi_table": roi_rows,
        "associations": assoc_rows,
        "fraction_bins": bin_rows,
    }

    # Leave-one-specimen-out / cluster jackknife for key policy metrics
    frozen_rows = read_csv(Path(evidence_bundle["outer_dir"]) / "rows.csv")
    policies = [
        "training_mean", "METRIX_fixed_low", "METRIX_fixed_high", "METRIX_se_calibrated",
        "METRIX_pair", "METRIX_high_pair", "METRIX_adaptive",
    ]
    metric_names = [
        "coverage", "all_region_mae_pp", "accepted_mae_pp", "accepted_iou",
        "wrong_stop_fraction_of_all", "wrong_stop_fraction_of_accepted",
    ]
    specimen_metric_rows = []
    loso_rows = []
    for policy in policies:
        rows = [r for r in frozen_rows if r["policy"] == policy]
        per_spec = {}
        for specimen in sorted({r["specimen"] for r in rows}):
            group = [r for r in rows if r["specimen"] == specimen]
            accepted = [r for r in group if r["accepted"] == "True"]
            err = [float(r["error_pp"]) for r in group]
            acc_err = [float(r["error_pp"]) for r in accepted]
            wrong_acc = sum(1 for e in acc_err if e > 5.0)
            metrics = {
                "n_rois": len(group),
                "n_accepted": len(accepted),
                "coverage": len(accepted) / len(group),
                "all_region_mae_pp": float(np.mean(err)),
                "accepted_mae_pp": float(np.mean(acc_err)) if acc_err else None,
                "accepted_iou": (
                    float(np.mean([float(r["iou"]) for r in accepted]))
                    if accepted and all(r["iou"] != "" for r in accepted)
                    else None
                ),
                "wrong_stop_fraction_of_all": wrong_acc / len(group),
                "wrong_stop_fraction_of_accepted": wrong_acc / len(accepted) if accepted else None,
            }
            per_spec[specimen] = metrics
            specimen_metric_rows.append({"policy": policy, "specimen": specimen, **metrics})
        k = len(per_spec)
        for metric in metric_names:
            spec_values = {s: per_spec[s][metric] for s in per_spec}
            vals = [v for v in spec_values.values() if v is not None]
            if not vals:
                continue
            theta_full = float(np.mean(vals))
            loso = {}
            for s in per_spec:
                rest = [spec_values[o] for o in per_spec if o != s and spec_values[o] is not None]
                loso[s] = float(np.mean(rest)) if rest else None
            loso_vals = np.asarray([v for v in loso.values() if v is not None], dtype=float)
            mean_loso = float(loso_vals.mean())
            jack_se = float(np.sqrt((k - 1) / k * np.sum((loso_vals - mean_loso) ** 2))) if k > 1 else None
            tcrit = float(student_t.ppf(0.975, df=k - 1)) if k > 1 else None
            ci_low = theta_full - tcrit * jack_se if jack_se is not None else None
            ci_high = theta_full + tcrit * jack_se if jack_se is not None else None
            loso_rows.append(
                {
                    "policy": policy,
                    "metric": metric,
                    "n_specimens": k,
                    "macro_value_all3": theta_full,
                    "specimen_min": float(np.min(vals)),
                    "specimen_max": float(np.max(vals)),
                    "specimen_range": float(np.max(vals) - np.min(vals)),
                    "loso_min": float(loso_vals.min()),
                    "loso_max": float(loso_vals.max()),
                    "jackknife_se": jack_se,
                    "t_crit_df2_95pct": tcrit,
                    "descriptive_interval_low": ci_low,
                    "descriptive_interval_high": ci_high,
                    "note": "Descriptive cluster-jackknife interval over n=3 specimens; not a formal confidence interval or significance test. Effective n is about 3 specimens.",
                    **{f"specimen_{s}": spec_values[s] for s in sorted(per_spec)},
                    **{f"loso_excl_{s}": loso[s] for s in sorted(loso)},
                }
            )
    result["specimen_metrics"] = specimen_metric_rows
    result["loso_jackknife"] = loso_rows
    if output_dir is not None:
        out = Path(output_dir)
        write_csv(out / "b_reliability_roi_table.csv", roi_rows)
        write_csv(out / "b_reliability_associations.csv", assoc_rows)
        write_csv(out / "b_fraction_level_bins.csv", bin_rows)
        write_csv(out / "h_specimen_metrics.csv", specimen_metric_rows)
        write_csv(out / "h_loso_jackknife.csv", loso_rows)
        write_json(out / "h_loso_jackknife.json", {"rows": loso_rows, "note": "descriptive only; n=3 specimen clusters"})
    return result

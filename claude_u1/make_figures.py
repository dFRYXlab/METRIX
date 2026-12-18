"""Publication figures for METRIX (Challenge 3.19, "Know when to stop").

Reads only frozen results (results/v1_outer, claude_u1/results) and the processed
starter data; recomputes per-view Otsu masks with the frozen fold models via
workbench.engine_adapter.ObservationEngine (fit_final_v1 cache).  Writes PNGs to
claude_u1/figures/.  Run:  C:\\Python314\\python.exe claude_u1\\make_figures.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "src"))
from workbench.engine_adapter import ObservationEngine, resolve_paths  # noqa: E402
from reliable_sem.v1 import view_cost  # noqa: E402

DATA = Path("G:/michack3-work/data/processed")
V1 = REPO / "results" / "v1_outer"
U1 = REPO / "claude_u1" / "results"
OUT = REPO / "claude_u1" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
TOL = 5.0
DPI = 200

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9, "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5, "legend.fontsize": 8.5, "figure.titlesize": 12,
    "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans",
})
SPEC_COL = {"AsCast": "#1f77b4", "Q980_0h_WC": "#d97706", "Q980_9h_AC": "#2a9d8f"}
FP_C, FN_C, TP_C = "#D55E00", "#0072B2", "#E6E6E6"
SPECIMENS = ["AsCast", "Q980_0h_WC", "Q980_9h_AC"]


def short(roi, spec):
    return roi[len(spec) + 1:]


SP_AB = {"AsCast": "Cast", "Q980_0h_WC": "0h", "Q980_9h_AC": "9h"}


def code(roi, spec):
    a, b = short(roi, spec).split("_")
    return f"{SP_AB[spec]}-{a[0]}{b[0]}"


def load_csv(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


# ------------------------------------------------------------------ data
rows = load_csv(V1 / "rows.csv")
by = {}
for r in rows:
    by.setdefault(r["policy"], {})[r["roi"]] = r
ADA = by["METRIX_adaptive"]
psum = {r["policy"]: r for r in load_csv(V1 / "policies_summary.csv")}
rnd = load_csv(V1 / "random_rows.csv")
u1cmp = {r["policy"]: r for r in load_csv(U1 / "u1_comparison.csv")}
u1tr = load_csv(U1 / "u1_decision_traces.csv")
U1T5 = {r["roi"]: r for r in u1tr if r["method"] == "METRIX-U1" and abs(fnum(r["tau_pp"]) - 5.0) < 1e-9}
index = json.loads((DATA / "index.json").read_text())
REG = {r["roi"]: r for r in index["regions"]}
ROIS = [r["roi"] for r in index["regions"]]
ROIS = sorted(ROIS, key=lambda x: (SPECIMENS.index(REG[x]["specimen"]), x))

eng = ObservationEngine(resolve_paths(data_dir=str(DATA), results_dir=str(REPO / "results")))
assert eng.load_error is None, eng.load_error


def raw(roi, view):
    return np.load(DATA / "images" / f"{roi}__{view}.npy")


def disp(a):
    a = a.astype(np.float32)
    lo, hi = np.percentile(a, [1, 99])
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1)


def label(roi):
    return np.load(DATA / "labels" / f"{roi}.npy").astype(bool)


MASK = {}
for roi in ROIS:
    for v in ("bse_low", "se_low", "bse_high"):
        MASK[(roi, v)] = np.asarray(eng._get_mask(roi, v)).astype(bool)
LAB = {roi: label(roi) for roi in ROIS}


def iou(a, b):
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else 1.0


# ---- verification vs rows.csv
diffs = {"low_pred": [], "se_raw": [], "high_pred": [], "reference_fraction": [], "iou_fixed_low": []}
for roi in ROIS:
    r = ADA[roi]
    diffs["low_pred"].append(abs(MASK[(roi, "bse_low")].mean() - fnum(r["low_pred"])))
    diffs["se_raw"].append(abs(MASK[(roi, "se_low")].mean() - fnum(r["se_raw"])))
    diffs["high_pred"].append(abs(MASK[(roi, "bse_high")].mean() - fnum(r["high_pred"])))
    diffs["reference_fraction"].append(abs(LAB[roi].mean() - fnum(r["reference_fraction"])))
    diffs["iou_fixed_low"].append(abs(iou(MASK[(roi, "bse_low")], LAB[roi]) - fnum(by["METRIX_fixed_low"][roi]["iou"])))
VER = {k: float(max(v)) for k, v in diffs.items()}
VER["engine_row_verification"] = {k: v for k, v in eng.verification.items() if k != "mismatches"}
(OUT / "verification.json").write_text(json.dumps(VER, indent=2))
print("verification max abs diff:", {k: v for k, v in VER.items() if k != "engine_row_verification"})


def overlay(img, mask, col=(1.0, 0.85, 0.0), alpha=0.45):
    rgb = np.dstack([img] * 3)
    c = np.array(col)[None, None, :]
    return np.where(mask[..., None], (1 - alpha) * rgb + alpha * c, rgb)


def errmap(pred, ref):
    m = np.zeros(pred.shape, np.uint8)
    m[pred & ref] = 1
    m[pred & ~ref] = 2
    m[~pred & ref] = 3
    return m


ERR_CMAP = ListedColormap(["black", TP_C, FP_C, FN_C])


def noax(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def ds(a, k=2):
    return a[::k, ::k]


def save(fig, name):
    p = OUT / name
    fig.savefig(p, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", p)


def cost(roi, v):
    return view_cost(REG[roi], v)


# ================================================================== Fig 1
def fig1():
    sel = ["AsCast_Detail_Nital", "Q980_0h_WC_Overview_Nital", "Q980_9h_AC_Detail_Vilella"]
    views = [("se_low", "SE-low"), ("se_high", "SE-high"), ("bse_low", "BSE-low"), ("bse_high", "BSE-high")]
    fig, axs = plt.subplots(3, 5, figsize=(13.5, 8.6))
    for i, roi in enumerate(sel):
        sp = REG[roi]["specimen"]
        for j, (v, nm) in enumerate(views):
            ax = axs[i, j]
            ax.imshow(ds(disp(raw(roi, v))), cmap="gray", interpolation="antialiased")
            noax(ax)
            dw = REG[roi]["views"][v]["dwell_s"] * 1e6
            c = cost(roi, v)
            tag = "  [NOT used by frozen v1]" if v == "se_high" else ""
            ax.set_title(f"{nm}: {nm.split('-')[0]} detector\ndwell {dw:g} µs, cost {c:,.0f}{tag}", fontsize=8.5,
                         color=("#888888" if v == "se_high" else "black"))
            if v == "se_high":
                for s in ax.spines.values():
                    s.set_visible(True); s.set_edgecolor("#999999"); s.set_linestyle("--")
            if j == 0:
                ax.set_ylabel(f"{sp}\n{short(roi, sp)}", fontsize=9.5, color=SPEC_COL[sp], fontweight="bold")
        ax = axs[i, 4]
        ax.imshow(ds(LAB[roi]), cmap="gray", interpolation="nearest")
        noax(ax)
        ax.set_title(f"Reference annotation\ncarbide area fraction {LAB[roi].mean():.3f}", fontsize=8.5)
    fig.suptitle("Fig. 1  Same ROI under four acquisition modalities + reference annotation "
                 "(cost proxy = dwell[µs] × pixels; SE-high is not used by frozen METRIX v1)", y=0.995)
    fig.tight_layout()
    save(fig, "fig1_modalities.png")


# ================================================================== Fig 2
def seg_row(axs, roi, show_titles):
    sp = REG[roi]["specimen"]
    img = disp(raw(roi, "bse_low"))
    m = MASK[(roi, "bse_low")]
    ref = LAB[roi]
    r = ADA[roi]
    pf, rf = m.mean(), ref.mean()
    axs[0].imshow(ds(img), cmap="gray")
    axs[1].imshow(ds(overlay(img, m)))
    axs[2].imshow(ds(ref), cmap="gray", interpolation="nearest")
    axs[3].imshow(ds(errmap(m, ref)), cmap=ERR_CMAP, vmin=0, vmax=3, interpolation="nearest")
    for a in axs:
        noax(a)
    axs[0].set_ylabel(f"{sp}\n{short(roi, sp)}", fontsize=9.5, color=SPEC_COL[sp], fontweight="bold")
    t = ["BSE-low input", "Predicted mask (BSE-low Otsu)", "Reference annotation", "Error map vs reference"]
    sub = [f"dwell {REG[roi]['views']['bse_low']['dwell_s']*1e6:g} µs",
           f"mask fraction {pf:.3f}",
           f"reference fraction {rf:.3f}",
           f"|mask−ref| {abs(pf-rf)*100:.1f} pp, IoU {iou(m, ref):.2f}"]
    for a, tt, s in zip(axs, t, sub):
        a.set_title((tt + "\n" if show_titles else "") + s, fontsize=8.5)
    fused = fnum(r["prediction_fraction"])
    axs[3].text(1.04, 0.5,
                f"Single-view mask:\n  {pf:.3f}  (err {abs(pf-rf)*100:.1f} pp)\n"
                f"Fused measurement\n(BSE + calibrated SE)\n  {fused:.3f}  (err {fnum(r['error_pp']):.1f} pp)\n"
                f"Reference: {rf:.3f}\nv1 decision: {'ACCEPT' if r['accepted']=='True' else 'ABSTAIN'}",
                transform=axs[3].transAxes, fontsize=8.5, va="center", ha="left",
                bbox=dict(boxstyle="round", fc="#f7f7f7", ec="#bbbbbb"))


def fig2():
    sel = ["AsCast_Detail_Vilella", "Q980_0h_WC_Overview_Nital", "Q980_9h_AC_Overview_Vilella"]
    fig, axs = plt.subplots(3, 4, figsize=(13.5, 10.2))
    for i, roi in enumerate(sel):
        seg_row(axs[i], roi, True)
    handles = [Patch(fc=TP_C, ec="k", label="TP (both)"), Patch(fc=FP_C, label="FP (pred only)"),
               Patch(fc=FN_C, label="FN (ref only)"), Patch(fc="black", label="TN")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.45, -0.005))
    fig.suptitle("Fig. 2  Segmentation vs reference annotation (one ROI per held-out specimen; frozen fold models)\n"
                 "Displayed mask = single view (BSE-low); the v1 measurement is the fused BSE + calibrated-SE estimate — both are given",
                 y=1.0)
    fig.tight_layout(rect=(0, 0.03, 0.86, 0.97))
    save(fig, "fig2_segmentation.png")


# ================================================================== Fig 3
def fig3():
    succ = [roi for roi in ROIS if ADA[roi]["accepted"] == "True" and fnum(ADA[roi]["error_pp"]) <= TOL]
    if not succ:
        fig, ax = plt.subplots(figsize=(8, 3)); noax(ax)
        ax.text(0.5, 0.5, "No ROI where frozen v1 METRIX_adaptive accepts with error ≤ 5 pp", ha="center")
        save(fig, "fig3_success.png"); return succ
    n = len(succ)
    fig, axs = plt.subplots(n, 3, figsize=(11.5, 3.2 * n), gridspec_kw=dict(width_ratios=[1, 1, 1.25]))
    for i, roi in enumerate(succ):
        sp = REG[roi]["specimen"]; r = ADA[roi]
        img = disp(raw(roi, "bse_low")); m = MASK[(roi, "bse_low")]
        axs[i, 0].imshow(ds(img), cmap="gray"); axs[i, 1].imshow(ds(errmap(m, LAB[roi])), cmap=ERR_CMAP, vmin=0, vmax=3,
                                                                  interpolation="nearest")
        noax(axs[i, 0]); noax(axs[i, 1])
        axs[i, 0].set_ylabel(f"{sp}\n{short(roi, sp)}", color=SPEC_COL[sp], fontweight="bold", fontsize=9.5)
        axs[i, 0].set_title("BSE-low input", fontsize=8.5)
        axs[i, 1].set_title(f"BSE-low mask vs reference (IoU {iou(m, LAB[roi]):.2f})", fontsize=8.5)
        ax = axs[i, 2]; noax(ax)
        steps = r["requested"].split(";")
        cum, txt = 0.0, []
        for s in steps:
            cum += cost(roi, s)
            txt.append(f"  request {s:<8s} cum. cost {cum:>12,.0f}")
        D = fnum(r["mask_risk_low_se"])
        body = ("Acquisition history:\n" + "\n".join(txt) +
                f"\n\nBSE-low {fnum(r['low_pred']):.3f} | SE-cal {fnum(r['se_pred']):.3f}"
                f"\nmask disagreement D_low = {D:.2f} ≤ T = 0.70"
                f"\nDecision: ACCEPT (stage {r['stop_stage']})"
                f"\n\nEstimate (fused)  {fnum(r['prediction_fraction']):.3f}"
                f"\nReference         {fnum(r['reference_fraction']):.3f}"
                f"\n|error|           {fnum(r['error_pp']):.1f} pp  (≤ 5 pp)")
        ax.text(0.0, 0.5, body, family="DejaVu Sans Mono", fontsize=8.5, va="center", transform=ax.transAxes,
                bbox=dict(boxstyle="round", fc="#eef7ee", ec="#5a9a5a"))
    handles = [Patch(fc=TP_C, ec="k", label="TP"), Patch(fc=FP_C, label="FP"), Patch(fc=FN_C, label="FN"),
               Patch(fc="black", label="TN")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False)
    fig.suptitle(f"Fig. 3  Frozen v1 successes: ACCEPT with |error| ≤ 5 pp ({n} of 12 ROIs; all stopped at low dwell)", y=0.995)
    fig.tight_layout(rect=(0, 0.03, 1, 0.98))
    save(fig, "fig3_success.png")
    return succ


# ================================================================== Fig 4
def fig4():
    fig = plt.figure(figsize=(15, 8.3))
    gs = fig.add_gridspec(2, 6, height_ratios=[1.0, 0.62], hspace=0.30, wspace=0.55)
    # (a) D vs |error|
    ax = fig.add_subplot(gs[0, 0:2])
    for roi in ROIS:
        r = ADA[roi]; sp = REG[roi]["specimen"]
        D, e = fnum(r["mask_risk_low_se"]), fnum(by["METRIX_pair"][roi]["error_pp"])
        acc = r["accepted"] == "True"; ws = acc and e > TOL
        ax.scatter(D, e, s=70 if ws else 45, c=SPEC_COL[sp], marker="o" if acc else "X",
                   edgecolors="red" if ws else "k", linewidths=1.8 if ws else 0.6, zorder=3)
        if ws or not acc or e > 15:
            ax.annotate(code(roi, sp), (D, e), xytext=(5, 2), textcoords="offset points", fontsize=7.5)
    ax.axvline(0.70, color="k", ls="--", lw=1); ax.axhline(TOL, color="gray", ls=":", lw=1)
    ax.text(0.705, 37, "T = 0.70\n(escalate/abstain\nif D > T)", fontsize=8)
    ax.text(0.47, TOL + 0.8, "5 pp", fontsize=8, color="gray")
    ax.set_xlabel("BSE-low vs SE-low mask disagreement D_low (1 − IoU)")
    ax.set_ylabel("|error| of low-dwell fused estimate (pp)")
    ax.set_title("(a) Low D does not imply low error\n(red edge = v1 wrong stop; X = abstained)")
    # (b) shared error
    ax = fig.add_subplot(gs[0, 2:4]); nshared = [0]
    for roi in ROIS:
        r = ADA[roi]; sp = REG[roi]["specimen"]; ref = fnum(r["reference_fraction"])
        eb, es = (fnum(r["low_pred"]) - ref) * 100, (fnum(r["se_pred"]) - ref) * 100
        acc = r["accepted"] == "True"; ws = acc and fnum(r["error_pp"]) > TOL
        ax.scatter(eb, es, s=70 if ws else 45, c=SPEC_COL[sp], marker="o" if acc else "X",
                   edgecolors="red" if ws else "k", linewidths=1.8 if ws else 0.6, zorder=3)
        if ws or not acc:
            ax.annotate(code(roi, sp), (eb, es), xytext=(5, 3), textcoords="offset points", fontsize=7.5)
        if ws and eb * es > 0:
            nshared[0] += 1
    lim = 55
    ax.axhline(0, color="k", lw=0.6); ax.axvline(0, color="k", lw=0.6)
    ax.fill_between([0, lim], 0, lim, color="#fde0dd", alpha=0.6, zorder=0)
    ax.fill_between([-lim, 0], -lim, 0, color="#fde0dd", alpha=0.6, zorder=0)
    ax.plot([-lim, lim], [-lim, lim], color="gray", lw=0.6, ls=":")
    ax.set_xlim(-lim, 30); ax.set_ylim(-35, 30)
    ax.text(2, 26, "both over-estimate\n(shared error, same sign)", fontsize=8)
    ax.text(-53, -3, "both under-estimate", fontsize=8, va="top")
    ax.set_xlabel("BSE-low signed error (pp)"); ax.set_ylabel("calibrated SE-low signed error (pp)")
    ax.set_title(f"(b) Shared error: {nshared[0]} of 7 wrong stops have\nsame-sign BSE and SE errors")
    # (c) per specimen errors
    ax = fig.add_subplot(gs[0, 4:6])
    x = 0; ticks = []; labels = []
    for sp in SPECIMENS:
        rr = [roi for roi in ROIS if REG[roi]["specimen"] == sp]
        for roi in rr:
            r = ADA[roi]; e = fnum(r["error_pp"]); acc = r["accepted"] == "True"
            ax.bar(x, e, color=SPEC_COL[sp] if acc else "white", edgecolor=SPEC_COL[sp], hatch=None if acc else "//", lw=1.2)
            ticks.append(x); labels.append(code(roi, sp).split("-")[1]); x += 1
        es = [fnum(ADA[roi]["error_pp"]) for roi in rr if ADA[roi]["accepted"] == "True"]
        ax.text(x - 2.5, 43, f"{sp}\nacc. MAE {np.mean(es):.1f} pp", ha="center", fontsize=8, color=SPEC_COL[sp], fontweight="bold")
        x += 0.8
    ax.axhline(TOL, color="gray", ls=":", lw=1)
    ax.set_xticks(ticks); ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylim(0, 50); ax.set_ylabel("|error| of v1 output (pp)")
    ax.set_title("(c) Per-specimen |error| of frozen v1\n(hatched = abstained)")
    # (d) gross failure AsCast_Detail_Nital
    roi = "AsCast_Detail_Nital"; r = ADA[roi]; p = by["METRIX_pair"][roi]
    img = disp(raw(roi, "bse_low"))
    panels = [(img, "gray", "BSE-low input"),
              (overlay(img, MASK[(roi, "bse_low")]), None, f"BSE-low mask {fnum(r['low_pred']):.3f}"),
              (overlay(disp(raw(roi, "se_low")), MASK[(roi, "se_low")], col=(0.2, 1, 0.3)), None,
               f"SE-low mask raw {fnum(r['se_raw']):.3f}\n(calibrated {fnum(r['se_pred']):.3f})"),
              (LAB[roi], "gray", f"Reference {fnum(r['reference_fraction']):.3f}")]
    for k, (a, cm, t) in enumerate(panels):
        ax = fig.add_subplot(gs[1, k] if k < 4 else gs[1, k])
        ax.imshow(ds(a), cmap=cm, interpolation="nearest" if a.dtype == bool else "antialiased"); noax(ax)
        ax.set_title(t, fontsize=8.5)
        if k == 0:
            ax.set_ylabel("(d) AsCast\nDetail_Nital", color=SPEC_COL["AsCast"], fontweight="bold")
    ax = fig.add_subplot(gs[1, 4:6]); noax(ax)
    ax.text(0.0, 0.5,
            f"Gross segmentation failure (AsCast_Detail_Nital)\n"
            f"  D_low = {fnum(r['mask_risk_low_se']):.2f} > T = 0.70\n"
            f"  frozen v1: requested BSE-high (D_high = {fnum(r['mask_risk_high_se']):.2f}),\n"
            f"             then ABSTAIN — correct refusal\n"
            f"  pair fusion (always accept): {fnum(p['prediction_fraction']):.3f}\n"
            f"             error {fnum(p['error_pp']):.1f} pp  → wrong stop\n\n"
            f"v1 wrong stops (accepted, |error| > 5 pp): 7 of 12\n" +
            "\n".join(f"  {short(q, REG[q]['specimen'])[:18]:<18s} {REG[q]['specimen']:<10s} {fnum(ADA[q]['error_pp']):5.1f} pp"
                      for q in ROIS if ADA[q]["wrong_stop"] == "True"),
            family="DejaVu Sans Mono", fontsize=8, va="center", transform=ax.transAxes,
            bbox=dict(boxstyle="round", fc="#fff4f0", ec="#d55e00"))
    fig.suptitle("Fig. 4  Failure modes of frozen METRIX v1 (5 pp tolerance). Images show the measurement disagrees with the "
                 "reference annotation;\nthey cannot establish the physical cause (annotation error vs segmentation bias). "
                 "Labels: Cast/0h/9h = AsCast/Q980_0h_WC/Q980_9h_AC; D/O = Detail/Overview; N/V = Nital/Vilella.", y=0.99, fontsize=11)
    save(fig, "fig4_failures.png")


# ================================================================== Fig 5
def fig5():
    fig = plt.figure(figsize=(14, 9.6))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.3, 0.85], hspace=0.42, wspace=0.35)
    ax = fig.add_subplot(gs[0, 0:2])
    y = np.arange(len(ROIS))[::-1]
    names = []
    for yi, roi in zip(y, ROIS):
        r = ADA[roi]; sp = REG[roi]["specimen"]
        req = "bse_high" in r["requested"]
        fl, fh, rf = fnum(r["fused_low_se"]), fnum(r["fused_high_se"]), fnum(r["reference_fraction"])
        if not req:
            ax.axhspan(yi - 0.45, yi + 0.45, color="#eeeeee", zorder=0, hatch="///", ec="#cccccc", lw=0)
        ax.plot([fl, fh], [yi, yi], color="gray", lw=1.5, zorder=1)
        ax.scatter(fl, yi, marker="o", s=40, c="white", edgecolors="k", zorder=3)
        ax.scatter(fh, yi, marker="s", s=40, c=("k" if req else "#888888"), zorder=3)
        ax.scatter(rf, yi, marker="*", s=110, c="#d62728", zorder=4)
        names.append(f"{sp} | {short(roi, sp)}")
    ax.set_yticks(y); ax.set_yticklabels(names, fontsize=8)
    ax.set_xlabel("carbide area fraction")
    ax.set_title("(a) Low-dwell estimate vs updated with BSE-high vs reference\n(grey hatched rows = RETROSPECTIVE – not acquired by policy)")
    ax.legend(handles=[plt.Line2D([], [], marker="o", ls="", mfc="white", mec="k", label="BSE-low + SE-low (fused_low_se)"),
                       plt.Line2D([], [], marker="s", ls="", c="k", label="BSE-high + SE-low (fused_high_se)"),
                       plt.Line2D([], [], marker="*", ls="", c="#d62728", ms=11, label="reference annotation")],
              loc="upper center", bbox_to_anchor=(0.45, -0.12), ncol=3, fontsize=7.5, frameon=False)
    # (b) error change
    ax = fig.add_subplot(gs[0, 2])
    for yi, roi in zip(y, ROIS):
        r = ADA[roi]; req = "bse_high" in r["requested"]; rf = fnum(r["reference_fraction"])
        el, eh = abs(fnum(r["fused_low_se"]) - rf) * 100, abs(fnum(r["fused_high_se"]) - rf) * 100
        d = eh - el
        ax.barh(yi, d, color=("#2a9d8f" if d < 0 else "#d55e00") if req else "#cccccc",
                hatch=None if req else "///", edgecolor="k" if req else "#999999", lw=0.6)
        b, a = el <= TOL, eh <= TOL
        flag = "" if b == a else ("  ✓→5pp" if a else "  ✗ leaves 5pp")
        ax.text(max(d, 0) + 0.2, yi, f"{el:.1f}→{eh:.1f}{flag}", va="center", fontsize=7)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_yticks(y); ax.set_yticklabels([])
    ax.set_xlim(-8, 6)
    ax.set_xlabel("Δ|error| after BSE-high (pp)\n(negative = improvement)")
    ax.set_title("(b) Error change (|err| before→after, pp)")
    # (c) cost
    ax = fig.add_subplot(gs[0, 3])
    for yi, roi in zip(y, ROIS):
        pair = cost(roi, "bse_low") + cost(roi, "se_low"); hi = cost(roi, "bse_high")
        req = "bse_high" in ADA[roi]["requested"]
        ax.barh(yi, pair, color="#4c72b0")
        ax.barh(yi, hi, left=pair, color="#dd8452" if req else "#dddddd", hatch=None if req else "///", edgecolor="#999999", lw=0.4)
    ax.set_xscale("log"); ax.set_xlim(3e5, 2e7)
    ax.set_yticks(y); ax.set_yticklabels([])
    ax.set_xlabel("cost proxy (dwell µs × pixels, log)")
    ax.set_title("(c) Cost: pair vs + BSE-high")
    ax.legend(handles=[Patch(fc="#4c72b0", label="BSE-low + SE-low"), Patch(fc="#dd8452", label="+ BSE-high (acquired)"),
                       Patch(fc="#dddddd", hatch="///", ec="#999999", label="+ BSE-high (retrospective)")],
              fontsize=7, loc="lower right")
    # summary text
    n_changed = sum(1 for roi in ROIS if (abs(fnum(ADA[roi]["fused_low_se"]) - fnum(ADA[roi]["reference_fraction"])) * 100 <= TOL)
                    != (abs(fnum(ADA[roi]["fused_high_se"]) - fnum(ADA[roi]["reference_fraction"])) * 100 <= TOL))
    # (d) image pair
    roi = "Q980_9h_AC_Overview_Nital"; sp = REG[roi]["specimen"]; r = ADA[roi]
    sl = (slice(300, 556), slice(300, 556))
    for k, v in enumerate(["bse_low", "bse_high"]):
        ax = fig.add_subplot(gs[1, k]); a = disp(raw(roi, v))
        ax.imshow(a, cmap="gray"); noax(ax)
        ax.add_patch(plt.Rectangle((sl[1].start, sl[0].start), 256, 256, fill=False, ec="yellow", lw=1.2))
        nm = "BSE-low" if v == "bse_low" else "BSE-high"
        ax.set_title(f"{nm}, dwell {REG[roi]['views'][v]['dwell_s']*1e6:g} µs, cost {cost(roi, v):,.0f}\n"
                     f"mask fraction {MASK[(roi, v)].mean():.3f}", fontsize=8.5)
        if k == 0:
            ax.set_ylabel(f"(d) {sp}\n{short(roi, sp)}", color=SPEC_COL[sp], fontweight="bold")
        ax2 = fig.add_subplot(gs[1, 2 + k])
        ax2.imshow(overlay(a[sl], MASK[(roi, v)][sl]), interpolation="nearest"); noax(ax2)
        ax2.set_title(f"{nm} zoom (256×256 px) + mask", fontsize=8.5)
    fig.text(0.5, 0.005,
             f"Ref. {fnum(r['reference_fraction']):.3f}; fused_low_se {fnum(r['fused_low_se']):.3f} → fused_high_se {fnum(r['fused_high_se']):.3f} "
             f"(retrospective; v1 accepted at low dwell). Across 12 ROIs the 5 pp within/outside status changes for {n_changed} ROI(s).",
             ha="center", fontsize=8.5)
    fig.suptitle("Fig. 5  Value of additional acquisition (BSE-high, 10 µs). Only AsCast_Detail_Nital was escalated by frozen v1; "
                 "all other BSE-high results are retrospective.", y=0.995)
    save(fig, "fig5_additional_acquisition.png")
    return n_changed


# ================================================================== Fig 6
def fig6():
    fig, (ax, axw) = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw=dict(width_ratios=[2.2, 1]))
    xs = []; x = 0; lab = []; lab2 = []
    miss_meas = miss_u1 = 0
    for sp in SPECIMENS:
        for roi in [q for q in ROIS if REG[q]["specimen"] == sp]:
            t = U1T5[roi]
            f = fnum(t["estimate"]); rf = fnum(t["reference_fraction"])
            mlo, mhi = fnum(t["meas_interval_lo"]), fnum(t["meas_interval_hi"])
            ulo, uhi = max(0.0, fnum(t["interval_lo"])), min(1.0, fnum(t["interval_hi"]))
            ax.add_patch(plt.Rectangle((x - 0.32, ulo), 0.64, uhi - ulo, fc="#c6dbef", ec="#6baed6", zorder=1))
            ax.plot([x, x], [mlo, mhi], color="#08519c", lw=5, solid_capstyle="butt", zorder=2)
            ax.scatter(x, f, marker="_", s=300, c="k", lw=2, zorder=3)
            mm = not (mlo <= rf <= mhi); mu = not (ulo <= rf <= uhi)
            miss_meas += mm; miss_u1 += mu
            ax.scatter(x, rf, marker="*", s=150, c="#d62728" if (mm or mu) else "#2ca02c", edgecolors="k", lw=0.5, zorder=4)
            if mu:
                ax.annotate("outside U1\nenvelope", (x, rf), xytext=(0, -24), textcoords="offset points", ha="center",
                            fontsize=7, color="#d62728")
            elif mm:
                ax.annotate("outside\nimage-only", (x, rf), xytext=(0, 9), textcoords="offset points", ha="center",
                            fontsize=7, color="#d62728")
            xs.append(x); lab.append(f"{short(roi, sp)}"); lab2.append(f"{sp} | {short(roi, sp)}"); x += 1
            axw.barh(len(xs) - 1, fnum(t["half_width_pp"]), color="#c6dbef", ec="#6baed6")
            axw.barh(len(xs) - 1, fnum(t["u_meas_pp"]), color="#08519c", height=0.45)
            axw.text(fnum(t["half_width_pp"]) + 0.3, len(xs) - 1, f"{fnum(t['half_width_pp']):.1f} / {fnum(t['u_meas_pp']):.1f}",
                     va="center", fontsize=7.5)
        ax.text(x - 2.5, 1.02, sp, ha="center", color=SPEC_COL[sp], fontweight="bold", transform=ax.get_xaxis_transform())
        x += 0.7
    ax.set_xticks(xs); ax.set_xticklabels([l.replace("_", "\n") for l in lab], fontsize=7.5)
    ax.set_ylim(0, 0.8); ax.set_ylabel("carbide area fraction")
    ax.legend(handles=[plt.Line2D([], [], marker="_", ls="", c="k", ms=14, mew=2, label="estimate f (pair fusion)"),
                       plt.Line2D([], [], color="#08519c", lw=5, label="image-only range f ± u_meas"),
                       Patch(fc="#c6dbef", ec="#6baed6", label="U1 envelope f ± half-width (clipped to [0,1])"),
                       plt.Line2D([], [], marker="*", ls="", c="#2ca02c", ms=11, label="reference (inside both)"),
                       plt.Line2D([], [], marker="*", ls="", c="#d62728", ms=11, label="reference (miss)")],
              loc="upper right", fontsize=7.5, ncol=2)
    ax.set_title(f"(a) Ranges per ROI — misses: image-only {miss_meas}/12, U1 envelope {miss_u1}/12", pad=18)
    axw.set_yticks(range(len(lab))); axw.set_yticklabels(lab2, fontsize=7.5); axw.invert_yaxis()
    axw.axvline(5, color="gray", ls=":", lw=1); axw.text(5.2, -0.6, "τ = 5 pp", fontsize=7.5, color="gray")
    axw.set_xlabel("half-width (pp)")
    axw.set_title("(b) U1 half-width / u_meas (pp)")
    fig.suptitle("Fig. 6  Non-probabilistic ranges, not confidence intervals (METRIX-U1, τ = 5 pp trace)", y=1.0)
    fig.tight_layout()
    save(fig, "fig6_uncertainty.png")
    return miss_meas, miss_u1


# ================================================================== Fig 7
def fig7():
    # random: per-seed values
    seeds = sorted({r["policy"] for r in rnd})
    r_mae = [fnum(psum[s]["mae_pp"]) for s in seeds]
    r_ws = [sum(1 for r in rnd if r["policy"] == s and r["wrong_stop"] == "True") for s in seeds]
    r_cost = [fnum(psum[s]["total_cost_proxy_all_rois"]) for s in seeds]
    P = [("frozen v1 adaptive\n(T=0.70)", "frozen_METRIX_adaptive_v1", "#1f77b4"),
         ("low-dwell pair", "low_dwell_pair", "#7f7f7f"),
         ("always BSE-low", "always_bse_low", "#7f7f7f"),
         ("always BSE-high", "always_bse_high", "#7f7f7f"),
         ("calibrated SE", "calibrated_se", "#7f7f7f"),
         ("training mean", "training_mean", "#7f7f7f"),
         ("equal-cost random\n(20 seeds)", None, "#9467bd"),
         ("U1 τ=5\n(pre-registered)", "METRIX-U1_tau5", "#2ca02c"),
         ("U1 τ=20", "METRIX-U1_tau20", "#98df8a"),
         ("U1 τ=25", "METRIX-U1_tau25", "#98df8a")]
    vals = []
    for name, key, col in P:
        if key is None:
            vals.append((name, col, np.mean(r_mae), np.std(r_mae), 1.0, 0, np.mean(r_ws), np.std(r_ws), np.mean(r_cost), np.std(r_cost)))
        else:
            c = u1cmp[key]
            ws = c["wrong_stops_5pp"]
            ws = fnum(ws) if ws != "" else fnum(c["wrong_stop_all_5pp"]) * 12
            vals.append((name, col, fnum(c["all_region_macro_mae_pp"]), 0, fnum(c["coverage"]), 0, ws, 0, fnum(c["total_cost_proxy"]), 0))
    fig, axs = plt.subplots(1, 4, figsize=(15, 6.2), sharey=True)
    y = np.arange(len(vals))[::-1]
    metr = [(2, 3, "all-region MAE (pp)\n(abstentions scored with fallback estimate)", "{:.2f}"),
            (4, 5, "accepted coverage (fraction of 12 ROIs)", "{:.2f}"),
            (6, 7, "wrong stops (accepted, |err| > 5 pp), count of 12", "{:.1f}"),
            (8, 9, "cumulative cost proxy, all 12 ROIs (×10⁶)", "{:.1f}")]
    for ax, (i, j, t, fmt) in zip(axs, metr):
        for yi, v in zip(y, vals):
            val = v[i] / (1e6 if i == 8 else 1); sd = v[j] / (1e6 if i == 8 else 1)
            ax.barh(yi, val, color=v[1], xerr=sd if sd > 0 else None, capsize=3, edgecolor="k", lw=0.4)
            lbl = fmt.format(val) + (f" ± {fmt.format(sd)}" if sd > 0 else "")
            ax.text(val * 1.02 + (0.02 * ax.get_xlim()[1] if False else 0), yi, " " + lbl, va="center", fontsize=7.5)
        ax.set_title(t, fontsize=9)
        ax.set_xlim(0, ax.get_xlim()[1] * 1.3)
    axs[0].set_yticks(y); axs[0].set_yticklabels([v[0] for v in vals], fontsize=8.5)
    iu = [k for k, v in enumerate(vals) if v[0].startswith("U1 τ=5")][0]
    axs[2].text(1.6, y[iu], "← 0 wrong stops at 0 coverage – not superior", fontsize=8, color="#1a7f1a",
                fontweight="bold", va="center")
    axs[0].axvline(vals[0][2], color="#1f77b4", ls=":", lw=1)
    fig.suptitle("Fig. 7  Policy comparison on 12 specimen-held-out ROIs (5 pp tolerance). Random: mean ± sd over 20 seeds at the v1 budget.",
                 y=1.0)
    fig.tight_layout()
    save(fig, "fig7_policy_comparison.png")
    return dict(random_mae=(np.mean(r_mae), np.std(r_mae)), random_ws=(np.mean(r_ws), np.std(r_ws)),
                random_cost=(np.mean(r_cost), np.std(r_cost)))


# ================================================================== Fig 8
def fig8(rstats, succ, miss):
    c = u1cmp
    v1 = c["frozen_METRIX_adaptive_v1"]
    per_spec = []
    for sp in SPECIMENS:
        rr = [ADA[q] for q in ROIS if REG[q]["specimen"] == sp]
        acc = [fnum(r["error_pp"]) for r in rr if r["accepted"] == "True"]
        allm = np.mean([fnum(by["METRIX_pair"][q]["error_pp"]) if ADA[q]["accepted"] != "True" else fnum(ADA[q]["error_pp"])
                        for q in ROIS if REG[q]["specimen"] == sp])
        per_spec.append(f"{sp}: accepted {len(acc)}/4, accepted MAE {np.mean(acc):.1f} pp")
    rows_ = [
        ("Area fraction in [0,1] per ROI", f"12/12 estimates in [0,1] (e.g. 0.215–0.457)", "Fig 2,6", "PASS"),
        ("Segmentation mask", "BSE Otsu mask per view (frozen fold models); IoU shown", "Fig 2,3,4", "PASS"),
        ("Confidence / reliability score", "reliability = 1 − D (mask disagreement); U1 ranges are non-probabilistic", "Fig 4a,6", "PARTIAL"),
        ("Accept / acquire / abstain", "11 ACCEPT, 1 ACQUIRE→ABSTAIN (AsCast_Detail_Nital)", "Fig 3,4", "PASS"),
        ("Acquisition sequence + cost", "BSE-low → SE-low → [BSE-high]; total 20.55×10⁶ proxy", "Fig 1,5,7", "PASS"),
        ("MAE (pp)", f"all-region {fnum(v1['all_region_macro_mae_pp']):.2f}; accepted {fnum(v1['accepted_macro_mae_pp']):.2f}", "Fig 7", "PASS"),
        ("IoU", f"mean IoU {fnum(psum['METRIX_adaptive']['iou']):.2f} (frozen v1 output masks; policies_summary.csv)", "Fig 2", "PASS"),
        ("Coverage", f"{fnum(v1['coverage']):.3f} (11/12)", "Fig 7", "PASS"),
        ("Wrong stops (5 pp)", f"{int(fnum(v1['wrong_stops_5pp']))} of 12 ROIs (7 of 11 accepted)", "Fig 4,7", "REPORTED (high)"),
        ("Per-specimen results", "\n".join(per_spec), "Fig 4c", "PASS"),
        ("vs training mean /\nalways-low / always-high",
         f"all-region MAE 11.32 vs {fnum(c['training_mean']['all_region_macro_mae_pp']):.2f} / "
         f"{fnum(c['always_bse_low']['all_region_macro_mae_pp']):.2f} / {fnum(c['always_bse_high']['all_region_macro_mae_pp']):.2f}",
         "Fig 7", "PASS (better)"),
        ("vs equal-budget random", f"MAE 11.32 vs {rstats['random_mae'][0]:.2f}±{rstats['random_mae'][1]:.2f}; "
         f"wrong stops 7 vs {rstats['random_ws'][0]:.1f}±{rstats['random_ws'][1]:.1f}", "Fig 7",
         "NOT BETTER on MAE;\n1 fewer wrong stop"),
        ("Recognize difficult cases,\nnot discard nearly everything",
         "v1 abstains only on the gross failure (1/12) but makes 7 wrong stops;\nU1 τ=5 abstains on 12/12 (0 coverage)",
         "Fig 4,7", "PARTIAL (v1) / FAIL (U1 τ=5)"),
        ("Successful accepts (≤5 pp)", f"{len(succ)}: " + ", ".join(succ[:2]) + ",\n   " + ", ".join(succ[2:]), "Fig 3", "4 of 12"),
    ]
    fig, ax = plt.subplots(figsize=(15, 9.5)); noax(ax)
    col_w = [0.20, 0.52, 0.07, 0.21]
    hdr = ["Official requirement", "Actual number / artefact (frozen v1 unless stated)", "Figure", "Status"]
    tab = ax.table(cellText=[list(r) for r in rows_], colLabels=hdr, colWidths=col_w, cellLoc="left", bbox=[0, 0, 1, 0.95])
    tab.auto_set_font_size(False); tab.set_fontsize(8.3); tab.scale(1, 2.6)
    for (i, j), cell in tab.get_celld().items():
        cell.set_edgecolor("#bbbbbb")
        cell.get_text().set_fontweight("bold" if (i == 0 or j == 3) else "normal")
        if i == 0:
            cell.set_facecolor("#333333"); cell.get_text().set_color("white"); cell.get_text().set_fontweight("bold")
        elif j == 3:
            s = rows_[i - 1][3]
            cell.set_facecolor("#d9f0d3" if s.startswith("PASS") else ("#fde0dd" if ("NOT" in s or "FAIL" in s) else "#fff3cd"))

            cell.get_text().set_fontweight("bold")
    ax.set_title("Fig. 8  Requirements trace: official Challenge 3.19 requirements → measured numbers "
                 "(PASS only where a number exists)", fontsize=11)
    save(fig, "fig8_requirements.png")


if __name__ == "__main__":
    only = set(sys.argv[1:])
    run = lambda n: (not only) or (n in only)  # noqa: E731
    succ = []
    if run("1"): fig1()
    if run("2"): fig2()
    if run("3") or run("8"): succ = fig3() if run("3") else [r for r in ROIS if ADA[r]["accepted"] == "True" and fnum(ADA[r]["error_pp"]) <= TOL]
    if run("4"): fig4()
    if run("5"): print("5pp status changes:", fig5())
    miss = None
    if run("6"): miss = fig6(); print("misses (image-only, U1):", miss)
    rs = None
    if run("7") or run("8"): rs = fig7(); print("random:", rs)
    if run("8"): fig8(rs, succ, miss)

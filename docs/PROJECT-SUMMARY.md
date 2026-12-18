# METRIX — Reliability-Aware Microstructure Analysis

**dFRYX LAB · Microscopy Hackathon 3 · Challenge 3.19 “Know When to Stop” · Project summary, 18 Dec 2026**

> Rendered 2-page PDF: [`PROJECT-SUMMARY.pdf`](PROJECT-SUMMARY.pdf). The PDF and this file are generated from one source by `scripts/build_project_summary.py`.

**Status (18 Dec 2026).** Controlled, retrospective proof of concept on the official starter data. The outer test was exposed before the design freeze, so every outer number is retrospective; effective n = 3 specimens. **Frozen METRIX v1 is not better than equal-cost random upgrades on all-region error.** The project owner holds final acceptance authority.

## 1. Challenge and Expected Output (Challenge 3.19, Know When to Stop)

> “Build a workflow that estimates eutectic-carbide area fraction, reports uncertainty, and decides whether to accept the measurement, request another available observation or flag an unreliable result. […] A useful result is an executable notebook and decision trace showing when extra observations help and when they do not. Compare measurement error, accepted-region coverage, wrong-stop rate and cumulative observation cost against fixed acquisitions and random upgrades. Evaluate on held-out specimens and include the training-average fraction as a sanity baseline.” Requirement-by-requirement evidence: `docs/EXPECTED-OUTPUT-MATRIX-FINAL.md` (8 PASS, 5 PARTIAL; R7 is PASS for the comparison and FAIL for superiority over random).

## 2. Scientific problem

Carbide area fraction in high-chromium cast iron is a pixel count, but SEM contrast changes with detector (SE/BSE), dwell, specimen state and etchant, so a plausible segmentation can be systematically wrong on an unseen specimen. The question is whether the instrument can tell, from the views it has acquired, when the evidence is sufficient, and whether one more (expensive) view would change the answer.

## 3. Approach (frozen METRIX v1, T = 0.70, fixed on training-only inner validation)

- Data: 3 specimens (AsCast, Q980_0h_WC, Q980_9h_AC), 12 ROIs, 4 registered views each (SE/BSE × low/high dwell). Specimen-held-out folds; labels are read only by the evaluator after each decision.
- Otsu segmentation per view; BSE fractions are used raw; SE-low receives one additive offset fitted on training specimens only. Estimate = mean of BSE and calibrated SE.
- Stage 1 buys the cheap pair BSE-low + SE-low and computes D = 1 − IoU(mask_BSE, mask_SE). D ≤ 0.70 → **ACCEPT**; otherwise **REQUEST** BSE-high; if still D > 0.70 → **ABSTAIN** (flag as unreliable).
- Cost = documented dwell-based proxy, dwell [µs] × pixel count summed over the requested views (not time or dose). Wrong stop = ACCEPT with |error| > 5 pp.

## 4. Software

- **METRIX Workbench** (`workbench/serve.py --port 8765`, no API key): replays recorded views as a sequential acquisition (unacquired views return HTTP 403) and shows the per-step decision trace and cost. Evaluation mode reveals the reference only after the decision; a Benchmark tab shows the comparison. At start-up it re-checks all 12 ROIs against the frozen `results/v1_outer/rows.csv` (12/12, 0 mismatches).
- **METRIX-U1 supplement** (`claude_u1/`; retrospective; runs next to frozen v1 and does not replace it): reports u_sens, u_det and a training-observed bias envelope B_train through an access-logged sequential store, shown in the Workbench “U1 supplement” tab. Corrections: `claude_u1/METRIX-U1-CORRECTIONS-v1.0.1.md`.
- Executed notebooks with stored outputs: `notebooks/02_METRIX_v1_results.executed.ipynb` (recomputes all policies from `rows.csv`), `01_getting_started.executed.ipynb` and `03_METRIX_supplementary.ipynb`.

## 5. Actual results (12 held-out ROIs, tolerance 5 pp, macro over specimens)

| Policy | Coverage | All-region MAE (pp) | Accepted MAE (pp) | Wrong stops | Cost proxy (×10⁶) |
|---|---:|---:|---:|---:|---:|
| Training mean (sanity baseline) | 12/12 | 14.26 | 14.26 | 12 | 5.0 |
| Always BSE-low (fixed) | 12/12 | 15.67 | 15.67 | 9 | 5.0 |
| Always BSE-high (fixed) | 12/12 | 14.41 | 14.41 | 8 | 130.9 |
| Calibrated SE-low alone (fixed) | 12/12 | 10.19 | 10.19 | 8 | 10.1 |
| Low-dwell pair BSE+SE, fused (fixed) | 12/12 | 11.30 | 11.30 | 8 | 10.1 |
| Equal-cost random upgrades (20 seeds) | 12/12 | 11.27 ± 0.06 | 11.27 ± 0.06 | 8 | 20.6 |
| **METRIX v1 adaptive (frozen)** | **11/12** | **11.32** | **8.20** | **7** | **20.6** |
| METRIX-U1, τ = 5 pp (supplement) | 0/12 | 11.30 | — | 0 | 10.1 |

Sources: `results/v1_outer/policies_summary.csv`, `claude_u1/results/u1_comparison.csv`. Random = mean ± SD over seeds 0–19. U1 accepts nothing, so its 0 wrong stops come at 0 coverage and are **not** superior performance.

## 6. Benchmark comparison

![fig7_policy_comparison](../claude_u1/figures/fig7_policy_comparison.png)

**Fig. 1** (`claude_u1/figures/fig7_policy_comparison.png`). Error, coverage, wrong stops and cost proxy for frozen v1 against fixed acquisitions, equal-cost random upgrades, the training mean and U1. “Immediate abstention” is a post-hoc comparator (same decisions, no BSE-high purchase), not frozen v1.

- **Versus random:** at equal cost, v1 all-region MAE is 11.32 pp vs 11.27 ± 0.06 pp, so v1 is **not better**. Its accepted-MAE advantage (8.20 pp at coverage 11/12) comes mostly from abstaining on the one gross failure; 7/11 acceptances are wrong at 5 pp.
- **Versus fixed acquisitions and the sanity baseline:** v1 is lower than always-low (15.67), always-high (14.41, at 6.4× the cost) and the training mean (14.26). The low-dwell pair alone gives 11.30 pp at half the v1 cost; the best fixed choice is calibrated SE-low (10.19 pp).

## 7. Failure analysis: when extra observations help and when they do not

![fig4_failures](../claude_u1/figures/fig4_failures.png)

**Fig. 2** (`claude_u1/figures/fig4_failures.png`). Wrong stops: agreement despite error, shared error, the gross failure, per-specimen error.

- **Shared bias is invisible to the gate.** All 4 Q980_9h_AC ROIs are accepted and all 4 exceed 5 pp (accepted MAE 13.11 pp); e.g. Q980_9h_AC_Detail_Vilella is accepted with a 20.9 pp error.
- **The gate does catch the gross failure.** AsCast_Detail_Nital (D_low 0.925, D_high 0.924) is escalated, then abstained, which avoids accepting a 40.5 pp error. It is the only REQUEST in the frozen run.
- **Extra observation rarely helps.** Retrospectively, adding BSE-high improved |error| by mean +0.84 pp (median +0.09; 7/12 improved; range −0.75 to +7.49) and changed **0/12** 5 pp outcomes at about 12.5× the per-ROI cost. On the one ROI v1 escalated it did not help (−0.16 pp).
- **Why (U1):** detector agreement cannot reveal an error shared by both detectors (an algebraic identity), and the training-observed bias, 11.6–14.6 pp, exceeds the 5 pp tolerance in every fold. U1 ranges are non-probabilistic and **not** confidence intervals (reference inside the envelope for 10/12 ROIs).

## 8. Contribution

A working, traceable accept / request / abstain loop with replayed acquisition, a complete benchmark against the controls named in the challenge, and a clearly reported negative result: a cheap complementary detector is a better buy than high dwell, but agreement-based reliability gates miss shared specimen bias, so “knowing when to stop” needs information that detector agreement cannot supply.

## 9. Limitations

- n = 3 specimens and 12 ROIs: descriptive statements only, no significance or confidence-interval claims. The outer test was exposed before the freeze, so all outer results are retrospective.
- Reference annotations are approximate; “error” means disagreement with them. SE-high is never used by v1. Cost is a proxy, not acquisition time or dose. No prospective acquisition test was possible.
- Uncertainty is reported but not calibrated (R2 PARTIAL); 0/3 specimens reach 5 pp all-region MAE.

## 10. Reproduction

`$env:PYTHONPATH='src'; python scripts/run_outer.py --data data/processed --output results/v1_outer` · `python claude_u1/verify_u1_v101.py` · `python claude_u1/make_figures.py` · `python workbench/serve.py --port 8765` · executed notebooks 01–03. Data: Zenodo doi:10.5281/zenodo.21931379. Code: https://github.com/dFRYXlab/METRIX.

## 11. Claude attribution

Frozen METRIX v1 is deterministic and uses no LLM at runtime (development agents are listed in `docs/AGENT-EXECUTION-LOG.md`). The METRIX-U1 supplement and its corrections, the figure set in `claude_u1/figures/`, the Workbench U1 integration, the Expected Output matrix, this summary and the presentation video were produced with Claude (Anthropic; Opus 5.5, `claude-opus-5-5`, in Claude Code) under owner direction. The Claude usage cost of this work is not verified in this document.

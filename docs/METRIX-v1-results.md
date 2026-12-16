# METRIX v1 — Outer Evaluation Results and Decision Traces

- Project: **METRIX — Reliability-Aware Microstructure Analysis** (3.19 Know When to Stop, dFRYX LAB)
- Procedure frozen in `docs/v1-freeze.md` before running `scripts/run_outer.py`; run once, single seed for deterministic policies + 20 seeds for equal-cost random comparator.
- Outputs: `results/v1_outer/{rows.csv,random_rows.csv,threshold_sensitivity_rows.csv,policies_summary.csv,budget_sweep.csv,summary.json}`.
- **Outer-test exposure disclosure:** `scripts/diagnose_views.py` earlier printed evaluator-only outer-test view predictions and labels for all 12 ROIs. The outer test is **not pristine**. No outer outcome was used to fit parameters or choose T=0.70 (chosen on training-only inner validation), but the team had seen outer summaries. Treat these numbers as retrospective/exploratory validation, not pristine held-out confirmation.

## 1. Method in one paragraph

Each image is normalized by its own 1st/99th percentiles (image-only). Each view gets an Otsu threshold with bright/dark polarity fitted on training ROI masks only (all four views selected dark = carbide below threshold in every outer fold). `bse_low` and `bse_high` fractions are used raw; `se_low` receives a single additive offset fitted on specimen-held-out cross-fitted training records (outer-fold offsets: -26.01 pp when AsCast held out, -23.00 pp when Q980_0h_WC held out, -17.76 pp when Q980_9h_AC held out). METRIX always acquires the cheap pair `bse_low + se_low`, fuses the two fractions by their mean, and measures cross-detector mask disagreement `D = 1 - IoU(mask_bse, mask_se)`. If `D <= 0.70`, it stops and accepts the paired low+SE fraction; otherwise it acquires `bse_high`, fuses high+SE, and accepts only if `D_high <= 0.70`, else abstains. No label enters evidence or decisions; labels are read only after decisions by the evaluator. No LLM/Claude was used ($0); the pipeline is API-key-free and deterministic.

## 2. Main outer results (3 specimen-held-out folds, 12 ROIs, tolerance 5 pp)

Metrics follow `docs/evaluation.md`: fraction MAE in percentage points over accepted ROIs, macro-averaged after averaging within each specimen; coverage = accepted / all ROIs; wrong-stop reported as fraction of all ROIs and fraction of accepted ROIs (macro over specimens); cost proxy total = sum over all 12 ROIs of `dwell_s * 1e6 * pixel_count` over distinct requested views. All deterministic rows have coverage 1.0 except `METRIX_adaptive`.

| Policy | Coverage | Accepted MAE (pp) | IoU | Wrong-stop / all | Wrong-stop / accepted | Total cost proxy | Cost vs always-high |
|---|---:|---:|---:|---:|---:|---:|---:|
| Training mean (starter control) | 1.00 | 14.26 | null | 1.00 | 1.00 | 5,033,165 | 3.8% |
| Always low BSE (Otsu) / `METRIX_fixed_low` | 1.00 | 15.67 | 0.480 | 0.75 | 0.75 | 5,033,165 | 3.8% |
| Always high BSE (Otsu) / `METRIX_fixed_high` | 1.00 | 14.41 | 0.566 | 0.67 | 0.67 | 130,862,285 | 100% |
| Starter quality gate (batch, 50% upgrades) | 1.00 | 15.09 | 0.525 | 0.75 | 0.75 | 67,947,725 | 51.9% |
| Starter quality gate + abstain | 0.33 | 35.33 | 0.297 | 0.33 | 1.00 | 67,947,725 | 51.9% |
| Starter random upgrade, seed 17 | 1.00 | 14.43 | 0.552 | 0.58 | 0.58 | 67,947,725 | 51.9% |
| `METRIX_se_calibrated` (SE offset only, low+SE charged) | 1.00 | **10.19** | 0.361 | 0.67 | 0.67 | 10,066,330 | 7.7% |
| `METRIX_pair` (BSE low + SE calibrated fused, stop) | 1.00 | 11.30 | 0.480 | 0.67 | 0.67 | 10,066,330 | 7.7% |
| `METRIX_high_pair` (adds high BSE, high+SE fused) | 1.00 | 10.46 | 0.566 | 0.67 | 0.67 | 135,895,450 | 103.8% |
| **`METRIX_adaptive` (T=0.70, frozen primary)** | **0.92** | **8.20** | **0.521** | **0.58** | **0.61** | **20,552,090** | **15.7%** |
| Equal-cost random escalation to METRIX_adaptive (seeds 0-19, mean +/- sd) | 1.00 | 11.27 +/- 0.06 (range 11.19-11.34) | 0.487 +/- 0.004 | 0.67 | 0.67 | 20,552,090 (identical per seed) | 15.7% |

Key facts:
- The **cheap cross-detector pair** (`bse_low + se_low`, cost 7.7% of always-high) reduces macro MAE from 15.67 pp (always low BSE) to 11.30 pp (paired fusion) and 10.19 pp (calibrated SE fraction alone). This is the robust positive result: adding the cheap complementary detector with a one-parameter SE offset is far more cost-effective than escalating to high-dwell BSE (which costs 13x more for 14.41 pp raw / 10.46 pp high+SE fused).
- `METRIX_adaptive` accepts 11/12 ROIs at 8.20 pp accepted MAE and 0.583 wrong-stop of all ROIs (0.611 of accepted), at total cost 20.55M = 15.7% of always-high. It escalates one ROI (`AsCast_Detail_Nital`, D_low=0.925) and **correctly abstains** on it after `D_high=0.924`, avoiding a gross accepted error (40.5 pp if accepted; its Stage-1 pair error would have been 40.4 pp). At equal cost, random escalation attains 11.27 pp full coverage and 0.67 wrong-stop, so the gate adds value over random for this one gross failure.
- **Honest limits:** the gate is still weak. It catches only the single gross AsCast failure; it misses all 4 accepted ROIs of Q980_9h_AC (all >5 pp wrong, MAE 13.11 pp) and 2/4 of Q980_0h_WC. Accepted wrong-stop remains 0.611. Its benefit appears only because one ROI had extreme disagreement (D=0.925); with only 12 outer ROIs the confidence interval is wide and this is not a reliable uncertainty estimate.
- `METRIX_se_calibrated` has lower MAE than `METRIX_pair` (10.19 vs 11.30) but much lower segmentation IoU (0.361 vs 0.480), because its mask is the SE mask; the pair keeps the BSE mask and fusion fraction. Both are reported; BSE mask is preferred for segmentation quality.

### Per-specimen results for the primary policies

| Specimen | Policy | Coverage | Accepted MAE (pp) | IoU | Wrong/all | Wrong/accepted | Total cost proxy |
|---|---|---:|---:|---:|---:|---:|---:|
| AsCast | `METRIX_adaptive` | 0.75 | 3.17 | 0.618 | 0.25 | 0.33 | 13,841,203 |
| AsCast | `METRIX_pair` | 1.00 | 12.47 | 0.495 | 0.50 | 0.50 | 3,355,443 |
| AsCast | `METRIX_se_calibrated` | 1.00 | 11.27 | 0.413 | 0.50 | 0.50 | 3,355,443 |
| Q980_0h_WC | `METRIX_adaptive` | 1.00 | 8.32 | 0.487 | 0.50 | 0.50 | 3,355,443 |
| Q980_0h_WC | `METRIX_pair` | 1.00 | 8.32 | 0.487 | 0.50 | 0.50 | 3,355,443 |
| Q980_0h_WC | `METRIX_se_calibrated` | 1.00 | 5.81 | 0.375 | 0.50 | 0.50 | 3,355,443 |
| Q980_9h_AC | `METRIX_adaptive` | 1.00 | 13.11 | 0.458 | 1.00 | 1.00 | 3,355,443 |
| Q980_9h_AC | `METRIX_pair` | 1.00 | 13.11 | 0.458 | 1.00 | 1.00 | 3,355,443 |
| Q980_9h_AC | `METRIX_se_calibrated` | 1.00 | 13.50 | 0.294 | 1.00 | 1.00 | 3,355,443 |

## 3. Decision traces for all 12 ROIs (`METRIX_adaptive`, T=0.70)

`low` = raw Otsu BSE-low fraction; `SE raw` = raw Otsu SE-low fraction; `SE cal` = offset-calibrated SE; `high` = raw Otsu BSE-high; `ref` = reference magenta fraction; `pred` = reported fraction (fused low+SE when accepted at low stage, fused high+SE when escalated/abstained); `Dlow` = 1 - IoU(BSE-low mask, SE mask); `Dhigh` = 1 - IoU(BSE-high mask, SE mask); errors > 5 pp in accepted stages are marked **wrong stop**.

| Specimen | ROI | low % | SE raw % | SE cal % | high % | ref % | pred % | err pp | Dlow | Dhigh | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| AsCast | Detail_Nital | 11.0 | 58.3 | 32.3 | 10.7 | 62.0 | 21.5 | 40.5 | 0.925 | 0.924 | escalate -> **abstain** (high-se disagree) |
| AsCast | Detail_Vilella | 49.1 | 68.0 | 42.0 | 51.2 | 45.8 | 45.5 | 0.3 | 0.514 | 0.489 | accept low+SE |
| AsCast | Overview_Nital | 37.8 | 55.8 | 29.8 | 40.4 | 41.1 | 33.8 | 7.3 | 0.681 | 0.599 | accept low+SE (**wrong stop**) |
| AsCast | Overview_Vilella | 36.6 | 58.4 | 32.3 | 36.2 | 32.5 | 34.5 | 1.9 | 0.659 | 0.635 | accept low+SE |
| Q980_0h_WC | Detail_Nital | 53.8 | 60.6 | 37.6 | 55.3 | 41.7 | 45.7 | 4.0 | 0.522 | 0.482 | accept low+SE |
| Q980_0h_WC | Detail_Vilella | 57.0 | 53.2 | 30.2 | 53.9 | 40.0 | 43.6 | 3.6 | 0.501 | 0.499 | accept low+SE |
| Q980_0h_WC | Overview_Nital | 48.8 | 52.0 | 29.0 | 48.8 | 21.8 | 38.9 | 17.1 | 0.623 | 0.609 | accept low+SE (**wrong stop**) |
| Q980_0h_WC | Overview_Vilella | 46.0 | 47.4 | 24.4 | 46.3 | 26.5 | 35.2 | 8.6 | 0.619 | 0.592 | accept low+SE (**wrong stop**) |
| Q980_9h_AC | Detail_Nital | 33.5 | 53.4 | 35.7 | 30.6 | 27.8 | 34.6 | 6.8 | 0.674 | 0.676 | accept low+SE (**wrong stop**) |
| Q980_9h_AC | Detail_Vilella | 39.9 | 58.2 | 40.4 | 41.4 | 19.3 | 40.2 | 20.9 | 0.539 | 0.518 | accept low+SE (**wrong stop**) |
| Q980_9h_AC | Overview_Nital | 33.9 | 55.2 | 37.4 | 18.9 | 20.9 | 35.7 | 14.8 | 0.684 | 0.769 | accept low+SE (**wrong stop**) |
| Q980_9h_AC | Overview_Vilella | 33.1 | 47.9 | 30.1 | 32.4 | 21.6 | 31.6 | 10.0 | 0.618 | 0.612 | accept low+SE (**wrong stop**) |

Observations from traces:
- The calibrated SE fraction is much closer to the reference than raw SE on average, but both BSE and SE still over-estimate on Q980_9h_AC (all four ROIs; systematic specimen-level bias not visible in mask disagreement).
- Dlow for the accepted Q980_9h_Overview_Nital (0.684) is close to the 0.70 threshold, yet its high-stage disagreement is worse (0.769); escalating at T=0.65 would have abstained there too (sensitivity below).
- Only AsCast_Detail_Nital has D > 0.70 at the low stage; it is also the largest error (40.5 pp). The one escalation/abstention happens to target the worst case, but a single case cannot establish a calibrated reliability score.

## 4. Threshold sensitivity (outer, all thresholds reported; T=0.70 frozen before outer run)

| Threshold T | Coverage | Accepted MAE (pp) | IoU | Wrong/all | Wrong/accepted | Escalated ROIs | Total cost proxy |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.25 | 2.07 | 0.649 | 0.00 | 0.00 | 12 | 135,895,450 |
| 0.55 | 0.33 | 8.31 | 0.526 | 0.08 | 0.33 | 8 | 93,952,410 |
| 0.60 | 0.50 | 9.82 | 0.555 | 0.25 | 0.61 | 8 | 93,952,410 |
| 0.65 | 0.75 | 8.81 | 0.528 | 0.42 | 0.61 | 5 | 62,495,130 |
| **0.70** | **0.92** | **8.20** | **0.521** | **0.58** | **0.61** | **1** | **20,552,090** |
| 0.75-0.90 | 0.92 | 8.20 | 0.521 | 0.58 | 0.61 | 1 | 20,552,090 |
| 0.95 | 1.00 | 11.30 | 0.480 | 0.67 | 0.67 | 0 | 10,066,330 |

At very strict T=0.50 all 12 ROIs escalate and only 3 are accepted, giving very low accepted MAE 2.07 at near always-high cost (135.9M) — this is not a useful operating point. T=0.70-0.90 are identical because only one ROI has Dlow > 0.70. The primary T=0.70 sits on a wide stable plateau (0.70-0.90), reducing cherry-picking concern. T=0.65 has lower coverage (0.75 vs 0.92), higher accepted MAE (8.81 vs 8.20) and triple the cost (62.5M vs 20.55M), so it is dominated by the frozen T=0.70 on these data; thresholds below 0.65 cost far more for limited error gain.

### Scientific figures (all under `results/v1_outer/`)

| Figure | What it shows |
|---|---|
| `error_cost_coverage.png` | Error–cost–coverage trade-off: fixed controls, pair/calibrated/high pair, adaptive threshold sweep, equal-cost random and starter controls |
| `decision_trace.png` | Per-ROI adaptive errors and the weak relation between `D_low` and error |
| `segmentation_overlays.png` | Real SEM crops for four cases (accurate stop, two wrong stops, correct abstention), detector masks and disagreement map, reference annotations (evaluation only) |
| `risk_coverage.png` | Post-hoc threshold sensitivity as a risk–coverage operating curve with policy reference points |
| `per_specimen_performance.png` | Accepted MAE and coverage by held-out specimen for key policies |
| `decision_trace_examples.png` | Step-by-step success, wrong-stop failure, and escalation/abstention traces with actual fractions and costs |

## 5. Budget sweep: random escalation vs adaptive

Random escalation of k ROIs per specimen fold (20 seeds each; total 3k escalated ROIs across 12; predictions are Stage-1 fusion for non-escalated, Stage-2 fusion for escalated; always accept), mean over seeds:

| Random upgrades per fold k | Escalated ROIs (of 12) | Coverage | Accepted MAE (pp) | IoU | Wrong/all | Wrong/accepted | Total cost proxy |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 1.00 | 11.30 | 0.480 | 0.67 | 0.67 | 10,066,330 |
| 1 | 3 | 1.00 | 11.03 | 0.502 | 0.67 | 0.67 | 41,523,610 |
| 2 | 6 | 1.00 | 10.74 | 0.525 | 0.67 | 0.67 | 72,980,890 |
| 3 | 9 | 1.00 | 10.59 | 0.545 | 0.67 | 0.67 | 104,438,170 |
| 4 | 12 | 1.00 | 10.46 | 0.566 | 0.67 | 0.67 | 135,895,450 |

The equal-cost random comparator in the main table is different from k-per-fold: it chooses the same fold-specific escalation count as METRIX_adaptive (1 escalation total, in the AsCast fold) at seeds 0-19; its total cost is exactly 20,552,090 every seed, macro MAE 11.27 +/- 0.06, coverage 1.0, wrong-stop 0.67. So at equal total cost, METRIX_adaptive has lower accepted MAE (8.20 vs 11.27) and lower wrong-stop of all ROIs (0.58 vs 0.67) but lower coverage (0.92 vs 1.0) because it abstains on the escalated ROI. Random k-per-fold upgrading never reaches 8.20 pp even at always-high cost (best 10.46 pp), because fused high+SE remains biased on Q980 specimens.

## 6. Inner-validation findings that motivated the frozen design (training-only)

From `results/v1_inner` (24 fold-context rows; 3 outer contexts x 2 inner specimens x 4 ROIs; inner model trains on one specimen):

| Candidate / pooled inner metric | MAE (pp) | Notes |
|---|---:|---|
| Otsu BSE raw `bse_low` / `bse_high` | 15.67 / 14.41 | matches outer fixed baselines |
| Otsu SE raw `se_low` | 22.87 | large positive bias (+22.26 pp mean on 24 rows) |
| Otsu SE + additive offset, `se_low` | 11.68 | improves every specimen |
| Mean(BSE low raw, SE calibrated) on inner rows | 11.61 | cost ~2x always-low, 7.7% of always-high |
| Mean(BSE high raw, SE calibrated) on inner rows | 10.87 | cost near always-high |
| Inner mask-disagreement gate (T=0.70) | 11.63 all / 9.00 accepted at cov 0.92 | cost 41.1M, worse cost-effectiveness than pair fusion on inner |
| Fitted-threshold candidates | worse than Otsu on inner (e.g. fitted base 22.8-36.3 pp across configs) | rejected; Otsu retained |

The original v1 ridge risk heads (4 training ROIs in inner loop) overfit and were often inverted (e.g. risk_low 0.0 on an ROI with 51.1 pp error; stage-2 AUROC mostly poor). v1 was redesigned to use only one calibration parameter (SE offset) and one interpretable reliability signal (cross-detector mask disagreement). This negative history is part of the scientific result: small-n reliability learning is fragile; simple cross-detector measurement + fusion is more trustworthy.

## 7. Limitations and honest interpretation

- **Tiny benchmark:** 3 specimens, 12 ROIs, 4 starter views each. One ROI changes coverage by 8.3 pp and macro MAE materially; no confidence intervals or significance claims are warranted.
- **Previously exposed outer test:** see top disclosure. This is not a pristine hidden test; the frozen procedure was followed after exposure, and all thresholds/seeds are reported.
- **Wrong-stop remains high:** 0.611 of accepted predictions exceed the 5 pp tolerance (macro), mostly due to Q980_9h_AC where every ROI is over-estimated. Mask disagreement is not a calibrated uncertainty measure and does not detect systematic specimen-level bias.
- **Cost is a proxy:** dwell seconds x pixels, not microscope time or electron dose. `se_low` cost equals `bse_low` for the standard crop; high BSE costs ~20-33x low depending on dwell. `METRIX_adaptive` cost is dominated by the one high-view escalation.
- **Masks approximate:** starter masks are approximate annotations; only the magenta `EutecticCarbides_all` class is the target. Otsu segmentation IoU is modest (0.46-0.57 for BSE masks).
- **No Extended Track data used:** all numbers are on the 48 starter images; Full Dataset feasibility is separate (`docs/FULL-DATASET-FEASIBILITY.md`).
- **No Claude/LLM contribution:** $0 spent; METRIX v1 is fully deterministic and reproducible without an API key. Any future Agentic Decision Layer must be an additive, logged layer that never gates these core results.

## 8. Reproduce

```powershell
$env:PYTHONPATH='src'
python scripts/run_v1_inner.py --data data/processed --output results/v1_inner
python scripts/run_outer.py --data data/processed --output results/v1_outer
```

`run_v1_inner.py` guards against reading outer-test labels; `run_outer.py` guards every fitting/evidence call to training ROIs only. Both use only numpy/scipy/Pillow already in the starter environment, plus pytest for tests. Full suite verified: **33 passed** (11 METRIX tests in `tests/test_v1.py` + 22 starter tests).

**Clean-clone verification (17 Dec 2026):** a fresh clone of the public repository `https://github.com/dFRYXlab/METRIX` (commit `c13031b`, frozen pipeline code identical to current) passed all 33 tests and reproduced both frozen evaluations exactly: `summary.json`, `policies_summary.csv`, `rows.csv`, `threshold_sensitivity_rows.csv`, `budget_sweep.csv`, `random_rows.csv` for outer, and `summary.json`, `rows.csv`, `view_metrics.csv` for inner were equal to the frozen outputs. Notebooks 01 and 02 were executed cell-by-cell in the local verification harness (not a Colab cloud run): notebook 01 ran real segmentation and policy evaluation on both synthetic demo and public starter data; notebook 02 recomputed all policy metrics and the 20-seed random distribution from the per-ROI rows and matched `summary.json`. `scripts/plot_v1_scientific.py` re-derived the four training-only fold models, asserted every selected prediction/decision against `rows.csv`, and produced the four additional figures. See `docs/VERIFICATION-REPORT.md` and `docs/EXPECTED-OUTPUT-CHECKLIST.md`.

## 9. Deliverables and companion files

- `docs/PROJECT-SUMMARY.pdf` and `docs/PROJECT-SUMMARY.md` — rendered 2-page project documentation and editable source
- `docs/METRIX-Presentation.pptx` and `docs/METRIX-Presentation.pdf` — 11-slide presentation
- `docs/VIDEO-SCRIPT.md` — 2:40 video script with disclosure footer and recording notes
- `docs/TALLY-SUBMISSION.md` — Tally form draft answers (repo/doc/presentation links live; video and human-only fields pending)
- `docs/FULL-DATASET-FEASIBILITY.md` — Extended Track assessment (not adopted; alignment UNCONFIRMED)
- `docs/AGENT-EXECUTION-LOG.md` — free-model/subagent record and Claude $0 ledger
- `docs/EXPECTED-OUTPUT-CHECKLIST.md` — item-by-item 3.19 Expected Output evidence map
- `docs/VERIFICATION-REPORT.md` — clean-clone, determinism, summary audit and notebook verification evidence
- `docs/CLAUDE-USAGE-PROPOSAL.md` — pending proposal only; no Claude call authorized or made
- `docs/AWARD-ALIGNMENT.md` — evidence-based alignment to official award categories
- `scripts/plot_v1_results.py` and `scripts/plot_v1_scientific.py` — table-only and real-image scientific figures
- `notebooks/02_METRIX_v1_results.ipynb` — frozen results summary, independent metric recomputation, and optional live replay into a temporary directory

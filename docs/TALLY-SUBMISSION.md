# METRIX — Tally Submission Draft (https://tally.so/r/rD64k2)

> One form per project. Fill only after the public GitHub repo (`https://github.com/dFRYXlab/METRIX`), 2-page doc, and 2–3 min video links are live. Keep answers within Tally character limits; do not claim pristine outer-test confirmation.

## Project identity

- **Project name:** METRIX
- **Full title:** METRIX — Reliability-Aware Microstructure Analysis
- **Team / Lab:** dFRYX LAB
- **Challenge:** 3.19 — Know When to Stop
- **Repository:** https://github.com/dFRYXlab/METRIX
- **README:** https://github.com/dFRYXlab/METRIX/blob/main/README.md
- **Notebook (Colab, read-only frozen results):** https://colab.research.google.com/github/dFRYXlab/METRIX/blob/main/notebooks/02_METRIX_v1_results.ipynb
- **Notebook (Colab, starter walkthrough):** https://colab.research.google.com/github/dFRYXlab/METRIX/blob/main/notebooks/01_getting_started.ipynb
- **Project documentation (≤2 pages):** https://github.com/dFRYXlab/METRIX/blob/main/docs/PROJECT-SUMMARY.pdf (raw PDF: https://github.com/dFRYXlab/METRIX/raw/main/docs/PROJECT-SUMMARY.pdf)
- **Video (2–3 min max):** [public YouTube/Drive link — TO ADD after recording]
- **Presentation:** https://github.com/dFRYXlab/METRIX/blob/main/docs/METRIX-Presentation.pdf (editable `.pptx` in the same folder)

## Short summary (final ~790 characters; safe option)

METRIX is a reliability-aware SEM metrology loop for eutectic-carbide area fraction in high-chromium cast iron. It first buys a cheap cross-detector pair (low-dwell BSE + SE), calibrates SE with a training-only offset, and checks mask disagreement D = 1 − IoU. If D ≤ 0.70 it accepts; else it buys high-dwell BSE, accepts only if disagreement stays low, else abstains. On the frozen starter evaluation (3 specimen-held-out folds, 12 ROIs), the cheap pair reaches 11.30 pp MAE at 7.7% of always-high cost; the adaptive policy accepts 11/12 ROIs at 8.20 pp MAE and 15.7% cost, versus 11.27 pp for equal-cost random. The gate catches the single gross failure but misses systematic bias on Q980_9h_AC; wrong-stop is 0.61 of accepted ROIs. Deterministic, API-key-free, $0 Claude/API.

## Extended summary (if the form has a larger limit)

METRIX is a reliability-aware SEM metrology loop for eutectic-carbide area fraction in high-chromium cast iron. It always buys a cheap cross-detector pair (low-dwell BSE + low-dwell SE), calibrates SE with one additive offset fitted on training specimens only, and compares the two masks. If cross-detector disagreement D = 1 − IoU is at most 0.70, it stops and accepts; otherwise it acquires high-dwell BSE and accepts only if disagreement stays low, else abstains. On the frozen starter evaluation (3 specimen-held-out folds, 12 ROIs), the cheap pair reaches 11.30 pp MAE at 7.7% of always-high cost; the adaptive policy accepts 11/12 ROIs at 8.20 pp MAE and 20.55M cost proxy (15.7% of always-high), versus equal-cost random 11.27 pp with full coverage. The gate correctly abstains on the single gross failure but misses systematic bias on Q980_9h_AC; wrong-stop remains 0.61 of accepted ROIs. No LLM was used ($0).

## Human-only fields to complete before pressing Submit

- **Submitter name / team members:** [FILL — legal/display names as they should appear on the form]
- **Affiliation:** [FILL]
- **Role:** [FILL]
- **Participation site / location:** [FILL]
- **Public video pitch link (YouTube public or unlisted, 2–3 min max):** [FILL after recording]
- **Integrity agreement:** I/we confirm this is one form for project 3.19 METRIX, all links are public, the outer-test exposure and Standard Starter data scope are disclosed, and no pre-hackathon METRIX work is claimed. [HUMAN CONFIRMATION REQUIRED]
- **Do not:** submit a second 3.19 form, claim pristine held-out confirmation, claim Extended Track adoption, or claim real acquisition time/electron dose from the cost proxy.

## Disclosures (answer honestly in the form)

- **Pre-hackathon work:** METRIX concept, code, runs, and results were produced during Microscopy Hackathon 3 (16–18 Dec 2026); only the organizer-provided starter and public HCCI dataset existed beforehand.
- **Outer-test exposure:** an earlier evaluator-only diagnostic printed outer-test predictions/labels for all 12 ROIs before the frozen run. T = 0.70 and all modeling choices were fixed on training-only inner validation before the frozen outer run; these results are retrospective validation, not pristine held-out confirmation.
- **Data used:** Standard Starter Evaluation only: 48 starter images + 12 shared masks from the HCCI dataset (CC BY 4.0, DOI 10.5281/zenodo.21931379). The 774-image Full Dataset was inspected read-only for feasibility only; Extended Track is not adopted, alignment is unconfirmed, and no extended images were trained on or tuned on.
- **LLM/API usage:** no Claude API/Code was used in v1; 0 prompts, 0 tokens, $0 actual spend. Free TokenRouter models (DeepSeek 1017, GLM 5.3 Flash, DeepSeek 1214) were used for subagent audits and documentation only; failures and transfer caps are recorded in `docs/AGENT-EXECUTION-LOG.md`. The shipped pipeline is deterministic and API-key-free.
- **Cost metric:** dwell-based proxy `dwell_s × 1e6 × pixels` over distinct requested views on the 1024×1024 crop; not real acquisition time or electron dose.
- **Limitations:** 3 specimens, 12 ROIs, approximate annotations, single frozen run, weak reliability gate with high wrong-stop; controlled proof of concept only.

## Optional award notes (only if the form asks)

- Relevant specialized awards: Theia Scientific outstanding AI microscopy; Zurich Instruments cross-correlative; DECTRIS; JEOL; npj Computational Materials. Primary target: Overall Winner (Quantum Design Award). No features were added solely for awards.

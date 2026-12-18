# METRIX scientific poster (ISO A0 portrait)

| File | What it is |
|---|---|
| `METRIX-Poster-A0.pdf` | Print-ready, 841 × 1189 mm, 1 page. Text is vector (TrueType Times New Roman Bold embedded); figures are embedded at about 240 dpi at placed size. |
| `METRIX-Poster-A0.png` | 150 dpi preview (4966 × 7021 px). |
| `METRIX-Poster-A0.pptx` | Editable source: one A0 slide with the same layout (python-pptx text boxes and placed images, Times New Roman Bold). The workflow diagram is a 300 dpi PNG in the PPTX; it is vector in the PDF. |
| `build_poster.py` | Reproducible builder for all three files. |
| `assets/` | Images exactly as placed (resized copies of the source figures), the QR code and the workflow diagram. They are regenerated on every build. |

## Rebuild

```
C:\Python314\python.exe poster\build_poster.py            # full build (about 1.5–3 min)
C:\Python314\python.exe poster\build_poster.py --layout   # layout/fit check only
```

The script reads the current figure PNGs at build time, so rerunning it picks up regenerated figures. If a figure's aspect ratio changes, `fit()` shrinks the figures in a column until the poster fits inside the 24 mm margin, and the log line `fit: ...` reports the scale that was used.
Requirements: matplotlib, Pillow, numpy, python-pptx, qrcode (all already installed; nothing was installed for this poster).

## Visual sources (actual outputs only; nothing synthesised)

- Section 4: `claude_u1/figures/fig2_segmentation.png` (real BSE-low SEM crops, Otsu masks, reference, FP/FN maps).
- Section 5: `claude_u1/figures/fig4_failures.png`.
- Section 6: `claude_u1/figures/fig7_policy_comparison.png`.
- Section 7: `claude_u1/figures/fig6_uncertainty.png`.
- Left column under section 9: `workbench/docs/screenshots/final-2026-12-18/ui_c_abstain_AsCast_Detail_Nital_1920x1080.png`. This is the actual Workbench screenshot (1920 × 1080) of REQUEST BSE-high → ABSTAIN.
- Section 3: the workflow diagram is drawn by `draw_workflow()` and follows frozen v1 `decide_final` (T = 0.70).
- The QR code encodes `https://github.com/dFRYXlab/METRIX`. It is generated with the installed `qrcode` package.

## Where the numbers come from

All numbers are copied from these files; none are computed in the poster script:
- `docs/EXPECTED-OUTPUT-MATRIX-FINAL.md`: 8 PASS / 5 PARTIAL; R7 superiority FAIL; 11.32 vs 11.27 pp; 7/11 wrong acceptances; status change for 0/12.
- `claude_u1/figures/CAPTIONS.md`: Fig. 2 errors 0.3, 17.1 and 10.0 pp; 4/12 successes; D_low range 0.54–0.68; 6/7 same-sign errors; D_low 0.92; the Fig. 7 table.
- `README.md`: training-observed bias 11.6–14.6 pp; U1 τ = 5 accepts 0/12.

## Known limitations of the poster

- Fig. 7 (section 6) and Fig. 2 (placed at 84 % of column width by `fit()`) have small internal labels. A 2 × 2 re-layout of Fig. 7 was requested but was not done before the deadline.
- Figure-internal labels are smaller than the 28 pt body text (about 10–16 pt at print size) because whole multi-panel figures are placed at column width. They stay legible at reading distance but not at 1.5 m.
- Fonts in PowerPoint: the PPTX uses explicit line breaks, wrapped with the same font metrics as the PDF. Small reflow differences are possible on systems without Times New Roman.
- The poster is a draft for owner review and is not approved for printing or submission.

"""Build the METRIX presentation from frozen results and figures."""

from __future__ import annotations

import csv
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "v1_outer"
DEST = ROOT / "docs" / "METRIX-Presentation.pptx"

NAVY = RGBColor(0x0B, 0x13, 0x2B)
PANEL = RGBColor(0x14, 0x22, 0x45)
TEAL = RGBColor(0x2A, 0x9D, 0x8F)
AMBER = RGBColor(0xF4, 0xA2, 0x61)
RED = RGBColor(0xD6, 0x28, 0x28)
WHITE = RGBColor(0xF8, 0xF9, 0xFA)
MUTED = RGBColor(0xAA, 0xB3, 0xC5)
BLACK = RGBColor(0x10, 0x16, 0x24)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY
    return s


def tb(s, left, top, width, height, text="", size=18, color=WHITE, bold=False, align=PP_ALIGN.LEFT,
       font="Segoe UI", anchor=MSO_ANCHOR.TOP, italic=False):
    box = s.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    r.font.name = font
    return box


def rect(s, left, top, width, height, fill=PANEL, line=None, radius=True):
    shape = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                               Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.2)
    if radius:
        try:
            shape.adjustments[0] = 0.08
        except Exception:
            pass
    return shape


def bullets(s, left, top, width, height, items, size=16, color=WHITE, spacing=8, bullet_color=None):
    box = s.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    first = True
    for item in items:
        text, lvl = item if isinstance(item, tuple) else (item, 0)
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = 0
        p.space_after = Pt(spacing)
        marker = "  ▸  " if lvl == 0 else "      –  "
        r = p.add_run()
        r.text = marker + text
        r.font.size = Pt(size if lvl == 0 else size - 2)
        r.font.color.rgb = color if lvl == 0 else MUTED
        r.font.name = "Segoe UI"
        if lvl == 0 and bullet_color is not None:
            pass
    return box


def header(s, kicker, title, num):
    tb(s, 0.55, 0.32, 9.5, 0.3, kicker.upper(), size=10.5, color=TEAL, bold=True)
    tb(s, 0.55, 0.62, 11.8, 0.7, title, size=28, color=WHITE, bold=True)
    tb(s, 12.25, 0.38, 0.6, 0.3, f"{num:02d}", size=10.5, color=MUTED, align=PP_ALIGN.RIGHT)
    line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.36), Inches(12.23), Inches(0.025))
    line.fill.solid(); line.fill.fore_color.rgb = TEAL; line.line.fill.background()


def footer(s, text="dFRYX LAB · METRIX · Challenge 3.19 Know When to Stop"):
    tb(s, 0.55, 7.14, 8.5, 0.25, text, size=9, color=MUTED)
    tb(s, 9.1, 7.14, 3.7, 0.25, "Standard Starter data only · outer test not pristine", size=9, color=AMBER, align=PP_ALIGN.RIGHT)


def picture(s, path, left, top, max_w, max_h):
    path = Path(path)
    with Image.open(path) as im:
        w, h = im.size
    scale = min(max_w / w, max_h / h)
    w_in, h_in = w * scale, h * scale
    x = left + (max_w - w_in) / 2
    y = top + (max_h - h_in) / 2
    s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w_in), Inches(h_in))
    return x, y, w_in, h_in


def table(s, left, top, width, height, data, col_widths=None, header_row=True, font_size=11.5, highlight_row=None,
          align_right_from=1):
    rows, cols = len(data), len(data[0])
    shape = s.shapes.add_table(rows, cols, Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(width * cw / total)
    for r, row in enumerate(data):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.fill.solid()
            if r == 0 and header_row:
                cell.fill.fore_color.rgb = TEAL
            elif highlight_row is not None and r == highlight_row:
                cell.fill.fore_color.rgb = RGBColor(0x3A, 0x1A, 0x1A)
            else:
                cell.fill.fore_color.rgb = PANEL if r % 2 == 0 else RGBColor(0x10, 0x1B, 0x38)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c < align_right_from else PP_ALIGN.RIGHT
            if r == 0:
                p.alignment = PP_ALIGN.LEFT if c == 0 else (PP_ALIGN.CENTER if c == cols - 1 and cols > 4 else PP_ALIGN.RIGHT)
            run = p.add_run()
            run.text = str(val)
            run.font.size = Pt(font_size)
            run.font.name = "Segoe UI"
            run.font.color.rgb = WHITE
            if r == 0 or (highlight_row is not None and r == highlight_row):
                run.font.bold = True
    return tbl


# ---------------------------------------------------------------- slide 1: title
s = slide()
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.22), Inches(7.5))
bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
tb(s, 0.9, 1.1, 11.5, 0.35, "dFRYX LAB  ·  MICROSCOPY HACKATHON 3  ·  CHALLENGE 3.19", size=13, color=TEAL, bold=True)
tb(s, 0.9, 1.7, 11.8, 1.2, "METRIX", size=78, color=WHITE, bold=True)
tb(s, 0.92, 2.95, 11.6, 0.6, "Reliability-Aware Microstructure Analysis", size=32, color=AMBER, bold=False)
tb(s, 0.92, 3.75, 11.0, 0.8, "Know when to stop: a cheap cross-detector check before expensive high-dwell imaging", size=18, color=MUTED, italic=True)
# accent cards
cards = [("27.9%", "lower MAE than always-low BSE (2/3 specimens)\n15.67 → 11.30 pp at 7.7% cost; worse on Q980 9h AC"), ("8.20 pp", "adaptive accepted MAE at cov 11/12\nall-region 11.32 ≈ pair/random 11.27"), ("0.61", "wrong-stop among accepted (macro)\npooled 7/11 = 0.636; honest weak gate")]
for i, (big, small) in enumerate(cards):
    x = 0.92 + i * 4.05
    rect(s, x, 4.95, 3.75, 1.42, fill=PANEL)
    tb(s, x + 0.18, 5.05, 3.4, 0.5, big, size=26, color=TEAL if i < 2 else RED, bold=True)
    tb(s, x + 0.18, 5.55, 3.45, 0.75, small, size=10.5, color=MUTED)
tb(s, 0.92, 6.75, 11.5, 0.3, "Deterministic · reproducible without an API key · $0 Claude/API spend · Standard Starter data only", size=11, color=MUTED)

# ---------------------------------------------------------------- slide 2: problem
s = slide(); header(s, "The scientific problem", "A simple pixel count with a dangerous tail", 2)
bullets(s, 0.65, 1.7, 6.2, 4.9, [
    ("Measure eutectic-carbide area fraction in high-chromium cast iron", 0),
    ("Contrast shifts with detector (SE/BSE), dwell time, specimen state and etching", 0),
    ("A plausible segmentation can be systematically wrong on an unseen specimen", 0),
    ("Challenge asks: estimate fraction, report reliability, and decide accept / acquire / abstain", 0),
    ("Cost in replay is a dwell-based proxy — not microscope time or electron dose", 0),
], size=16.5, spacing=16)
# right panel
rect(s, 7.2, 1.75, 5.55, 4.95, fill=PANEL)
tb(s, 7.45, 1.95, 5.05, 0.4, "THE METRIX QUESTION", size=11, color=TEAL, bold=True)
tb(s, 7.45, 2.38, 5.05, 1.3, "Can a cheap detector cross-check certify a measurement — or should we buy more signal?", size=21, color=WHITE, bold=True)
bullets(s, 7.45, 3.75, 5.0, 2.8, [
    ("3 specimens · 12 ROIs · 4 views each (SE/BSE × low/high dwell)", 0),
    ("1024×1024 common crop · specimen-held-out folds", 0),
    ("Tolerance 5 percentage points · macro over specimens", 0),
    ("Goal: lower error at lower cost without hiding wrong stops", 0),
], size=13.5, spacing=10, color=MUTED)
footer(s)

# ---------------------------------------------------------------- slide 3: protocol / disclosure
s = slide(); header(s, "Evaluation protocol", "Design frozen after earlier exposure; outer run once — disclosed", 3)
# left column protocol cards
cards = [
    ("SPLIT", "Leave-one-specimen-out: 3 folds. Every view and ROI of a held-out specimen is excluded from fitting and tuning."),
    ("COST PROXY", "dwell seconds × 10⁶ × pixels, summed over distinct requested views on the 1024×1024 crop."),
    ("METRICS", "Fraction MAE (pp), accepted coverage, IoU, wrong-stop / all ROIs and / accepted ROIs; cumulative cost."),
]
for i, (lab, body) in enumerate(cards):
    y = 1.72 + i * 1.34
    rect(s, 0.65, y, 6.25, 1.17, fill=PANEL)
    tb(s, 0.85, y + 0.12, 1.5, 0.3, lab, size=11, color=TEAL, bold=True)
    tb(s, 0.85, y + 0.42, 5.9, 0.72, body, size=12.5, color=WHITE)
# right panel disclosure
rect(s, 7.2, 1.72, 5.5, 2.55, fill=RGBColor(0x3A, 0x1A, 0x1A), line=RED)
tb(s, 7.42, 1.88, 5.05, 0.35, "OUTER-TEST EXPOSURE DISCLOSURE", size=11, color=AMBER, bold=True)
tb(s, 7.42, 2.28, 5.05, 1.85, "An earlier evaluator-only diagnostic printed held-out predictions and labels for all 12 ROIs. The design was frozen on training-only inner validation AFTER that exposure; the frozen outer evaluation was then run once. The outer test is NOT pristine; all results are retrospective/post-hoc.", size=12.5, color=WHITE)
rect(s, 7.2, 4.45, 5.5, 2.25, fill=PANEL)
tb(s, 7.42, 4.6, 5.05, 0.35, "CONTROLS REPORTED", size=11, color=TEAL, bold=True)
bullets(s, 7.42, 4.98, 5.0, 1.65, [
    ("Training mean, always-low, always-high", 0),
    ("Starter fitted + Otsu quality gate & abstain", 0),
    ("Random upgrades, seeds 0–19 + budget sweep", 0),
    ("Threshold sensitivity T = 0.50–0.95", 0),
], size=12.5, spacing=5, color=MUTED)
footer(s)

# ---------------------------------------------------------------- slide 4: method
s = slide(); header(s, "Frozen METRIX v1 method", "Buy the cheap pair first; escalate only on disagreement", 4)
# pipeline boxes
steps = [
    ("1", "Otsu per view", "Image-only 1st/99th percentile normalization. Polarity fitted on training masks only; all views select dark carbide."),
    ("2", "Calibrate SE", "BSE raw. One additive SE offset from training residuals (Otsu image-only, so cross-fit = training mean; pooled zero by construction; per-specimen bias −11.3/−2.2/+13.5 pp)."),
    ("3", "Stage 1 — cheap pair", "Always acquire bse_low + se_low (flowchart allowed BSE-low alone; kept as comparator 15.67 pp). Fuse mean; D = 1 − IoU(BSE mask, SE mask)."),
    ("4", "Decide", "If D ≤ 0.70: stop, accept. Else acquire bse_high; fuse high+SE; accept only if D_high ≤ 0.70, else ABSTAIN."),
]
for i, (num, title, body) in enumerate(steps):
    x = 0.62 + i * 3.14
    rect(s, x, 1.8, 2.95, 2.35, fill=PANEL, line=TEAL if i in (2, 3) else None)
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.15), Inches(1.95), Inches(0.42), Inches(0.42))
    circ.fill.solid(); circ.fill.fore_color.rgb = TEAL; circ.line.fill.background()
    tf = circ.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = num; r.font.size = Pt(13); r.font.bold = True; r.font.color.rgb = NAVY; r.font.name = "Segoe UI"
    tb(s, x + 0.68, 1.98, 2.1, 0.35, title, size=13.5, color=WHITE, bold=True)
    tb(s, x + 0.16, 2.55, 2.65, 1.5, body, size=11, color=MUTED)
# bottom strip: what was rejected on training-only inner validation
rect(s, 0.62, 4.45, 12.1, 1.75, fill=RGBColor(0x10, 0x1B, 0x38))
tb(s, 0.85, 4.58, 11.6, 0.35, "SELECTION HISTORY — TRAINING-ONLY INNER VALIDATION (NEGATIVE RESULTS KEPT)", size=10.5, color=AMBER, bold=True)
bullets(s, 0.85, 4.98, 11.6, 1.15, [
    ("Fitted thresholds and ridge risk heads overfit tiny folds (risk heads often inverted; fitted base 22.8–36.3 pp) → rejected", 0),
    ("Inner mask-disagreement gate was weak (AUROC ≈ 0.69 for fusion error > 5 pp) → kept as an explicit caveat, fixed T = 0.70 before outer run", 0),
    ("No label enters evidence or decisions; evaluator reads labels only after the decision", 0),
], size=12, spacing=5, color=WHITE)
footer(s)

# ---------------------------------------------------------------- slide 5: results table
s = slide(); header(s, "Frozen outer results", "Most consistent positive result: cheap pair (2/3 specimens)", 5)
data = [
    ["Policy", "Cov.", "All/acc MAE pp", "IoU", "Wrong/all", "Wrong/acc.", "Total cost"],
    ["Training mean", "1.00", "14.26 / 14.26", "—", "1.00", "1.00", "5,033,165"],
    ["Always low BSE", "1.00", "15.67 / 15.67", "0.480", "0.75", "0.75", "5,033,165"],
    ["Always high BSE", "1.00", "14.41 / 14.41", "0.566", "0.67", "0.67", "130,862,285"],
    ["METRIX calibrated SE", "1.00", "10.19 / 10.19", "0.361", "0.67", "0.67", "10,066,330"],
    ["METRIX pair (low+SE)", "1.00", "11.30 / 11.30", "0.480", "0.67", "0.67", "10,066,330"],
    ["Equal-cost random (0–19; 4 subsets)", "1.00", "11.27 / 11.27", "0.487", "0.67", "0.67", "20,552,090"],
    ["METRIX adaptive T=0.70", "0.92", "11.32 / 8.20", "0.521", "0.58", "0.61", "20,552,090"],
]
table(s, 0.6, 1.68, 7.55, 4.45, data, col_widths=[2.15, 0.65, 1.05, 0.7, 0.92, 0.95, 1.35], font_size=11.5, highlight_row=7)
tb(s, 0.62, 6.22, 7.55, 0.8, "Key point: pair 11.30 pp at 7.7% of always-high cost (2/3 specimens; per specimen 12.47/8.32/13.11 — worse than BSE-low 12.72 & high 9.40 on Q980 9h AC). Adaptive all-region MAE 11.32 ≈ random 11.27; accepted 8.20 only at coverage 11/12 (pooled 8.66). Gate is weak: wrong-stop 0.61 macro / 0.636 pooled.", size=10.5, color=AMBER)
callouts = [
    ("27.9%", "lower MAE for the cheap pair than always-low BSE (15.67 → 11.30; 2/3 specimens)", TEAL),
    ("7.7%", "of always-high cost for pair fusion; adaptive uses 15.7%", TEAL),
    ("0.61", "wrong-stop among accepted (macro); pooled 7/11 = 0.636 — reported, not hidden", RED),
]
for i, (big, small, col) in enumerate(callouts):
    y = 1.68 + i * 1.55
    rect(s, 8.45, y, 4.3, 1.38, fill=PANEL)
    tb(s, 8.65, y + 0.12, 1.55, 0.55, big, size=27, color=col, bold=True)
    tb(s, 10.15, y + 0.14, 2.45, 1.1, small, size=11, color=WHITE)
footer(s)

# ---------------------------------------------------------------- slide 6: error-cost-coverage figure
s = slide(); header(s, "Error–cost–coverage trade-off", "Cheap pair beats fixed acquisitions at 7.7% cost", 6)
picture(s, OUT / "error_cost_coverage.png", 0.75, 1.5, 11.85, 5.05)
rect(s, 0.75, 6.62, 11.85, 0.42, fill=RGBColor(0x10, 0x1B, 0x38))
tb(s, 0.9, 6.68, 11.55, 0.32, "Frozen T = 0.70 sits on the red sensitivity path; green dashed = random budget sweep k = 0–4 per fold (20 seeds). Lower-left is better.", size=10.5, color=AMBER, align=PP_ALIGN.CENTER)
footer(s)

# ---------------------------------------------------------------- slide 7: decision trace
s = slide(); header(s, "Decision trace", "Where the gate earns its keep — one gross failure caught", 7)
picture(s, OUT / "decision_trace.png", 0.65, 1.48, 12.0, 5.1)
rect(s, 0.65, 6.62, 12.0, 0.42, fill=RGBColor(0x3A, 0x1A, 0x1A), line=RED)
tb(s, 0.8, 6.68, 11.7, 0.32, "AsCast_Detail_Nital: low BSE 11.0% · raw SE 58.3% · calibrated SE 32.3% · high BSE 10.7% · ref 62.0% → D_low 0.925 → D_high 0.924 → ABSTAIN (avoids ACCEPTING 40.55 pp error; estimate remains in all-region MAE)", size=9.5, color=WHITE, align=PP_ALIGN.CENTER)
footer(s)

# ---------------------------------------------------------------- slide 7: honest weak gate
s = slide(); header(s, "Honest weak-gate result", "Mask disagreement does not see systematic specimen bias", 8)
data = [
    ["Specimen", "Policy", "Cov.", "Accepted MAE", "IoU", "Wrong/all", "Wrong/acc."],
    ["AsCast", "METRIX adaptive", "0.75", "3.17", "0.618", "0.25", "0.33"],
    ["Q980_0h_WC", "METRIX adaptive", "1.00", "8.32", "0.487", "0.50", "0.50"],
    ["Q980_9h_AC", "METRIX adaptive", "1.00", "13.11", "0.458", "1.00", "1.00"],
]
table(s, 0.6, 1.65, 7.3, 1.9, data, col_widths=[1.3, 1.7, 0.7, 1.2, 0.7, 0.9, 0.9], font_size=11.5, highlight_row=3)
bullets(s, 0.65, 3.85, 7.2, 2.9, [
    ("Q980_9h_AC: all four accepted ROIs exceed the 5 pp tolerance — accepted MAE 13.11 pp", 0),
    ("The gate accepts them because both detectors share the same systematic over-estimate", 0),
    ("Wrong-stop remains 0.61 of accepted macro / 0.636 pooled (0.58 of all); matched 144 controls form a 12×12 grid: 7 lower accepted MAE mainly by abstaining the single worst ROI (1/12) — not significance", 0),
    ("Only 12 ROIs / 3 specimens: one case moves coverage by 8.3 pp. D_low AUROC 0.875; nominal ROI-level p=0.0242/0.0485 is exploratory/unclustered; cluster-aware review is descriptive (n=3), confounded with ROI type/etchant; no-Nital 0.667; no specimen-generalizable significance", 0),
    ("Mixed result — cheap pair is the most consistent positive finding (2/3 specimens); reliability gate is weak; upgrade added no decision value at T=0.70 only", 0),
], size=13.5, spacing=10)
rect(s, 8.15, 1.65, 4.6, 5.1, fill=RGBColor(0x3A, 0x1A, 0x1A), line=RED)
tb(s, 8.38, 1.85, 4.15, 0.4, "DO NOT OVERCLAIM", size=12, color=AMBER, bold=True)
tb(s, 8.38, 2.35, 4.15, 2.0, "“Reliability-aware” here means a transparent, label-free decision trace — NOT a calibrated uncertainty estimate and NOT a solved stopping rule.", size=18, color=WHITE, bold=True)
tb(s, 8.38, 4.55, 4.15, 1.9, "The contribution is separating what extra observation buys from what a reliability signal can actually detect. Both the positive and the negative findings are reported.", size=12, color=MUTED)
footer(s)

# ---------------------------------------------------------------- slide 8: sensitivity + budget
s = slide(); header(s, "Sensitivity and cost controls", "Threshold sensitivity, data sparsity and what money buys", 9)
data = [
    ["T", "Cov.", "MAE pp", "Wrong/all", "Wrong/acc.", "Cost proxy"],
    ["0.50", "0.25", "2.07", "0.00", "0.00", "135,895,450"],
    ["0.55", "0.33", "8.31", "0.08", "0.33", "93,952,410"],
    ["0.60", "0.50", "9.82", "0.25", "0.61", "93,952,410"],
    ["0.65", "0.75", "8.81", "0.42", "0.61", "62,495,130"],
    ["0.70–0.90", "0.92", "8.20", "0.58", "0.61", "20,552,090"],
    ["0.95", "1.00", "11.30", "0.67", "0.67", "10,066,330"],
]
table(s, 0.6, 1.65, 6.1, 2.95, data, col_widths=[1.0, 0.7, 0.9, 0.95, 0.95, 1.35], font_size=11.5, highlight_row=5)
tb(s, 0.62, 4.75, 6.05, 1.6, "T = 0.50 escalates all 12 ROIs for 2.07 pp but accepts only 3 (cov 0.25) at near always-high cost. T = 0.70–0.90 give identical decisions because no ROI has D_low between 0.684 and 0.925 (data sparsity, not robustness); T = 0.95 → plain pair. At T=0.70 only, post-hoc immediate abstention cuts cost proxy 51.02% (one bse_high view identity) with same accepted metrics; limits: wrong-stop 0.61/0.636 pooled, cov 11/12, proxy not time/dose, retrospective n≈3; escalation changes decisions at T=0.50/0.60/0.65 (T-grid).", size=9.5, color=MUTED)
data2 = [
    ["Random k/fold", "Escalated", "MAE pp", "Cost proxy"],
    ["k = 0", "0", "11.30", "10,066,330"],
    ["k = 1", "3", "11.03", "41,523,610"],
    ["k = 2", "6", "10.74", "72,980,890"],
    ["k = 3", "9", "10.59", "104,438,170"],
    ["k = 4", "12", "10.46", "135,895,450"],
]
table(s, 0.6, 5.72, 6.1, 1.2, data2, col_widths=[1.5, 0.9, 0.9, 1.4], font_size=9.5)
rect(s, 7.0, 1.65, 5.75, 5.25, fill=PANEL)
tb(s, 7.25, 1.85, 5.2, 0.35, "WHAT THE NUMBERS SAY", size=11, color=TEAL, bold=True)
bullets(s, 7.25, 2.3, 5.2, 4.35, [
    ("Equal-cost random: all-region MAE 11.27 ± 0.06 (only 4 subsets in AsCast fold; exact 12-ROI enum. 11.232 ± 0.187), coverage 1.00, wrong-stop 0.67; adaptive all-region 11.32 ≈ same", 0),
    ("METRIX adaptive: accepted 8.20 at coverage 11/12 (pooled 8.66), wrong-stop 0.58 of all / 0.61 accepted macro", 0),
    ("Random budget sweep never reaches 8.20 pp accepted even at always-high cost (best 10.46 pp) — fused high+SE remains biased on Q980", 0),
    ("Spending more does not fix systematic bias; adaptive accepted gain comes from abstaining on one gross ROI (144-grid: 7 lower, 1 equal, 136 worse; mainly the 1/12 worst-ROI abstention — not a significance test)", 0),
    ("All thresholds/seeds reported; T-grid immediate abstention vs upgrade in supplement; nominal ROI-level reliability p-values exploratory/unclustered", 0),
], size=13, spacing=11, color=WHITE)
footer(s)

# ---------------------------------------------------------------- slide 9: reproducibility / governance
s = slide(); header(s, "Reproducibility and governance", "Deterministic, API-key-free, and transparent about limits", 10)
cards = [
    ("RUN IT", "PYTHONPATH=src\nrun_v1_inner.py → run_outer.py → plot_v1_results.py\n50 tests pass (33 baseline + 17 supplementary)\nNotebooks 01, 02 (frozen) and 03 (supplementary, executed)"),
    ("DATA SCOPE", "Standard Starter only: 48 images, 12 ROIs, 3 specimens, 1024×1024 crop\nExtended Dataset: HOLD / CONDITIONAL GO — not used; no download/processing"),
    ("MODEL / COST LEDGER", "Claude API/Code: 0 prompts, $0 spent, no proposal\nFree TokenRouter models only for audits/docs\nGLM 5.3 Flash audit failed after ~49 min; DeepSeek 1017 audit succeeded but hit transfer cap — recorded in AGENT-EXECUTION-LOG"),
]
for i, (title, body) in enumerate(cards):
    x = 0.62 + i * 4.13
    rect(s, x, 1.7, 3.92, 3.0, fill=PANEL)
    tb(s, x + 0.2, 1.86, 3.5, 0.35, title, size=11.5, color=TEAL, bold=True)
    tb(s, x + 0.2, 2.3, 3.55, 2.25, body, size=11.5, color=WHITE)
rect(s, 0.62, 4.95, 12.1, 1.8, fill=RGBColor(0x3A, 0x1A, 0x1A), line=AMBER)
tb(s, 0.85, 5.1, 11.65, 0.35, "LIMITATIONS KEPT VISIBLE", size=11, color=AMBER, bold=True)
bullets(s, 0.85, 5.48, 11.65, 1.2, [
    ("Tiny benchmark (effective n≈3 specimens / 12 ROIs), approximate masks, single frozen run; cost proxy not time/dose; pooled micro accepted MAE 8.66 vs macro 8.20; D_low confounded with ROI type", 0),
    ("Outer test previously exposed BEFORE design freeze; frozen outer evaluation run once; all results retrospective, not pristine held-out confirmation", 0),
], size=12.5, spacing=6, color=WHITE)
footer(s)

# ---------------------------------------------------------------- slide 10: contribution / close
s = slide()
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.22), Inches(7.5))
bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
tb(s, 0.9, 0.75, 11.5, 0.35, "OUTSTANDING CONTRIBUTION", size=12, color=TEAL, bold=True)
tb(s, 0.9, 1.25, 11.5, 0.8, "Two findings, one honest answer", size=34, color=WHITE, bold=True)
left_items = [
    ("Cheap cross-detector pair works (2/3 specimens)", "Adding se_low with one training offset beats fixed low/high BSE at 7.7% cost; worse than BSE alone on Q980 9h AC. Adaptive accepted 8.20 only at cov 11/12; all-region 11.32 ≈ random 11.27."),
    ("Mask disagreement alone is not enough", "Gate abstains on one gross ROI (avoids accepting 40.55 pp error) but misses Q980 9h AC bias; wrong-stop 0.61/0.636; nominal reliability p-values exploratory/unclustered; upgrade changed no decision at T=0.70 only."),
]
for i, (h, b) in enumerate(left_items):
    y = 2.35 + i * 1.7
    rect(s, 0.9, y, 5.9, 1.45, fill=PANEL)
    tb(s, 1.1, y + 0.15, 5.5, 0.35, h, size=15, color=TEAL if i == 0 else RED, bold=True)
    tb(s, 1.1, y + 0.55, 5.45, 0.8, b, size=12.5, color=WHITE)
rect(s, 7.15, 2.35, 5.25, 3.15, fill=RGBColor(0x10, 0x1B, 0x38))
tb(s, 7.4, 2.55, 4.8, 0.35, "WHY IT MATTERS", size=11, color=AMBER, bold=True)
bullets(s, 7.4, 2.98, 4.8, 2.35, [
    ("Separates what extra observation buys from what a reliability signal detects", 0),
    ("Explains which measurements became more reliable and where abstention is right", 0),
    ("Fully reproducible baseline for honest reliability research", 0),
], size=13, spacing=10, color=WHITE)
tb(s, 0.9, 5.85, 11.5, 0.5, "github.com/dFRYXlab/METRIX  ·  dFRYX LAB  ·  $0 paid API spend", size=20, color=AMBER, bold=True)
tb(s, 0.9, 6.45, 11.5, 0.4, "METRIX — Reliability-Aware Microstructure Analysis  |  Microscopy Hackathon 3, Challenge 3.19", size=11.5, color=MUTED)

prs.save(DEST)
print("wrote", DEST, "slides:", len(prs.slides))

"""Build the 2-page METRIX project documentation PDF from frozen results."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "PROJECT-SUMMARY.pdf"
SUMMARY = ROOT / "results" / "v1_outer" / "summary.json"

W, H = 595.276, 841.89
ML = MR = 34
CW = W - ML - MR

NAVY = HexColor("#0B132B")
TEAL = HexColor("#2A9D8F")
AMBER = HexColor("#B85C00")
AMBER_BRIGHT = HexColor("#F4A261")
RED = HexColor("#B91C1C")
INK = HexColor("#111827")
MUTED = HexColor("#4B5563")
LINE = HexColor("#D7DEE8")
LIGHT = HexColor("#F3F6FA")
TEAL_BG = HexColor("#E7F4F1")
RED_BG = HexColor("#FBEBEB")
AMBER_BG = HexColor("#FFF7E8")
WHITE = HexColor("#FFFFFF")

FONT_DIR = Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("SegoeUI", str(FONT_DIR / "segoeui.ttf")))
pdfmetrics.registerFont(TTFont("SegoeUI-Bold", str(FONT_DIR / "segoeuib.ttf")))
pdfmetrics.registerFont(TTFont("SegoeUI-Italic", str(FONT_DIR / "segoeuii.ttf")))
pdfmetrics.registerFont(TTFont("Consolas", str(FONT_DIR / "consola.ttf")))


def wrap(c, text, font, size, width):
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            trial = cur + " " + word
            if pdfmetrics.stringWidth(trial, font, size) <= width:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def para(c, text, x, y, width, size=8.8, leading=11.2, font="SegoeUI", color=INK):
    lines = wrap(c, text, font, size, width)
    c.setFont(font, size)
    c.setFillColor(color)
    for i, line in enumerate(lines):
        c.drawString(x, y - size * 0.86 - i * leading, line)
    return y - len(lines) * leading


def bullet_list(c, items, x, y, width, size=8.5, leading=10.8, gap=3.2, color=INK, bullet_color=TEAL):
    cy = y
    for item in items:
        c.setFillColor(bullet_color)
        c.circle(x + 2.6, cy - 4.8, 1.6, stroke=0, fill=1)
        ny = para(c, item, x + 9, cy, width - 9, size=size, leading=leading, color=color)
        cy = ny - gap
    return cy


def section(c, num, title, y):
    c.setFillColor(TEAL)
    c.roundRect(ML, y - 12.6, 18, 12.6, 2.2, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont("SegoeUI-Bold", 7.6)
    c.drawCentredString(ML + 9, y - 9.2, f"{num:02d}")
    c.setFillColor(NAVY)
    c.setFont("SegoeUI-Bold", 10.7)
    c.drawString(ML + 24, y - 9.9, title)
    c.setStrokeColor(TEAL)
    c.setLineWidth(0.9)
    c.line(ML, y - 15.6, W - MR, y - 15.6)
    return y - 21.4


def card(c, x, y_top, width, title, body, accent=TEAL, bg=LIGHT, title_size=8.9, body_size=8.1, body_leading=10.3, pad=8):
    inner_w = width - 2 * pad
    body_lines = wrap(c, body, "SegoeUI", body_size, inner_w)
    h = pad * 2 + title_size + 3 + len(body_lines) * body_leading
    c.setFillColor(bg)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.roundRect(x, y_top - h, width, h, 3.5, stroke=1, fill=1)
    c.setFillColor(accent)
    c.roundRect(x, y_top - h, 4.2, h, 2, stroke=0, fill=1)
    c.setFillColor(accent)
    c.setFont("SegoeUI-Bold", title_size)
    c.drawString(x + pad + 3, y_top - pad - title_size * 0.82, title)
    c.setFillColor(INK)
    c.setFont("SegoeUI", body_size)
    first_baseline = y_top - pad - title_size - 3 - body_size * 0.82
    for i, line in enumerate(body_lines):
        c.drawString(x + pad + 3, first_baseline - i * body_leading, line)
    return h


def table(c, data, col_widths, x, y_top, align, row_h=15.2, font_size=7.7, highlight_rows=(), header_bg=NAVY, highlight_bg=TEAL_BG, bold_rows=()):
    assert abs(sum(col_widths) - CW) < 0.5 or True
    total_w = sum(col_widths)
    for r, row in enumerate(data):
        top = y_top - r * row_h
        if r == 0:
            c.setFillColor(header_bg)
        elif r in highlight_rows:
            c.setFillColor(highlight_bg)
        else:
            c.setFillColor(LIGHT if r % 2 == 0 else WHITE)
        c.rect(x, top - row_h, total_w, row_h, stroke=0, fill=1)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.35)
        c.line(x, top - row_h, x + total_w, top - row_h)
        cx = x
        for ci, (val, cw) in enumerate(zip(row, col_widths)):
            font = "SegoeUI-Bold" if (r == 0 or r in bold_rows or r in highlight_rows) else "SegoeUI"
            size = font_size - 0.2 if r == 0 else font_size
            c.setFont(font, size)
            c.setFillColor(WHITE if r == 0 else INK)
            a = align[ci]
            baseline = top - row_h / 2 - size * 0.34
            if a == "l":
                c.drawString(cx + 4, baseline, str(val))
            elif a == "c":
                c.drawCentredString(cx + cw / 2, baseline, str(val))
            else:
                c.drawRightString(cx + cw - 4, baseline, str(val))
            cx += cw
    return y_top - len(data) * row_h


def code_block(c, lines, x, y_top, width, height=None, size=7.7, leading=10.3):
    height = height or (len(lines) * leading + 10)
    c.setFillColor(NAVY)
    c.roundRect(x, y_top - height, width, height, 3.5, stroke=0, fill=1)
    c.setFont("Consolas", size)
    c.setFillColor(HexColor("#E5E7EB"))
    for i, line in enumerate(lines):
        c.drawString(x + 8, y_top - 8 - size * 0.82 - i * leading, line)
    return height


def footer(c, page):
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.line(ML, 32, W - MR, 32)
    c.setFillColor(MUTED)
    c.setFont("SegoeUI", 7.2)
    c.drawString(ML, 21, "dFRYX LAB  ·  METRIX — Reliability-Aware Microstructure Analysis")
    c.setFillColor(AMBER)
    c.setFont("SegoeUI-Bold", 7.2)
    c.drawRightString(W - MR, 21, f"Page {page}/2  ·  Standard Starter data only  ·  outer test not pristine")


# Verify frozen headline numbers before drawing.
s = json.loads(SUMMARY.read_text(encoding="utf-8"))
policies = s["policies"]
ad = policies["METRIX_adaptive"]
pair = policies["METRIX_pair"]
low = policies["METRIX_fixed_low"]
high = policies["METRIX_fixed_high"]
assert ad["n_accepted"] == 11 and round(ad["coverage"], 2) == 0.92
assert round(ad["mae_pp"], 2) == 8.20 and round(ad["iou"], 3) == 0.521
assert round(ad["wrong_stop_fraction_of_all"], 2) == 0.58
assert round(ad["wrong_stop_fraction_of_accepted"], 2) == 0.61
assert round(pair["mae_pp"], 2) == 11.30 and round(low["mae_pp"], 2) == 15.67
assert round(high["mae_pp"], 2) == 14.41
assert round(pair["total_cost_proxy_all_rois"] / high["total_cost_proxy_all_rois"] * 100, 1) == 7.7
assert round(ad["total_cost_proxy_all_rois"] / high["total_cost_proxy_all_rois"] * 100, 1) == 15.7
mae_gain_pct = (low["mae_pp"] - pair["mae_pp"]) / low["mae_pp"] * 100
assert round(mae_gain_pct, 1) == 27.9

c = canvas.Canvas(str(OUT), pagesize=(W, H))
c.setTitle("METRIX — Reliability-Aware Microstructure Analysis (2-page project documentation)")
c.setAuthor("dFRYX LAB")
c.setSubject("Microscopy Hackathon 3 · Challenge 3.19 Know When to Stop")

# =====================================================================  PAGE 1
header_top = H - 24
header_h = 91
c.setFillColor(NAVY)
c.rect(0, header_top - header_h, W, header_h + 24, stroke=0, fill=1)
c.setFillColor(TEAL)
c.rect(0, header_top - header_h, 6, header_h, stroke=0, fill=1)

c.setFillColor(AMBER_BRIGHT)
c.setFont("SegoeUI-Bold", 7.4)
c.drawString(ML + 10, header_top - 18, "dFRYX LAB  ·  MICROSCOPY HACKATHON 3  ·  CHALLENGE 3.19 — KNOW WHEN TO STOP")
c.setFillColor(WHITE)
c.setFont("SegoeUI-Bold", 26)
c.drawString(ML + 10, header_top - 48, "METRIX")
c.setFillColor(HexColor("#F9FAFB"))
c.setFont("SegoeUI", 13.2)
c.drawString(ML + 10, header_top - 66, "Reliability-Aware Microstructure Analysis")
c.setFillColor(HexColor("#BFC7D8"))
c.setFont("SegoeUI-Italic", 8.0)
c.drawString(ML + 10, header_top - 81, "2-page project documentation · frozen v1 results · 16 December 2026")
c.setFillColor(AMBER_BRIGHT)
c.setFont("SegoeUI-Bold", 8.0)
c.drawRightString(W - MR, header_top - 18, "github.com/dFRYXlab/METRIX")
c.setFillColor(HexColor("#BFC7D8"))
c.setFont("SegoeUI", 7.4)
c.drawRightString(W - MR, header_top - 81, "Deterministic · API-key-free · $0 Claude/API spend")

# stat cards
y = header_top - header_h - 11
gap = 8
cw = (CW - 2 * gap) / 3
cards = [
    ("27.9%", "lower MAE than always-low BSE (2/3 specimens)", "15.67 → 11.30 pp at 7.7% cost; worse on Q980 9h AC", TEAL),
    ("8.20 pp", "adaptive accepted MAE at coverage 11/12", "all-region 11.32 ≈ pair/random 11.27; pooled 8.66", TEAL),
    ("0.61", "wrong-stop among accepted (macro)", "pooled 7/11 = 0.636; honest weak gate", RED),
]
card_h = 43
for i, (big, l1, l2, col) in enumerate(cards):
    x = ML + i * (cw + gap)
    c.setFillColor(LIGHT)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.roundRect(x, y - card_h, cw, card_h, 3.5, stroke=1, fill=1)
    c.setFillColor(col)
    c.setFont("SegoeUI-Bold", 16.5)
    c.drawString(x + 9, y - 19, big)
    c.setFillColor(INK)
    c.setFont("SegoeUI-Bold", 7.2)
    c.drawString(x + 9, y - 30.2, l1)
    c.setFillColor(MUTED)
    c.setFont("SegoeUI", 6.7)
    c.drawString(x + 9, y - 39.4, l2)
y -= card_h + 14

# 01 Problem
y = section(c, 1, "Problem and objective", y)
y = para(
    c,
    "Measuring eutectic-carbide area fraction in high-chromium cast iron is a simple pixel count with an unreliable tail: contrast shifts with detector, dwell time, specimen state and etching, so a plausible segmentation can be systematically wrong on an unseen specimen. Challenge 3.19 asks a method to estimate the fraction, report reliability, and decide whether to accept, acquire another recorded view, or abstain. METRIX answers with a controlled, specimen-held-out replay on the standard HCCI starter data: 3 specimens, 12 ROIs, 4 views each, 1024×1024 crops and a dwell-based cost proxy.",
    ML, y, CW, size=8.7, leading=11.0,
)
y -= 9

# 02 Method
y = section(c, 2, "Method — frozen before the single outer run", y)
steps = [
    ("1", "Image-only normalization + Otsu segmentation per view.", " Bright/dark polarity is fitted on training masks only; all four views select dark carbide below threshold."),
    ("2", "One-parameter calibration.", " bse_low and bse_high fractions are used raw; se_low gets a single additive offset fitted on cross-fitted training-specimen records only (outer-fold offsets −26.0 / −23.0 / −17.8 pp)."),
    ("3", "Stage 1 — cheap detector pair.", " Always acquire bse_low + se_low, fuse their fractions by the mean, and compute cross-detector mask disagreement D = 1 − IoU(mask_bse, mask_se)."),
    ("4", "Decision.", " If D ≤ T (frozen T = 0.70), stop and accept. Otherwise acquire bse_high, fuse bse_high with calibrated se_low, accept only if D_high ≤ T; else abstain. No label enters the evidence or decision; the evaluator reads labels only after the decision."),
]
for num, lead, body in steps:
    c.setFillColor(TEAL)
    c.circle(ML + 4.5, y - 4.9, 3.6, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont("SegoeUI-Bold", 6.8)
    c.drawCentredString(ML + 4.5, y - 7.1, num)
    # bold lead + regular body, wrapped together
    lines = wrap(c, lead + body, "SegoeUI", 8.45, CW - 15)
    # draw first line with lead bold; leads are short enough to fit on first line
    baseline = y - 8.45 * 0.86
    c.setFillColor(INK)
    c.setFont("SegoeUI-Bold", 8.45)
    lead_w = pdfmetrics.stringWidth(lead, "SegoeUI-Bold", 8.45)
    c.drawString(ML + 15, baseline, lead)
    rest_first = lines[0][len(lead):].lstrip() if lines[0].startswith(lead) else ""
    if rest_first:
        c.setFont("SegoeUI", 8.45)
        c.drawString(ML + 15 + lead_w + 2.1, baseline, rest_first)
    # remaining full lines as regular text
    c.setFont("SegoeUI", 8.45)
    remaining = lines[1:]
    if not rest_first and lines and lines[0] != lead:
        # fallback: draw full wrapped regular text if lead did not start line cleanly
        remaining = lines
    for i, line in enumerate(remaining):
        c.drawString(ML + 15, baseline - (i + 1) * 10.6, line)
    y = baseline - len(remaining) * 10.6 - 5.2
y -= 2

# 03 Results
y = section(c, 3, "Frozen outer results — 3 specimen-held-out folds, 12 ROIs, tolerance 5 pp", y)
data = [
    ["Policy", "Cov.", "All/acc MAE (pp)", "IoU", "Wrong/all", "Wrong/acc.", "Total cost proxy"],
    ["Training mean (control)", "1.00", "14.26 / 14.26", "—", "1.00", "1.00", "5,033,165"],
    ["Always low BSE", "1.00", "15.67 / 15.67", "0.480", "0.75", "0.75", "5,033,165"],
    ["Always high BSE", "1.00", "14.41 / 14.41", "0.566", "0.67", "0.67", "130,862,285"],
    ["METRIX calibrated SE alone", "1.00", "10.19 / 10.19", "0.361", "0.67", "0.67", "10,066,330"],
    ["METRIX pair (bse_low + se_low, fused)", "1.00", "11.30 / 11.30", "0.480", "0.67", "0.67", "10,066,330"],
    ["METRIX high pair (all three views, fused)", "1.00", "10.46 / 10.46", "0.566", "0.67", "0.67", "135,895,450"],
    ["Equal-cost random (0–19; 4 subsets)", "1.00", "11.27 / 11.27", "0.487", "0.67", "0.67", "20,552,090"],
    ["METRIX adaptive (T = 0.70, frozen primary)", "0.92", "11.32 / 8.20", "0.521", "0.58", "0.61", "20,552,090"],
]
col_w = [167, 38, 76, 40, 52, 58, 96]
assert sum(col_w) == 527
# use exact CW: adjust first and last cols
col_w[0] += CW - sum(col_w)
table(c, data, col_w, ML, y, align=["l", "r", "r", "r", "r", "r", "r"], row_h=15.0, font_size=7.75,
      highlight_rows={8}, bold_rows={1})
y -= len(data) * 15.0 + 8

col_gap = 10
col_w2 = (CW - col_gap) / 2
pos_body = "Most consistent positive result (improves 2 of 3 held-out specimens): cheap se_low + one training-fitted offset reaches 11.30 pp at 7.7% of always-high cost vs always-low 15.67 and always-high 14.41; per specimen pair 12.47/8.32/13.11, and on Q980_9h_AC worse than BSE-low 12.72 and BSE-high 9.40. At equal cost proxy, adaptive all-region MAE 11.32 ≈ random 11.27; accepted 8.20 is at coverage 11/12 (macro; pooled 8.66). Among 144 matched cost+coverage grid points (12×12, not independent), 7 have lower accepted MAE — mainly abstaining the single worst ROI (1/12) — not a significance test."
weak_body = "The mask-disagreement gate is not a solved reliability model. It triggers on one ROI (AsCast_Detail_Nital, D_low=0.925) and abstains after high dwell; abstention avoids accepting the 40.55 pp error but leaves it in all-region MAE. It accepts all four Q980_9h_AC ROIs despite >5 pp; wrong-stop 0.61 accepted macro (pooled 7/11=0.636). D_low AUROC 0.875; nominal ROI-level p=0.0242/0.0485 is exploratory/unclustered; cluster-aware descriptives (effective n=3 specimens, confounded with ROI type/etchant; no-Nital 0.667) are fragile — no specimen-generalizable significance."
h1 = card(c, ML, y, col_w2, "WHAT IS GENUINELY POSITIVE", pos_body, accent=TEAL, bg=TEAL_BG, title_size=8.4, body_size=8.05, body_leading=10.1, pad=7.5)
h2 = card(c, ML + col_w2 + col_gap, y, col_w2, "WHAT IS HONESTLY WEAK", weak_body, accent=RED, bg=RED_BG, title_size=8.4, body_size=8.05, body_leading=10.1, pad=7.5)
y -= max(h1, h2) + 9

# discipline + exposure box
disc = "Selection discipline and honesty. Fitted-threshold and ridge risk-head candidates were rejected on training-only inner validation; inner mask-gate AUROC was only ≈0.69. The design was frozen on training-only inner validation AFTER an earlier evaluator-only diagnostic (scripts/diagnose_views.py) printed held-out predictions/labels for all 12 ROIs; the frozen outer evaluation was then run once. The outer test is NOT pristine; all numbers are retrospective. Code note: frozen FinalV1Model.evidence pre-reads bse_high (outcomes unaffected; sequential access proven by poisoned-label replay/workbench); v1 always buys SE-low (BSE-low-only is a comparator, a disclosed deviation from the flowchart)."
box_lines = wrap(c, disc, "SegoeUI", 8.0, CW - 24)
bh = 14 + len(box_lines) * 10.2
assert y - bh > 40, f"page 1 overflow: y={y}, bh={bh}"
c.setFillColor(AMBER_BG)
c.setStrokeColor(AMBER_BRIGHT)
c.setLineWidth(0.8)
c.roundRect(ML, y - bh, CW, bh, 4, stroke=1, fill=1)
c.setFillColor(AMBER)
c.setFont("SegoeUI-Bold", 8.2)
c.drawString(ML + 10, y - 11, "READ THIS BEFORE COMPARING NUMBERS")
c.setFillColor(INK)
c.setFont("SegoeUI", 8.0)
for i, line in enumerate(box_lines):
    c.drawString(ML + 10, y - 22 - i * 10.2, line)
footer(c, 1)
c.showPage()

# =====================================================================  PAGE 2
top = H - 34
c.setFillColor(NAVY)
c.setFont("SegoeUI-Bold", 9.2)
c.drawString(ML, top, "METRIX — Reliability-Aware Microstructure Analysis")
c.setFillColor(MUTED)
c.setFont("SegoeUI", 7.8)
c.drawRightString(W - MR, top, "dFRYX LAB · Challenge 3.19 · 2-page documentation")
c.setStrokeColor(TEAL)
c.setLineWidth(1.2)
c.line(ML, top - 7, W - MR, top - 7)
y = top - 22

# 04 Decision trace
y = section(c, 4, "Decision trace — where the gate earns its keep, and where it fails", y)
trace_w = 197
trace_h = 121
c.setFillColor(NAVY)
c.roundRect(ML, y - trace_h, trace_w, trace_h, 4, stroke=0, fill=1)
c.setFillColor(HexColor("#7FE1D4"))
c.setFont("SegoeUI-Bold", 9.6)
c.drawString(ML + 11, y - 15.5, "AsCast_Detail_Nital")
c.setFillColor(HexColor("#BFC7D8"))
c.setFont("SegoeUI-Italic", 7.2)
c.drawString(ML + 11, y - 26, "the only escalation among 12 ROIs")
trace_rows = [
    ("low BSE", "11.0%"), ("raw SE", "58.3%"), ("calibrated SE", "32.3%"), ("high BSE", "10.7%"),
    ("reference", "62.0%"), ("D_low", "0.925"), ("D_high", "0.924"), ("decision", "ABSTAIN"),
]
ty = y - 38
for lab, val in trace_rows:
    c.setFillColor(HexColor("#BFC7D8"))
    c.setFont("SegoeUI", 7.8)
    c.drawString(ML + 11, ty, lab)
    c.setFillColor(HexColor("#FCA5A5") if lab == "decision" else WHITE)
    c.setFont("SegoeUI-Bold", 8.0)
    c.drawRightString(ML + trace_w - 11, ty, val)
    c.setStrokeColor(HexColor("#2B3A5A"))
    c.setLineWidth(0.35)
    c.line(ML + 11, ty - 3.4, ML + trace_w - 11, ty - 3.4)
    ty -= 10.3

rx = ML + trace_w + 12
rw = CW - trace_w - 12
ry = y
ry = para(
    c,
    "The gate abstains here: low BSE and SE disagree strongly (D=0.925), METRIX buys high-dwell BSE, detectors still disagree (D_high=0.924), and the fused estimate (21.5%) is not accepted — reported error 40.55 pp remains in all-region MAE. At equal cost proxy, adaptive all-region MAE 11.32 ≈ random 11.27; the 8.20 accepted error is at coverage 11/12.",
    rx, ry, rw, size=8.0, leading=10.0,
)
ry -= 5
ry = para(
    c,
    "Weakness: the gate accepts all four Q980_9h_AC ROIs although every one exceeds 5 pp (shared systematic bias). Adaptive per specimen all-region/accepted: AsCast 12.51/3.17 (cov 0.75); Q980_0h_WC 8.32/8.32; Q980_9h_AC 13.11/13.11. Pair per specimen 12.47/8.32/13.11 — worse than BSE-low 12.72 and BSE-high 9.40 on Q980_9h_AC. Full trace: docs/METRIX-v1-results.md.",
    rx, ry, rw, size=8.0, leading=10.0,
)
y = min(y - trace_h, ry) - 10

# 05 Sensitivity and budget
y = section(c, 5, "Sensitivity and cost controls — no cherry-picked threshold or seed", y)
sens = [
    ["T", "Cov.", "MAE pp", "Wrong/acc.", "Cost proxy"],
    ["0.50", "0.25", "2.07", "0.00", "135,895,450"],
    ["0.55", "0.33", "8.31", "0.33", "93,952,410"],
    ["0.60", "0.50", "9.82", "0.61", "93,952,410"],
    ["0.65", "0.75", "8.81", "0.61", "62,495,130"],
    ["0.70–0.90", "0.92", "8.20", "0.61", "20,552,090"],
    ["0.95", "1.00", "11.30", "0.67", "10,066,330"],
]
sw = [52, 40, 50, 62, 86]
sx = ML
sy = table(c, sens, sw, sx, y, align=["l", "r", "r", "r", "r"], row_h=14.0, font_size=7.5,
           highlight_rows={5}, header_bg=TEAL)
budget = [
    ["Random k/fold", "Esc.", "MAE pp", "Cost proxy"],
    ["k = 0", "0", "11.30", "10,066,330"],
    ["k = 1", "3", "11.03", "41,523,610"],
    ["k = 2", "6", "10.74", "72,980,890"],
    ["k = 3", "9", "10.59", "104,438,170"],
    ["k = 4", "12", "10.46", "135,895,450"],
]
bw = [55, 32, 44, 74]
bx = W - MR - sum(bw)
by = table(c, budget, bw, bx, y, align=["l", "r", "r", "r"], row_h=14.0, font_size=7.5,
           header_bg=TEAL)
y -= max(len(sens), len(budget)) * 14.0 + 5
y = para(
    c,
    "T=0.50: all 12 escalate, cov 0.25; T=0.70–0.90 decisions identical because no ROI has D_low in 0.684–0.925 (data sparsity, not robustness); T=0.95 reverts to pair. At T=0.70 only, post-hoc immediate abstention cuts cost proxy 51.02% (one bse_high view identity) with same accepted metrics; decisions differ at T=0.50/0.60/0.65 (T-grid). Random sweep never reaches 8.20 (best 10.46).",
    ML, y, CW, size=7.9, leading=10.0, color=INK,
)
y -= 9

# 06 Limits and disclosures (two cards side by side)
y = section(c, 6, "Limitations, disclosures and data scope", y)
left_items = [
    "Tiny benchmark: 3 specimens, 12 ROIs, approximate annotations, single frozen run; no significance claims.",
    "Cost proxy = dwell_s × 10⁶ × pixels over distinct requested views on the 1024×1024 crop; not time or electron dose.",
    "Mixed result: strong cheap-pair finding + weak gate with high wrong-stop; not a calibrated uncertainty method.",
    "Exposure preceded design freeze (diagnostic printed all 12 outer predictions/labels); frozen outer run once; all retrospective. 144 matched controls are a 12×12 grid, not independent draws: 7 lower accepted MAE mainly abstaining worst ROI (1/12), not significance. Effective n≈3 specimens; D_low confounded with ROI type; macro primary (pooled 8.66 / wrong-accepted 0.636).",
]
right_items = [
    "Standard Starter only: 48 starter images + 12 shared masks, HCCI CC BY 4.0, DOI 10.5281/zenodo.21931379; no pre-hackathon METRIX work claimed.",
    "Claude API/Code: 0 prompts, $0 spend; pipeline deterministic and API-key-free. Free TokenRouter models only for read-only audits/docs; failures and transfer-cap breach in docs/AGENT-EXECUTION-LOG.md.",
    "Extended Dataset: HOLD / CONDITIONAL GO — not used; no download/extraction/processing/training/tuning.",
]
lcw = (CW - 10) / 2
# Draw two manual boxes with bullets
def bullet_box(x, y_top, width, title, items, accent=TEAL, bg=LIGHT):
    inner_w = width - 22
    total_lines = 0
    wrapped = []
    for it in items:
        ls = wrap(c, "•  " + it, "SegoeUI", 7.8, inner_w)
        wrapped.append(ls)
        total_lines += len(ls)
    h = 22 + total_lines * 9.7 + max(0, len(items) - 1) * 2.8 + 6
    c.setFillColor(bg)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.roundRect(x, y_top - h, width, h, 4, stroke=1, fill=1)
    c.setFillColor(accent)
    c.roundRect(x, y_top - h, 4, h, 2, stroke=0, fill=1)
    c.setFillColor(accent)
    c.setFont("SegoeUI-Bold", 8.3)
    c.drawString(x + 10, y_top - 13, title)
    cy = y_top - 23.5
    c.setFillColor(INK)
    c.setFont("SegoeUI", 7.8)
    for ls in wrapped:
        for line in ls:
            c.drawString(x + 9, cy, line)
            cy -= 9.7
        cy -= 2.8
    return h

h_left = bullet_box(ML, y, lcw, "SCIENTIFIC LIMITS", left_items, accent=AMBER, bg=AMBER_BG)
h_right = bullet_box(ML + lcw + 10, y, lcw, "DISCLOSURES, MODELS AND DATA SCOPE", right_items, accent=TEAL, bg=TEAL_BG)
y -= max(h_left, h_right) + 7

# Feasibility verdict strip
feas = "Full Dataset Feasibility: 774 valid image/mask pairs, 3 specimens, 726 extra images + 12 shared masks (labels propagate, so specimen-level splits are mandatory). Archive 4.30 GB (~4.3 h); no new annotations; VEGA3 registration unresolved; HNL 5/20 kV pilot ~3–4.5 h. Recommendation: NO-GO / do not adopt Extended Track; alignment UNCONFIRMED."
flines = wrap(c, feas, "SegoeUI", 7.7, CW - 22)
fh = 12 + len(flines) * 9.6
assert y - fh > 105, f"page 2 feasibility overflow y={y}, fh={fh}"
c.setFillColor(LIGHT)
c.setStrokeColor(TEAL)
c.setLineWidth(0.7)
c.roundRect(ML, y - fh, CW, fh, 4, stroke=1, fill=1)
c.setFillColor(INK)
c.setFont("SegoeUI", 7.7)
for i, line in enumerate(flines):
    c.drawString(ML + 10, y - 11 - i * 9.6, line)
y -= fh + 10

# 07 Reproduce
y = section(c, 7, "Reproducibility", y)
code_lines = [
    "git clone https://github.com/dFRYXlab/METRIX.git",
    "pip install -r requirements.txt   # package + dev extras",
    "PYTHONPATH=src python scripts/run_v1_inner.py --data data/processed \\",
    "    --output results/v1_inner",
    "PYTHONPATH=src python scripts/run_outer.py --data data/processed \\",
    "    --output results/v1_outer",
    "PYTHONPATH=src python scripts/plot_v1_results.py   # figures only",
]
code_w = 340
ch = code_block(c, code_lines, ML, y, code_w, size=7.0, leading=9.8)
rx2 = ML + code_w + 11
rw2 = CW - code_w - 11
ry2 = para(
    c,
    "Tests: 50 passed (33 baseline + 17 supplementary). Notebooks 01_getting_started, 02_METRIX_v1_results, and 03_METRIX_supplementary (executed) are in the repo; Colab links in README. Frozen artifacts under results/v1_outer and results/v1_inner are included for transparency. Data download: python scripts/download_data.py (HTTP Range, only the 48 starter images, ~290 MiB).",
    rx2, y, rw2, size=7.7, leading=9.7,
)
y = min(y - ch, ry2) - 9

# 08 Closing
y = section(c, 8, "Why this is an outstanding contribution", y)
closing = "METRIX separates two questions easy to conflate: what extra observation buys, and what a reliability signal can actually detect. It delivers an executable proof of concept, an explainable per-region decision trace, and an honest negative result — a cheap cross-detector pair is a strong metrology buy, while mask disagreement alone misses systematic specimen bias. That distinction serves Challenge 3.19's central question of when a microscope has enough evidence."
clines = wrap(c, closing, "SegoeUI", 8.0, CW - 22)
ch2 = 12 + len(clines) * 10.0
assert y - ch2 > 38, f"page 2 closing overflow y={y}, ch2={ch2}"
c.setFillColor(NAVY)
c.roundRect(ML, y - ch2, CW, ch2, 4, stroke=0, fill=1)
c.setFillColor(WHITE)
c.setFont("SegoeUI", 8.0)
for i, line in enumerate(clines):
    c.drawString(ML + 11, y - 12 - i * 10.0, line)

footer(c, 2)
c.showPage()
c.save()
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")

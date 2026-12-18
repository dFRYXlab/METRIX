"""Build the METRIX A0 scientific poster (PDF + PNG + editable PPTX).

Usage:  C:\\Python314\\python.exe poster\\build_poster.py
Reads the CURRENT figure PNGs from claude_u1/figures/ and Workbench screenshots at build
time, so re-running picks up regenerated figures. No numbers are computed here: every number
in the text is copied from docs/EXPECTED-OUTPUT-MATRIX-FINAL.md, claude_u1/figures/CAPTIONS.md
and README.md (see poster/README.md for the source map).

Layout is defined once (mm, origin top-left) and rendered twice: matplotlib -> PDF/PNG
(vector text, TrueType embedded Times New Roman Bold) and python-pptx -> PPTX (text boxes +
placed images, same coordinates).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
from PIL import Image, ImageFont

Image.MAX_IMAGE_PIXELS = None

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "claude_u1" / "figures"
SHOTS = ROOT / "workbench" / "docs" / "screenshots" / "final-2026-12-18"
ASSETS = HERE / "assets"
ASSETS.mkdir(exist_ok=True)
FONT_FILE = r"C:\Windows\Fonts\timesbd.ttf"

# ---------------------------------------------------------------- page geometry (mm)
W, H = 841.0, 1189.0          # ISO A0 portrait
M = 24.0                       # outer margin
GUT = 18.0                     # column gutter
COLW = (W - 2 * M - GUT) / 2
XL, XR = M, M + COLW + GUT
PT = 25.4 / 72                 # mm per point

C = dict(blue="#0072B2", orange="#D55E00", green="#009E73", sky="#56B4E9",
         grey="#7F7F7F", dark="#1A1A1A", light="#EEF4FA", rule="#0072B2")

S_TITLE, S_SUB, S_HEAD, S_BODY, S_SMALL, S_CAP = 96, 40, 50, 29, 26, 24
IMG_DPI = 240                  # placed-image resolution in the PDF
LEAD = 1.22                    # line spacing factor

fm.fontManager.addfont(FONT_FILE)
FAMILY = fm.FontProperties(fname=FONT_FILE).get_name()
plt.rcParams.update({"font.family": FAMILY, "font.weight": "bold",
                     "pdf.fonttype": 42, "ps.fonttype": 42})
_PILF = ImageFont.truetype(FONT_FILE, 200)


def text_w_mm(s: str, size_pt: float) -> float:
    return _PILF.getlength(s) / 200 * size_pt * PT


def wrap(s: str, size_pt: float, width_mm: float) -> list[str]:
    out = []
    for para in s.split("\n"):
        words, line = para.split(" "), ""
        for w_ in words:
            cand = (line + " " + w_).strip() if line else w_
            if text_w_mm(cand, size_pt) <= width_mm or not line:
                line = cand
            else:
                out.append(line)
                line = ("   " if para.startswith("\u2022") else "") + w_
        out.append(line)
    return out


def line_h(size_pt: float) -> float:
    return size_pt * PT * LEAD


# ---------------------------------------------------------------- element list
EL: list[dict] = []           # every drawable, in mm; rendered by both backends


def add_text(x, y, w, s, size=S_BODY, color=C["dark"], align="left"):
    lines = wrap(s, size, w)
    EL.append(dict(kind="text", x=x, y=y, w=w, lines=lines, size=size, color=color, align=align))
    return y + len(lines) * line_h(size)


def add_rect(x, y, w, h, face, edge=None, lw=0):
    EL.append(dict(kind="rect", x=x, y=y, w=w, h=h, face=face, edge=edge, lw=lw))


def prep_image(src: Path, name: str, crop=None, max_px=4000) -> Path:
    im = Image.open(src).convert("RGB")
    if crop:  # fractional (l, t, r, b)
        l, t, r, b = crop
        im = im.crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))
    if im.width > max_px:
        im = im.resize((max_px, round(im.height * max_px / im.width)), Image.LANCZOS)
    out = ASSETS / f"{name}.png"
    im.save(out)
    return out


def add_image(x, y, w, src, name, crop=None, border=False, scale=1.0):
    """Layout only (reads image size lazily); pixels are prepared at render time."""
    with Image.open(src) as im:
        iw, ih = im.size
    if crop:
        iw, ih = iw * (crop[2] - crop[0]), ih * (crop[3] - crop[1])
    nw = w * scale
    h = nw * ih / iw
    EL.append(dict(kind="image", x=x + (w - nw) / 2, y=y, w=nw, h=h, src=str(src), name=name,
                   crop=crop, border=border, path=str(ASSETS / f"{name}.png")))
    return y + h


def prepare_images():
    for e in EL:
        if e["kind"] == "image":
            prep_image(Path(e["src"]), e["name"], e["crop"], max_px=int(e["w"] / 25.4 * IMG_DPI))


def add_head(x, y, w, num, s):
    t = f"{num}  {s}" if num else s
    add_rect(x, y, w, 1.4, C["blue"])
    y2 = add_text(x, y + 3.0, w, t, S_HEAD, C["blue"])
    return y2 + 2.0


# ---------------------------------------------------------------- header
def build_header():
    add_rect(0, 0, W, 9, C["blue"])
    tw = W - 2 * M - 125
    y = add_text(M, 18, tw, "METRIX \u2014 Knowing when to stop in SEM carbide metrology", S_TITLE, C["dark"])
    y = add_text(M, y + 3, tw,
                 "dFRYX LAB  |  Microscopy Hackathon 3  |  Challenge 3.19 \u201cKnow When to Stop\u201d",
                 S_SUB, C["blue"])
    qsz = 100
    qx = W - M - qsz
    EL.append(dict(kind="qr", x=qx, y=18, w=qsz, h=qsz, data="https://github.com/dFRYXlab/METRIX"))
    add_text(qx - 25, 18 + qsz + 2, qsz + 50, "github.com/dFRYXlab/METRIX", 20, C["dark"], "center")
    yb = max(y, 18 + qsz + 12) + 4
    add_rect(M, yb, W - 2 * M, 0.8, C["grey"])
    return yb + 8


# ---------------------------------------------------------------- workflow diagram (drawn natively)
def build_workflow(x, y, w, h):
    EL.append(dict(kind="workflow", x=x, y=y, w=w, h=h))
    return y + h

def draw_workflow(ax, x, y, w, h):
    """Vector flow diagram in poster mm coordinates (y downward)."""
    def box(cx, cy, bw, bh, txt, face, edge, tc=C["dark"], size=25):
        ax.add_patch(FancyBboxPatch((cx - bw / 2, cy - bh / 2), bw, bh,
                                    boxstyle="round,pad=0,rounding_size=4", fc=face, ec=edge, lw=3))
        ax.text(cx, cy, txt, ha="center", va="center", fontsize=size, color=tc, fontweight="bold",
                linespacing=1.15)

    def arrow(x0, y0, x1, y1, lab=None, lx=0, ly=0, col=C["dark"]):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=34,
                                     lw=3, color=col, shrinkA=0, shrinkB=0))
        if lab:
            ax.text((x0 + x1) / 2 + lx, (y0 + y1) / 2 + ly, lab, ha="center", va="center",
                    fontsize=22, color=col, fontweight="bold")

    r1, r2, r3 = y + h * 0.13, y + h * 0.47, y + h * 0.83
    bw = w * 0.30
    c1, c2, c3 = x + w * 0.17, x + w * 0.50, x + w * 0.83
    box(c1, r1, bw, h * 0.20, "BSE-low + SE-low\n(0.3\u20130.5 \u00b5s dwell)", C["light"], C["blue"])
    box(c2, r1, bw, h * 0.20, "Otsu masks; fuse\n(BSE + calibrated SE)/2", C["light"], C["blue"])
    box(c3, r1, bw, h * 0.20, "D_low = 1 \u2212 IoU\n(BSE mask, SE mask)", C["light"], C["blue"])
    arrow(c1 + bw / 2, r1, c2 - bw / 2, r1)
    arrow(c2 + bw / 2, r1, c3 - bw / 2, r1)
    box(c3, r2, bw, h * 0.18, "D_low \u2264 T = 0.70 ?", "white", C["dark"])
    arrow(c3, r1 + h * 0.10, c3, r2 - h * 0.09)
    box(c1, r2, bw, h * 0.18, "ACCEPT\nreport fused fraction", "#E6F4EF", C["green"], C["green"])
    arrow(c3 - bw / 2, r2, c1 + bw / 2, r2, "yes", 0, -h * 0.05, C["green"])
    box(c3, r3, bw, h * 0.20, "REQUEST BSE-high\n(10 \u00b5s); D_high \u2264 T ?", "#FDF0E6", C["orange"],
        C["orange"])
    arrow(c3, r2 + h * 0.09, c3, r3 - h * 0.10, "no", w * 0.04, 0, C["orange"])
    box(c1, r3, bw, h * 0.20, "ABSTAIN\nflag unreliable", "#F2F2F2", C["grey"], C["dark"])
    arrow(c3 - bw / 2, r3, c1 + bw / 2, r3, "no", 0, -h * 0.05, C["grey"])
    arrow(c3 - bw / 2 + 8, r3 - h * 0.10, c1 + 10, r2 + h * 0.09, "yes", -w * 0.04, h * 0.01, C["green"])


# ---------------------------------------------------------------- content
GAP = 9.0
FOOT_H = 82.0


def left_column(y, sc):
    y = add_head(XL, y, COLW, "1", "Background & objective")
    y = add_text(XL, y, COLW,
                 "Carbide area fraction in high-chromium cast iron (HCCI) is measured from SEM images. "
                 "Cheap short-dwell views are noisy; long dwell costs time. When is a measurement good "
                 "enough to stop?")
    y = add_text(XL, y + 2, COLW,
                 "Objective: estimate the fraction, report uncertainty, and decide ACCEPT / REQUEST "
                 "another recorded view / ABSTAIN; compare error, coverage, wrong stops and cost "
                 "against fixed and random acquisition on held-out specimens.", color=C["blue"])
    y = add_head(XL, y + GAP, COLW, "2", "Dataset")
    y = add_text(XL, y, COLW,
                 "\u2022 Open HCCI SEM dataset, CC BY 4.0, doi:10.5281/zenodo.21931379\n"
                 "\u2022 3 specimens (AsCast, Q980_0h_WC, Q980_9h_AC) \u00d7 4 ROIs = 12 ROIs\n"
                 "\u2022 Registered SE/BSE \u00d7 low/high dwell (48 images) + approximate reference\n"
                 "\u2022 Specimen-held-out: train on 2 specimens, test on the third (3 folds)")
    y = add_head(XL, y + GAP, COLW, "4", "Actual SEM images & segmentation")
    y = add_image(XL, y + 1, COLW, FIG / "fig2_segmentation.png", "fig2_segmentation", scale=sc)
    y = add_text(XL, y + 2, COLW,
                 "BSE-low Otsu mask vs reference (held-out). (A) success, fused error 0.3 pp; "
                 "(B, C) accepted but wrong, 17.1 and 10.0 pp.", S_CAP)
    y = add_head(XL, y + GAP, COLW, "6", "Benchmark: accuracy \u2013 coverage \u2013 cost")
    y = add_image(XL, y + 1, COLW, FIG / "fig7_policy_comparison.png", "fig7_policy_comparison", scale=1.0)
    y = add_text(XL, y + 2, COLW,
                 "\u2022 v1: MAE 11.32 pp, coverage 0.92, 7 wrong stops, cost 20.6\u00d710\u2076\n"
                 "\u2022 Equal-cost random: 11.27 \u00b1 0.06 pp, coverage 1.00, 8 wrong stops\n"
                 "\u2022 Always BSE-high 14.41 pp at 130.9\u00d710\u2076; training mean 14.26 pp")
    y = add_head(XL, y + GAP, COLW, "9", "Limitations")
    y = add_text(XL, y, COLW,
                 "\u2022 n = 3 specimens (12 ROIs); outer test exposed \u2192 retrospective\n"
                 "\u2022 Approximate annotations; cost proxy is not dose or time; no verified scale")
    shot = SHOTS / "ui_c_abstain_AsCast_Detail_Nital_1920x1080.png"
    y = add_image(XL, y + GAP, COLW, shot, "workbench_ui_abstain", border=True, scale=0.80 * sc)
    y = add_text(XL, y + 1.5, COLW, "METRIX Workbench (actual screenshot, 1920\u00d71080): "
                 "REQUEST BSE-high \u2192 ABSTAIN", 20, C["grey"], "center")
    return y


def right_column(y, sc):
    y = add_head(XR, y, COLW, "3", "Method: sequential acquisition")
    y = build_workflow(XR, y + 1, COLW, 165)
    y = add_text(XR, y + 3, COLW,
                 "Frozen METRIX v1. Cost proxy = dwell [\u00b5s] \u00d7 pixels over requested views "
                 "(a proxy, not time or dose). Unacquired views stay unreadable (replay).", S_CAP)
    y = add_head(XR, y + GAP, COLW, "5", "Success and failure examples")
    y = add_image(XR, y + 1, COLW, FIG / "fig4_failures.png", "fig4_failures", scale=sc)
    y = add_text(XR, y + 2, COLW,
                 "4/12 accepted within 5 pp. 7 wrong stops, all with D_low 0.54\u20130.68 < T; 6/7 share "
                 "the error sign in BSE and SE. (D) gross failure: D_low 0.92 \u2192 BSE-high \u2192 ABSTAIN.",
                 S_CAP)
    y = add_head(XR, y + GAP, COLW, "7", "U1: what detector agreement cannot see")
    y = add_image(XR, y + 1, COLW, FIG / "fig6_uncertainty.png", "fig6_uncertainty", scale=sc)
    y = add_text(XR, y + 2, COLW,
                 "\u2022 Agreement cannot detect a bias shared by both detectors\n"
                 "\u2022 Training-observed bias 11.6\u201314.6 pp > 5 pp tolerance\n"
                 "\u2022 U1 \u03c4 = 5 pp accepts 0/12: 0 wrong stops at 0 coverage \u2014 not superior")
    y = add_head(XR, y + GAP, COLW, "8", "Expected Output assessment")
    y = add_text(XR, y, COLW,
                 "\u2022 14 requirements: 8 PASS, 5 PARTIAL; R7 comparison done, superiority FAIL\n"
                 "\u2022 v1 NOT better than equal-cost random on all-region MAE (11.32 vs 11.27 pp)\n"
                 "\u2022 7/11 acceptances wrong at 5 pp; extra BSE-high changes 0/12 outcomes")
    return y


def footer(y):
    y = add_head(XL, y, W - 2 * M, "10", "Conclusions")
    cw = W - 2 * M
    yc = add_text(XL, y, cw,
                  "\u2022 METRIX v1 is a working, traceable accept / request / abstain loop with replay and a "
                  "cost proxy; it catches the gross failure but not shared specimen bias, so most stops are wrong.\n"
                  "\u2022 Knowing when to stop needs an independent reference signal, not only detector agreement.")
    yr = add_text(XL, yc + 3, cw,
                  "References: [1] Challenge 3.19, github.com/DL4EM/michack3-reliable-sem  "
                  "[2] HCCI SEM dataset, Zenodo, doi:10.5281/zenodo.21931379 (CC BY 4.0)  "
                  "[3] Otsu N., IEEE Trans. SMC 9, 62\u201366 (1979)  |  Code: github.com/dFRYXlab/METRIX",
                  22, C["dark"])
    return yr


def build(sc_l=1.0, sc_r=1.0):
    EL.clear()
    y0 = build_header()
    yl = left_column(y0, sc_l)
    yr = right_column(y0, sc_r)
    yb = footer(max(yl, yr) + GAP + 2)
    return yl, yr, yb


def fit():
    """Shrink figures per column until the poster fits inside the bottom margin."""
    sl = sr = 1.0
    for _ in range(40):
        yl, yr, yb = build(sl, sr)
        if yb <= H - M:
            break
        if yl >= yr:
            sl -= 0.02
        else:
            sr -= 0.02
    print(f"fit: left scale {sl:.2f} (bottom {yl:.0f}), right scale {sr:.2f} (bottom {yr:.0f}), "
          f"footer bottom {yb:.0f} mm / limit {H - M:.0f}")
    return yb



# ---------------------------------------------------------------- matplotlib backend
def _png_variant(path: str, w_mm: float, h_mm: float, dpi: int) -> np.ndarray:
    """Image pre-resampled to the exact pixel footprint at `dpi` (low memory, no aliasing)."""
    im = Image.open(path).convert("RGB")
    tw, th = max(1, round(w_mm / 25.4 * dpi)), max(1, round(h_mm / 25.4 * dpi))
    return np.asarray(im.resize((tw, th), Image.LANCZOS))


def render_mpl(out_pdf: Path, out_png: Path, png_dpi=150):
    for target, dpi in ((out_pdf, None), (out_png, png_dpi)):
        _render_one(target, dpi)
    _render_workflow_asset()


def _render_one(target: Path, png_dpi):
    import qrcode
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    for e in EL:
        k = e["kind"]
        if k == "rect":
            ax.add_patch(Rectangle((e["x"], e["y"]), e["w"], e["h"], fc=e["face"],
                                   ec=e["edge"] or "none", lw=e["lw"]))
        elif k == "text":
            lh = line_h(e["size"])
            for i, ln in enumerate(e["lines"]):
                xx = e["x"] + (e["w"] / 2 if e["align"] == "center" else 0)
                ax.text(xx, e["y"] + i * lh + lh * 0.80, ln, fontsize=e["size"], color=e["color"],
                        ha="center" if e["align"] == "center" else "left", va="baseline",
                        fontweight="bold")
        elif k == "image":
            if png_dpi:
                im = _png_variant(e["path"], e["w"], e["h"], png_dpi)
            else:
                im = np.asarray(Image.open(e["path"]).convert("RGB"))
            ax.imshow(im, extent=(e["x"], e["x"] + e["w"], e["y"] + e["h"], e["y"]),
                      interpolation="none", zorder=1)
            if e["border"]:
                ax.add_patch(Rectangle((e["x"], e["y"]), e["w"], e["h"], fc="none", ec=C["grey"], lw=1.5))
        elif k == "qr":
            q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
            q.add_data(e["data"]); q.make(fit=True)
            mat = q.get_matrix(); n = len(mat); cs = e["w"] / n
            for r in range(n):
                for c in range(n):
                    if mat[r][c]:
                        ax.add_patch(Rectangle((e["x"] + c * cs, e["y"] + r * cs), cs * 1.01, cs * 1.01,
                                               fc="black", ec="none"))
            qi = Image.new("1", (n, n), 1)
            for r in range(n):
                for c in range(n):
                    if mat[r][c]:
                        qi.putpixel((c, r), 0)
            qi.resize((n * 20, n * 20), Image.NEAREST).save(ASSETS / "qr_github.png")
        elif k == "workflow":
            draw_workflow(ax, e["x"], e["y"], e["w"], e["h"])
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    if png_dpi:
        fig.savefig(target, dpi=png_dpi, facecolor="white")
    else:
        fig.savefig(target, dpi=300, facecolor="white")
    plt.close(fig)


def _render_workflow_asset():
    # standalone workflow render for the PPTX
    wf = [e for e in EL if e["kind"] == "workflow"][0]
    f2 = plt.figure(figsize=(wf["w"] / 25.4, wf["h"] / 25.4), facecolor="white")
    a2 = f2.add_axes([0, 0, 1, 1]); a2.axis("off")
    draw_workflow(a2, wf["x"], wf["y"], wf["w"], wf["h"])
    a2.set_xlim(wf["x"], wf["x"] + wf["w"]); a2.set_ylim(wf["y"] + wf["h"], wf["y"])
    f2.savefig(ASSETS / "workflow.png", dpi=300, facecolor="white")
    plt.close("all")


# ---------------------------------------------------------------- pptx backend
def render_pptx(out: Path):
    from pptx import Presentation
    from pptx.util import Emu, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

    mm = lambda v: Emu(int(round(v * 36000)))
    rgb = lambda h: RGBColor.from_string(h.lstrip("#"))
    prs = Presentation()
    prs.slide_width, prs.slide_height = mm(W), mm(H)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    for e in EL:
        k = e["kind"]
        if k == "rect":
            sh = s.shapes.add_shape(1, mm(e["x"]), mm(e["y"]), mm(e["w"]), mm(e["h"]))
            sh.fill.solid(); sh.fill.fore_color.rgb = rgb(e["face"]); sh.line.fill.background()
            sh.shadow.inherit = False
        elif k == "text":
            lh = line_h(e["size"])
            tb = s.shapes.add_textbox(mm(e["x"]), mm(e["y"]), mm(e["w"] + 6), mm(lh * len(e["lines"])))
            tf = tb.text_frame
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.word_wrap = False
            tf.vertical_anchor = MSO_ANCHOR.TOP
            for i, ln in enumerate(e["lines"]):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.line_spacing = LEAD * 0.83
                if e["align"] == "center":
                    p.alignment = PP_ALIGN.CENTER
                r = p.add_run(); r.text = ln
                r.font.name = "Times New Roman"; r.font.bold = True
                r.font.size = Pt(e["size"]); r.font.color.rgb = rgb(e["color"])
        elif k == "image":
            pic = s.shapes.add_picture(e["path"], mm(e["x"]), mm(e["y"]), mm(e["w"]), mm(e["h"]))
            if e["border"]:
                pic.line.color.rgb = rgb(C["grey"]); pic.line.width = Pt(1.5)
        elif k == "qr":
            s.shapes.add_picture(str(ASSETS / "qr_github.png"), mm(e["x"]), mm(e["y"]), mm(e["w"]), mm(e["h"]))
        elif k == "workflow":
            s.shapes.add_picture(str(ASSETS / "workflow.png"), mm(e["x"]), mm(e["y"]), mm(e["w"]), mm(e["h"]))
    prs.save(out)


if __name__ == "__main__":
    bottom = fit()
    if "--layout" in sys.argv:
        sys.exit(0)
    prepare_images()
    if bottom > H - M:
        print("WARNING: content overflows the bottom margin", file=sys.stderr)
    render_mpl(HERE / "METRIX-Poster-A0.pdf", HERE / "METRIX-Poster-A0.png")
    render_pptx(HERE / "METRIX-Poster-A0.pptx")
    print("written:", *(p.name for p in sorted(HERE.glob("METRIX-Poster-A0.*"))))

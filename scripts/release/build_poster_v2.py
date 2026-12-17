#!/usr/bin/env python3
"""Build METRIX ISO A0 academic poster v2.0 (three columns, pure white, Times New Roman, two QR slots)."""
from __future__ import annotations
import base64, hashlib, json, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
import qrcode
import fitz

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/"assets"; ASSETS.mkdir(parents=True,exist_ok=True)
SRC=Path(r"G:\michack3-portable\release\METRIX-Poster-A0-v1.0\assets")
GITHUB="https://github.com/dFRYXlab/METRIX"
VIDEO_FILE=Path(r"G:\michack3-portable\release\Submission\VIDEO_URL.txt")
CHROME=r"C:\Program Files\Google\Chrome\Application\chrome.exe"
# copy verified source panels
needed=["Figure2_B_policy_MAE_coverage.png","Figure3_A_reliability_indicator_AUROC.png","Figure3_C_cost_proxy_by_policy.png","Figure4_A_adaptive_signed_error_wrong_stop.png","Figure1_B_BSE-low_accepted_Q980_0h_WC_Detail_Vilella.png","Figure1_C_SE-low_accepted_Q980_0h_WC_Detail_Vilella.png","Figure1_F_predicted-mask_accepted_Q980_0h_WC_Detail_Vilella.png","Figure1_N_XOR-disagreement_abstained_AsCast_Detail_Nital.png"]
for n in needed: shutil.copy2(SRC/n,ASSETS/n)
# Poster-specific Figure 1 tiles: crop embedded top titles so poster-specific labels/captions are clean and connected.
crops={"tile_bse_low.png":("Figure1_B_BSE-low_accepted_Q980_0h_WC_Detail_Vilella.png",(0,680,1138,1705)),"tile_se_low.png":("Figure1_C_SE-low_accepted_Q980_0h_WC_Detail_Vilella.png",(0,680,1138,1705)),"tile_pred_mask.png":("Figure1_F_predicted-mask_accepted_Q980_0h_WC_Detail_Vilella.png",(0,680,1201,1705)),"tile_xor.png":("Figure1_N_XOR-disagreement_abstained_AsCast_Detail_Nital.png",(0,680,1462,1705))}
for out,(src,box) in crops.items():
    im=Image.open(SRC/src).convert("RGB"); im.crop(box).save(ASSETS/out,optimize=True)
# QR codes
def make_qr(url,path):
    qr=qrcode.QRCode(version=None,error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=20,border=4); qr.add_data(url); qr.make(fit=True); img=qr.make_image(fill_color="black",back_color="white").convert("RGB"); img.save(path); return img.size
qr_github_size=make_qr(GITHUB,ASSETS/"qr_github.png")
video_url=None
if VIDEO_FILE.exists():
    cand=VIDEO_FILE.read_text(encoding="utf-8").strip()
    if cand.lower().startswith(("http://","https://")): video_url=cand
if video_url:
    qr_video_size=make_qr(video_url,ASSETS/"qr_video.png")
else:
    qr_video_size=None
    # no fabricated QR: a neutral reserved frame is rendered in the second slot
qrslot2 = f'<img class="qr" src="assets/qr_video.png" alt="2-Minute Video QR code">' if video_url else '<div class="qr reserved"><div class="reserved-title">QR reserved</div><div class="reserved-sub">for the public<br>2-Minute Video link</div></div>'
CSS="""
@page { size: 841mm 1189mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #ffffff; color: #000000; }
body { width: 841mm; height: 1189mm; font-family: "Times New Roman", Times, serif; font-weight: 400; font-size: 24.2pt; line-height: 1.28; overflow: hidden; }
.poster { width: 841mm; height: 1189mm; padding: 25mm 28mm 22mm 28mm; background: #ffffff; display: flex; flex-direction: column; }
.header { display: grid; grid-template-columns: 1fr 156mm; column-gap: 10mm; align-items: start; border-bottom: 1.4mm solid #000000; padding-bottom: 6.5mm; margin-bottom: 7mm; }
.event { font-family: "Times New Roman", Times, serif; font-weight: 700; font-size: 17pt; line-height: 1.24; letter-spacing: 0.1pt; margin-bottom: 3mm; }
.project { font-weight: 700; font-size: 24pt; line-height: 1.1; margin-bottom: 2.2mm; }
h1.title { font-family: "Times New Roman", Times, serif; font-weight: 700; font-size: 43pt; line-height: 1.07; margin: 0 0 4.2mm 0; letter-spacing: 0; }
.authors { font-size: 19pt; line-height: 1.24; }
.authors strong { font-weight: 700; }
.qr-block { display: flex; flex-direction: column; align-items: flex-end; padding-top: 0.5mm; }
.qr-pair { display: flex; gap: 8mm; align-items: flex-start; }
.qr-item { width: 40mm; display: flex; flex-direction: column; align-items: center; }
.qr { width: 40mm; height: 40mm; display: block; image-rendering: pixelated; }
.qr.reserved { border: 0.45mm dashed #555555; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; color: #333333; background: #ffffff; }
.reserved-title { font-weight: 700; font-size: 11.5pt; line-height: 1.1; margin-bottom: 1.2mm; }
.reserved-sub { font-size: 9.5pt; line-height: 1.15; }
.qr-label { font-weight: 700; font-size: 14pt; line-height: 1.12; margin-top: 1.8mm; text-align: center; }
.qr-note { font-size: 10.5pt; line-height: 1.15; margin-top: 1.5mm; text-align: right; color: #222222; max-width: 156mm; }
.columns { flex: 1 1 auto; display: grid; grid-template-columns: 1fr 1fr 1fr; column-gap: 15mm; min-height: 0; }
.col { display: flex; flex-direction: column; }
h2 { font-family: "Times New Roman", Times, serif; font-weight: 700; font-size: 29pt; line-height: 1.08; margin: 0 0 3mm 0; letter-spacing: 0; }
.col > h2:not(:first-child) { margin-top: 5.6mm; }
p { margin: 0 0 3.4mm 0; text-align: left; }
.figure { margin: 3.4mm 0 4.2mm 0; }
.figure img { display: block; width: 100%; height: auto; }
.fig1-grid { display: grid; grid-template-columns: 1fr 1fr; column-gap: 5mm; row-gap: 3.2mm; margin-bottom: 2.8mm; }
.tile { margin: 0; }
.tile img { display: block; width: 100%; height: 132mm; object-fit: cover; object-position: center; }
.tile-label { font-weight: 700; font-size: 16pt; line-height: 1.12; margin-top: 1.5mm; }
.caption { font-size: 16pt; line-height: 1.24; margin: 2.3mm 0 0 0; text-align: left; }
.caption strong { font-weight: 700; }
.fig-small-pair { display: grid; grid-template-columns: 1fr 1fr; column-gap: 5mm; align-items: start; }
.fig-small-pair img { width: 100%; height: auto; display: block; }
.figure figcaption { font-size: 15.7pt; line-height: 1.22; margin-top: 2.2mm; }
ol.refs { margin: 0; padding-left: 9mm; font-size: 15.3pt; line-height: 1.21; }
ol.refs li { margin: 0 0 1.9mm 0; padding-left: 1.5mm; }
.small { font-size: 16pt; line-height: 1.25; }
.data-code p { font-size: 17pt; line-height: 1.24; }
.col:nth-child(1) p, .col:nth-child(2) p { font-size: 25.6pt; line-height: 1.29; }
.col:nth-child(1) .caption, .col:nth-child(2) figcaption { font-size: 16.4pt; line-height: 1.24; }
.data-code a { color: #000000; text-decoration: none; word-break: break-all; }
"""
body=f"""
<div class="poster">
  <header class="header">
    <div class="title-block">
      <div class="event">Microscopy Hackathon 3<br>Challenge 3.19: Know When to Stop</div>
      <div class="project">METRIX</div>
      <h1 class="title">Cost-Aware Sequential SEM Metrology for Eutectic Carbide Quantification: Evaluating Detector Utility and Stopping Reliability</h1>
      <div class="authors"><strong>Team METRIX</strong><br>dFRYX LAB<br>Microscopy Hackathon 3<br>Research poster, 18 December 2026</div>
    </div>
    <div class="qr-block">
      <div class="qr-pair">
        <div class="qr-item"><img class="qr" src="assets/qr_github.png" alt="GitHub Repository QR code"><div class="qr-label">GitHub Repository</div></div>
        <div class="qr-item">{qrslot2}<div class="qr-label">2-Minute Video</div></div>
      </div>
      <div class="qr-note">{'Video QR links to the supplied public video.' if video_url else 'Video QR position reserved; real QR will be inserted when the public video link is supplied.'}</div>
    </div>
  </header>
  <main class="columns">
    <section class="col">
      <h2>Introduction</h2>
      <p>Reliable quantification of eutectic carbide area fraction in high-chromium cast iron by scanning electron microscopy (SEM) is challenged by detector choice, dwell time and specimen-dependent systematic bias. METRIX investigates when recorded observations provide sufficient evidence to accept a measurement, request another registered observation, or abstain. This retrospective proof of concept analyses the Standard Starter subset of the open-access SEM dataset of Bachmann et al. [1]: three specimens, twelve regions of interest (ROIs) and 48 registered 1024×1024 crops across four recorded detector views. Reference masks are approximate annotations, and the effective sample size is approximately three specimens. The outer test was previously exposed before the protocol was frozen; all outer results are therefore retrospective and post-hoc rather than pristine confirmatory evidence.</p>
      <h2>Materials and Methods</h2>
      <p>Image-only percentile normalization and per-view Otsu thresholding [2] were applied to acquired views with mask polarity fitted on training ROIs only. Area fractions were derived from Otsu masks. The low-dwell SE fraction received an additive offset fitted on specimen-held-out cross-fitted training records. Stage 1 acquires BSE-low and SE-low, compares their masks by D<sub>low</sub> = 1 − IoU and reports the mean fused fraction. If D<sub>low</sub> ≤ 0.70, the measurement is accepted. Otherwise one high-dwell BSE-high observation is requested; its fraction is fused with calibrated SE-low and accepted only if D<sub>high</sub> ≤ 0.70, otherwise the ROI is abstained. Segmentation metrics follow Taha and Hanbury [3]; sequential stopping concepts follow Wald [4]; probability calibration is discussed by Niculescu-Mizil and Caruana [5]. The frozen protocol is deterministic and requires no API key or language model.</p>
      <figure class="figure fig1">
        <div class="fig1-grid">
          <figure class="tile"><img src="assets/tile_bse_low.png" alt="BSE-low SEM micrograph"><div class="tile-label">(a) BSE-low, acquired</div></figure>
          <figure class="tile"><img src="assets/tile_se_low.png" alt="SE-low SEM micrograph"><div class="tile-label">(b) SE-low, acquired</div></figure>
          <figure class="tile"><img src="assets/tile_pred_mask.png" alt="Predicted Otsu mask"><div class="tile-label">(c) BSE-low Otsu mask, inspection</div></figure>
          <figure class="tile"><img src="assets/tile_xor.png" alt="XOR disagreement map after escalation"><div class="tile-label">(d) XOR disagreement, escalated ROI</div></figure>
        </div>
        <figcaption><strong>Figure 1. Recorded SEM evidence and stopping logic.</strong> (a–c) Accepted example Q980_0h_WC Detail Vilella: only BSE-low and SE-low were requested during replay; BSE-high was not acquired by the policy and is not displayed. The Otsu mask in (c) is shown for inspection only; the reported quantity is the fused area fraction, not the area of this displayed BSE mask. (d) AsCast Detail Nital: BSE-low/SE-low masks disagreed, BSE-high was requested, disagreement persisted and the ROI was abstained; no candidate fraction is accepted.</figcaption>
      </figure>
    </section>
    <section class="col">
      <h2>Results</h2>
      <p>The adaptive policy accepted 11 of 12 ROIs (coverage 0.917). Accepted-only macro mean absolute error (MAE) was 8.20 percentage points (pp; pooled accepted MAE 8.66 pp, accepted macro IoU 0.521) at a total cost proxy of 20,552,089.6 units, 15.7% of the always-high reference. This accepted-only value is selective: it results from abstaining on a single gross outlier. All-region macro MAE was 11.32 pp, which is not superior to the low-dwell complementary detector pair (11.30 pp at 7.7% of always-high cost) or the equal-cost random-escalation mean (11.27 pp over 20 seeds). All-region MAE is therefore the primary basis for comparing policies with unequal coverage. Pooled zero calibration bias for SE-low follows algebraically from the fold-offset construction and is not evidence of universal unbiasedness; per-specimen residual biases were −11.27, −2.23 and +13.50 pp. Per-specimen comparisons also have unequal coverage: AsCast accepted 3/4 ROIs under the adaptive policy whereas full-coverage baselines accept all four.</p>
      <figure class="figure">
        <img src="assets/Figure2_B_policy_MAE_coverage.png" alt="Policy all-region and accepted MAE with coverage">
        <figcaption><strong>Figure 2. Measurement performance across 12 ROIs.</strong> Grey bars show all-region MAE; green bars show accepted-only MAE. Adaptive T = 0.70 achieves accepted-only MAE 8.20 pp at coverage 11/12 but all-region MAE 11.32 pp, not better than low-dwell pair fusion (11.30 pp) or equal-cost random escalation (11.27 pp). Immediate abstention at T = 0.70 gives identical accepted metrics with 51.02% lower total cost proxy, a threshold-specific post-hoc result.</figcaption>
      </figure>
      <p>The prespecified indicator D<sub>low</sub> had AUROC 0.875 for absolute error greater than 5 pp (eight positive and four negative ROIs), but discrimination was fragile: AUROC fell to 0.667 after excluding all Nital ROIs and ranged from 0.833 to 1.000 in leave-one-specimen-out review. Other online indicators performed poorly; the four-view raw fraction range is unavailable online and had descriptive AUROC 0.469. Mask disagreement is therefore interpreted as a reliability indicator, not as calibrated uncertainty or an error probability. At T = 0.70, immediate abstention without high-dwell upgrading reduced the cost proxy by 51.02% with unchanged decisions and accepted metrics. Escalation changes decisions at lower thresholds (T = 0.50, 0.60 and 0.65), so this saving is threshold-specific and does not demonstrate that high-dwell imaging is never useful.</p>
      <figure class="figure">
        <div class="fig-small-pair">
          <img src="assets/Figure3_A_reliability_indicator_AUROC.png" alt="Reliability indicator AUROC panel A">
          <img src="assets/Figure3_C_cost_proxy_by_policy.png" alt="Cost proxy by policy panel C">
        </div>
        <figcaption><strong>Figure 3. Reliability and observation trade-off.</strong> (A) AUROC of online and diagnostic indicators for absolute error &gt; 5 pp. D<sub>low</sub> reaches 0.875 at stage 1 but declines to 0.667 excluding all Nital ROIs (descriptive; effective n ≈ 3 specimens). (C) Dwell-based cost proxy as a percentage of always-high cost. Fixed-high and calibrated-SE controls may be charged for additional observations beyond the detector used for their final estimate; labels identify the decision detector, not a single-view charge. Cost is a dwell-based proxy, dwell<sub>s</sub> × 10<sup>6</sup> × pixels over distinct acquired views, not measured acquisition time or electron dose.</figcaption>
      </figure>
    </section>
    <section class="col">
      <h2>Failure Analysis</h2>
      <p>Error tolerance was 5 pp absolute error. Seven of eleven accepted measurements were wrong stops (macro fraction of accepted 0.611; pooled 7/11 = 0.636), and all four accepted ROIs from specimen Q980_9h_AC exceeded tolerance because of shared specimen-level bias that detector agreement cannot detect. The signed-error decomposition separates deficit without value (DN), deficit with value (DV), overcall without value (ON) and overcall with value (OV); a negative change in absolute error denotes improvement and a positive change deterioration. For XOR error-pixel decomposition, per-ROI category shares were summarized as the mean of the three specimen-specific shares (four ROIs per specimen); the categories partition total XOR error pixels around the approximate reference mask, with a ±2 px band around the mask boundary.</p>
      <figure class="figure">
        <img src="assets/Figure4_A_adaptive_signed_error_wrong_stop.png" alt="Adaptive signed error and wrong-stop status by specimen and ROI">
        <figcaption><strong>Figure 4. Failure analysis of the adaptive policy.</strong> Signed error is prediction minus reference. Green bars denote accepted regions within 5 pp; orange bars denote accepted wrong stops above 5 pp; grey hatched bars are abstained. Q980_9h_AC contributes four wrong stops; AsCast Detail Nital is the sole abstention (error 40.55 pp). High-dwell BSE improved 7 ROIs and worsened 5 (mean change in |error| −0.84 pp). Reliability scores are mask-disagreement indices, not confidence probabilities.</figcaption>
      </figure>
      <h2>Discussion</h2>
      <p>Two findings frame the contribution. First, a low-dwell complementary detector pair can be a cost-efficient measurement strategy relative to high-dwell acquisition on average (11.30 vs 14.41 pp all-region error), yet performance is specimen-dependent and worse than BSE-low/high on Q980_9h_AC. Second, abstention improves accepted-only summaries without improving all-region error for a fixed estimator. Against 144 matched cost-and-coverage enumerations, the adaptive accepted MAE ranked better than 136, equal to one and worse than seven controls; this is a descriptive structured enumeration, not 144 independent experiments. The gate flagged one gross outlier but missed systematic specimen-level bias, leaving stopping reliability unresolved.</p>
      <h2>Limitations</h2>
      <p>The study uses three specimens and twelve ROIs (effective n ≈ 3), so no specimen-generalizable significance is claimed and no formal confidence intervals are reported. The outer test was exposed before freeze and all outer results are retrospective/post-hoc. Reference masks are approximate, Otsu IoU was modest, and ±2 px boundary perturbations changed individual errors without overturning the main conclusions. Calibration-by-construction yields pooled zero bias only. Cost is a dwell-based proxy, not time or electron dose. There is no live SEM control and no verified physical scale or area units; an SE-high cross-check is not implemented in frozen v1.</p>
      <h2>Conclusions</h2>
      <p>METRIX provides a transparent proof of concept for evidence-aware acceptance, escalation and abstention from recorded SEM views. Its strongest result is not a solved stopping rule: accepted-only error improves through abstention, all-region error is not superior to simple controls, and shared systematic bias remains undetected by detector agreement. Prospective validation with more specimens and calibrated uncertainty is required before autonomous metrology claims.</p>
      <h2>Data and Code Availability</h2>
      <div class="data-code"><p>Public repository: <a href="https://github.com/dFRYXlab/METRIX">https://github.com/dFRYXlab/METRIX</a> (MIT-licensed code; frozen deterministic v1, interactive Workbench, notebooks and figure package). Standard Starter data derive from Zenodo record DOI 10.5281/zenodo.21931379 (CC BY 4.0); subsetting, cropping and derived annotations are changes. Frozen v1 is deterministic and API-key-free; AI-assisted development and documentation are disclosed separately in repository documentation. No exploratory Claude-assisted method is included in the reported results.</p></div>
      <h2>References</h2>
      <ol class="refs">
        <li>Bachmann, B.-I., Stiefel, M., Müller, M., &amp; Mücklich, F. T. (2026). A Systematically Designed Open-Access SEM Dataset and Robustness Benchmark for Machine Learning-Based Microstructure Segmentation: A High-Chromium Cast Iron Case Study [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21931379</li>
        <li>Otsu, N. (1979). A threshold selection method from gray-level histograms. IEEE Transactions on Systems, Man, and Cybernetics, 9(1), 62–66. https://doi.org/10.1109/TSMC.1979.4310076</li>
        <li>Taha, A. A., &amp; Hanbury, A. (2015). Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool. BMC Medical Imaging, 15, 29. https://doi.org/10.1186/s12880-015-0068-x</li>
        <li>Wald, A. (1945). Sequential tests of statistical hypotheses. The Annals of Mathematical Statistics, 16(2), 117–186. https://doi.org/10.1214/aoms/1177731118</li>
        <li>Niculescu-Mizil, A., &amp; Caruana, R. (2005). Predicting good probabilities with supervised learning. Proceedings of the 22nd International Conference on Machine Learning (ICML '05), 625–632. https://doi.org/10.1145/1102351.1102430</li>
        <li>DL4EM. (2026). michack3-reliable-sem: Microscopy Hackathon 3 starter repository and Challenge 3.19 materials [Software and challenge documentation]. GitHub. https://github.com/DL4EM/michack3-reliable-sem (accessed 18 December 2026).</li>
      </ol>
    </section>
  </main>
</div>
"""
html=f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>METRIX A0 Scientific Poster v2.0</title><style>{CSS}</style></head><body>{body}</body></html>"
html_path=ROOT/"METRIX-Poster-A0-v2.0.html"; html_path.write_text(html,encoding="utf-8")
pdf_path=ROOT/"METRIX-Poster-A0-v2.0.pdf"
if pdf_path.exists(): pdf_path.unlink()
cmd=[CHROME,"--headless=new","--disable-gpu","--no-pdf-header-footer","--print-to-pdf="+str(pdf_path),"--print-to-pdf-no-header","--disable-extensions","--no-first-run",html_path.as_uri()]
r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
print("chrome rc",r.returncode,r.stderr[-300:])
doc=fitz.open(pdf_path); print("pages",doc.page_count,"size mm",round(doc[0].rect.width/72*25.4,2),round(doc[0].rect.height/72*25.4,2))
preview=ROOT/"METRIX-Poster-A0-v2.0-preview.png"; pix=doc[0].get_pixmap(dpi=100); pix.save(preview); print("preview",pix.width,pix.height)
# QR decode from rendered preview
import cv2, numpy as np
img=cv2.imread(str(preview)); det=cv2.QRCodeDetector(); val,pts,_=det.detectAndDecode(img); print("QR decoded:",val)
info={"github_qr_decoded":val,"github_qr_matches":val==GITHUB,"video_url_supplied":bool(video_url),"video_url":video_url,"qr_slot2_status":"real QR generated" if video_url else "reserved placeholder (no fabricated URL/QR)","qr_github_image_size":qr_github_size,"qr_video_image_size":qr_video_size}
(ROOT/"Validation").mkdir(exist_ok=True)
(ROOT/"Validation"/"build-info.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
print(info)



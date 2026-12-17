#!/usr/bin/env python3
from __future__ import annotations
import subprocess, json, hashlib
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parent
CHROME=r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CSS="""
@page { size: A4; margin: 13mm 14mm 12mm 14mm; }
* { box-sizing: border-box; }
body { font-family: "Times New Roman", Times, serif; font-size: 9.65pt; line-height: 1.235; color:#000; margin:0; }
h1 { font-family: "Times New Roman", Times, serif; font-size: 16.0pt; line-height:1.12; margin: 0 0 2.2mm 0; text-align: left; }
.meta { font-size: 10pt; line-height:1.25; margin-bottom: 2.6mm; }
.rule { border-top: 0.45mm solid #000; margin: 1.8mm 0 2.6mm 0; }
.abstract { font-size: 9.45pt; line-height:1.23; margin: 0 0 1.9mm 0; padding: 0; }
h2 { font-family: "Times New Roman", Times, serif; font-size: 10.7pt; margin: 2.5mm 0 0.8mm 0; line-height:1.10; }
p { margin: 0 0 1.35mm 0; text-align: justify; }
table { width: 100%; border-collapse: collapse; margin: 1.4mm 0 2.2mm 0; font-size: 8.05pt; line-height: 1.10; }
th, td { border-top: 0.25pt solid #000; border-bottom: 0.25pt solid #000; padding: 0.55mm 0.9mm; text-align: left; vertical-align: top; }
th { font-weight: 700; }
td.num, th.num { text-align: right; white-space: nowrap; }
.caption { font-size: 7.9pt; line-height:1.15; margin: 0.7mm 0 1.6mm 0; }
.refs { font-size: 8.25pt; line-height: 1.16; margin: 0.5mm 0 0 0; padding-left: 5.2mm; }
.refs li { margin-bottom: 0.7mm; padding-left: 0.8mm; }
.note { font-size: 8.8pt; line-height:1.2; margin-top: 1.2mm; }
a { color:#000; text-decoration:none; }
"""
ABSTRACT="We examine when a scanning electron microscopy (SEM) metrology workflow has sufficient evidence to accept a eutectic-carbide area-fraction measurement, request another recorded observation, or abstain. METRIX, a deterministic label-blind protocol, fuses low-dwell backscattered-electron (BSE-low) and secondary-electron (SE-low) estimates after a training-only additive offset and treats their mask disagreement as a reliability indicator. On a retrospective Standard Starter benchmark of three specimens and twelve regions of interest (ROIs), the adaptive policy accepts 11 of 12 ROIs with accepted-only macro mean absolute error (MAE) of 8.20 percentage points (pp), but seven accepted measurements exceed the 5 pp tolerance. Its all-region MAE of 11.32 pp is not superior to the low-dwell detector pair (11.30 pp) or equal-cost random escalation (11.27 pp). The results establish a transparent proof of concept and demonstrate that detector agreement and accepted-only summaries are insufficient evidence of reliable stopping."
BODY="""
<p class="abstract"><strong>Abstract.</strong> {ABSTRACT}</p>
<h2>1. Research objective</h2>
<p>Quantification of eutectic carbide area fraction in high-chromium cast iron by SEM is sensitive to detector physics, dwell time, and specimen-level bias. METRIX addresses a decision problem rather than only an estimator problem: given evidence available at a stopping point, should the workflow <em>accept</em> a measurement, <em>request</em> another recorded view, or <em>abstain</em>? The objective is to evaluate whether cross-detector mask disagreement can support this decision, how additional high-dwell observations affect error and cost, and where the reliability reasoning fails.</p>
<h2>2. Materials and methods</h2>
<p>The study uses the authorized Standard Starter subset of an open-access SEM dataset [1]: three specimens (AsCast, Q980_0h_WC and Q980_9h_AC), four ROIs per specimen, and 48 co-registered 1024 × 1024 crops across BSE-low, SE-low, BSE-high and SE-high views. The targets are approximate reference annotations of the carbide class; there is no verified physical scale or area unit. Each acquired view is percentile-normalized and segmented with per-view Otsu thresholding [2], with bright/dark polarity fitted on training ROIs only. The low-dwell BSE-low mask yields a raw fraction. The low-dwell SE-low fraction receives one additive offset fitted on specimen-held-out cross-fitted training records; BSE fractions remain uncalibrated.</p>
<p>At stage 1 the policy always acquires BSE-low and SE-low, fuses their fractions by their mean, and computes <em>D</em><sub>low</sub> = 1 − IoU(mask<sub>BSE-low</sub>, mask<sub>SE-low</sub>). If <em>D</em><sub>low</sub> ≤ 0.70, it stops and accepts the fused fraction. Otherwise it requests one high-dwell BSE-high observation, fuses BSE-high with calibrated SE-low, and accepts only if <em>D</em><sub>high</sub> ≤ 0.70; otherwise the ROI is abstained. The inference path reads no reference masks, unrequested views, or evaluator-only fields. The protocol is deterministic, requires frozen recorded data and no API key, and is implemented as an interactive Workbench with acquired-only viewing, sequential replay, decision traces and evaluation-mode isolation.</p>
<h2>3. Evaluation protocol</h2>
<p>Specimen-held-out folds rotate one specimen out at a time (3 folds; 12 outer ROIs). The 5 pp absolute-error tolerance defines wrong stops among accepted measurements. Metrics include accepted coverage, accepted-only macro MAE (mean of specimen means), pooled accepted MAE (mean over accepted ROIs), all-region macro MAE (all 12 ROIs), accepted IoU [3], wrong-stop fractions with both denominators, and a dwell-based cost proxy, <em>dwell</em><sub>s</sub> × 10<sup>6</sup> × pixels summed over distinct acquired views. Cost is not measured acquisition time or electron dose. Comparators include training-mean, always-low, always-high, calibrated-SE-only, low-dwell fused pair, high-dwell pair, thresholds 0.50–0.95, equal-cost random escalation (20 frozen seeds), and exact descriptive enumerations at matched coverage or cost. All results are retrospective and post-hoc. An earlier evaluator-only diagnostic exposed the outer-test predictions and labels before the design was frozen; consequently the outer test is not pristine confirmation, and effective sample size is approximately three specimens. No specimen-generalizable significance claim is made.</p>
<h2>4. Principal quantitative findings</h2>
<table>
<tr><th>Strategy (outer 12 ROIs)</th><th class="num">Coverage</th><th class="num">All-region MAE (pp)</th><th class="num">Accepted MAE (pp)</th><th class="num">Wrong stop / accepted</th><th class="num">Cost proxy (% always-high)</th></tr>
<tr><td>Training mean (accept all)</td><td class="num">12/12</td><td class="num">14.26</td><td class="num">14.26</td><td class="num">1.000</td><td class="num">5,033,165 (3.8%)</td></tr>
<tr><td>Always BSE-low (accept all)</td><td class="num">12/12</td><td class="num">15.67</td><td class="num">15.67</td><td class="num">0.750</td><td class="num">5,033,165 (3.8%)</td></tr>
<tr><td>Always BSE-high (accept all)</td><td class="num">12/12</td><td class="num">14.41</td><td class="num">14.41</td><td class="num">0.667</td><td class="num">130,862,285 (100%)</td></tr>
<tr><td>Calibrated SE-low (accept all)</td><td class="num">12/12</td><td class="num">10.19</td><td class="num">10.19</td><td class="num">0.667</td><td class="num">10,066,330 (7.7%)</td></tr>
<tr><td>Low-dwell complementary detector pair (fused, accept all)</td><td class="num">12/12</td><td class="num">11.30</td><td class="num">11.30</td><td class="num">0.667</td><td class="num">10,066,330 (7.7%)</td></tr>
<tr><td><strong>METRIX adaptive, T = 0.70</strong></td><td class="num"><strong>11/12</strong></td><td class="num"><strong>11.32</strong></td><td class="num"><strong>8.20</strong></td><td class="num"><strong>0.611</strong></td><td class="num"><strong>20,552,090 (15.7%)</strong></td></tr>
<tr><td>Immediate abstention at T = 0.70 (post-hoc, no upgrade)</td><td class="num">11/12</td><td class="num">11.30</td><td class="num">8.20</td><td class="num">0.611</td><td class="num">10,066,330 (7.7%)</td></tr>
</table>
<p class="caption"><strong>Table 1.</strong> Canonical frozen outer-test metrics (rounded for display; denominators in text). Accepted-only MAE is macro (mean of specimen means) except where pooled; wrong-stop fraction is macro among accepted ROIs (0.611; pooled 7/11 = 0.636). Cost percentages use always-high total 130,862,284.8 units as reference. All comparisons are retrospective/post-hoc.</p>
<p>The adaptive policy accepts 11 of 12 ROIs. Its accepted-only macro MAE is 8.20 pp (pooled accepted MAE 8.66 pp; accepted macro IoU 0.521), but this value is achieved by abstaining on one gross outlier whose 40.55 pp error remains in the all-region metric. All-region macro MAE is 11.32 pp and is not better than the low-dwell complementary detector pair (11.30 pp) or the equal-cost random-escalation mean (11.27 pp). The low-dwell pair is not an equal-cost comparator to the adaptive policy: its total cost proxy is 10,066,329.6 (7.7% of always-high) versus adaptive 20,552,089.6 (15.7%); the equal-cost random comparator operates at the adaptive cost level. Fixed-high and calibrated-SE controls may be charged for additional observations beyond the detector used for their final estimate, so labels identify the decision detector rather than a single-view charge.</p>
<p>Against 144 exact matched-cost-and-coverage enumerations (a descriptive 12 × 12 grid, not independent experiments), adaptive accepted MAE is lower than 136 controls, equal to one and higher than seven; for all-region MAE, 96 controls are better, 12 equal and 36 worse. At T = 0.70 immediate abstention without high-dwell upgrading yields unchanged accept/abstain decisions and accepted metrics while reducing the cost proxy by 51.02% (to 10,066,329.6). Escalation changes decisions at T = 0.50, 0.60 and 0.65, so the saving is threshold-specific and does not establish that high-dwell imaging is never useful.</p>
<h2>5. Reliability and stopping limitations</h2>
<p>Seven of eleven accepted measurements exceed the 5 pp tolerance (macro 0.611; pooled 0.636), and all four accepted ROIs from Q980_9h_AC are wrong because of shared specimen-level bias. The stage-1 indicator D<sub>low</sub> has AUROC 0.875 for |error| &gt; 5 pp, but this discrimination is fragile and confounded: AUROC is 0.667 excluding Nital ROIs, and per-specimen/ROI-type associations are descriptive only. Pooled zero bias for calibrated SE-low follows algebraically from fold-mean offset construction and does not establish universal unbiasedness; per-specimen residual biases are −11.27, −2.23 and +13.50 pp. Mask disagreement is a reliability indicator, not calibrated uncertainty or an error probability [5]. High-dwell BSE improved 7 ROIs and worsened 5 (mean change in |error| −0.84 pp), and boundary perturbation by ±2 px altered individual errors without overturning the main conclusions. Approximate reference masks, lack of verified physical scale, absent live microscope control and proxy-only cost preclude operational metrology claims.</p>
<h2>6. Scientific conclusions</h2>
<p>METRIX provides a transparent proof of concept for evidence-aware stopping from recorded SEM observations. A low-dwell complementary detector pair is a cost-efficient measurement strategy relative to high-dwell acquisition on average, yet performance is specimen-dependent. Abstention improves accepted-only summaries but not all-region error for a fixed estimator, and detector agreement fails to detect shared systematic bias. Reliable autonomous stopping therefore requires explicit bias guards, prospective validation on additional specimens and calibrated uncertainty; the present results do not establish those capabilities.</p>
<h2>7. Reproducibility and code availability</h2>
<p>Public source code, frozen deterministic METRIX v1, interactive Workbench, notebooks, figure package and data dictionary are available at <a href="https://github.com/dFRYXlab/METRIX">https://github.com/dFRYXlab/METRIX</a> under the MIT license. The outer benchmark was previously exposed before freeze; all outer numbers should be reproduced as retrospective evidence. Frozen v1 is deterministic and API-key-free and uses no Claude or other LLM in its scientific pipeline or results. Free-model coding and audit tools (OpenCode, DeepSeek, GLM) assisted development, figures, documentation and verification. An earlier Claude review provided conceptual feedback on exploratory proposals; a separate exploratory Claude API workstream under v2.0 is not part of frozen v1 results, and no validated exploratory method is integrated or claimed here. Standard Starter data derive from Zenodo record DOI 10.5281/zenodo.21931379 (CC BY 4.0); subsetting, cropping and derived masks are changes. No raw or private credentials are included.</p>
<h2>References</h2>
<ol class="refs">
<li>Bachmann, B.-I., Stiefel, M., Müller, M., &amp; Mücklich, F. T. (2026). A Systematically Designed Open-Access SEM Dataset and Robustness Benchmark for Machine Learning-Based Microstructure Segmentation: A High-Chromium Cast Iron Case Study [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21931379</li>
<li>Otsu, N. (1979). A threshold selection method from gray-level histograms. IEEE Transactions on Systems, Man, and Cybernetics, 9(1), 62–66. https://doi.org/10.1109/TSMC.1979.4310076</li>
<li>Taha, A. A., &amp; Hanbury, A. (2015). Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool. BMC Medical Imaging, 15, 29. https://doi.org/10.1186/s12880-015-0068-x</li>
<li>Wald, A. (1945). Sequential tests of statistical hypotheses. The Annals of Mathematical Statistics, 16(2), 117–186. https://doi.org/10.1214/aoms/1177731118</li>
<li>Niculescu-Mizil, A., &amp; Caruana, R. (2005). Predicting good probabilities with supervised learning. Proceedings of the 22nd International Conference on Machine Learning (ICML '05), 625–632. https://doi.org/10.1145/1102351.1102430</li>
<li>DL4EM. (2026). michack3-reliable-sem: Microscopy Hackathon 3 starter repository and Challenge 3.19 materials [Software and challenge documentation]. GitHub. https://github.com/DL4EM/michack3-reliable-sem</li>
</ol>
""".replace("{ABSTRACT}",ABSTRACT)
html=f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>METRIX: Cost-Aware Sequential SEM Metrology for Eutectic Carbide Quantification — Evaluating Detector Utility and Stopping Reliability</title><style>{CSS}</style></head><body>
<h1>METRIX: Cost-Aware Sequential SEM Metrology for Eutectic Carbide Quantification — Evaluating Detector Utility and Stopping Reliability</h1>
<div class="meta"><strong>Team METRIX, dFRYX LAB</strong><br>Microscopy Hackathon 3, Challenge 3.19: Know When to Stop<br>Extended abstract (two pages), 18 December 2026</div>
<div class="rule"></div>
{BODY}</body></html>"""
(ROOT/"METRIX-PROJECT-SUMMARY-2PAGE-v2.0.html").write_text(html,encoding="utf-8")
pdf=ROOT/"METRIX-PROJECT-SUMMARY-2PAGE.pdf"
if pdf.exists(): pdf.unlink()
r=subprocess.run([CHROME,"--headless=new","--disable-gpu","--no-pdf-header-footer","--print-to-pdf="+str(pdf),"--disable-extensions","--no-first-run",(ROOT/"METRIX-PROJECT-SUMMARY-2PAGE-v2.0.html").as_uri()],capture_output=True,text=True,timeout=120)
doc=fitz.open(pdf); fonts=sorted({f[3] for p in doc for f in p.get_fonts()}); sizes=[(round(p.rect.width/72*25.4,1),round(p.rect.height/72*25.4,1)) for p in doc]
for i,p in enumerate(doc):
    pix=p.get_pixmap(dpi=110); pix.save(ROOT/f"verification-page-{i+1}.png")
text="\n".join(p.get_text() for p in doc)
checks={"pdf_pages":doc.page_count,"page_sizes_mm":sizes,"fonts":fonts,"all_fonts_tnr":all("TimesNewRoman" in f or "Times New Roman" in f for f in fonts),"pdf_bytes":pdf.stat().st_size,"pdf_sha256":hashlib.sha256(pdf.read_bytes()).hexdigest(),"contains_all_sections":all(s in text for s in ["Research objective","Materials and methods","Evaluation protocol","Principal quantitative findings","Reliability and stopping limitations","Scientific conclusions","Reproducibility and code availability","References"]),"mentions_retrospective_outer_exposure":"previously exposed" in text or "previously" in text,"corrected_cost_statement":"not an equal-cost comparator" in text,"no_old_internal_hashes":"SHA-256" not in text and "sha256" not in text.lower(),"status":"CONTENT CANDIDATE / HUMAN REVIEW REQUIRED"}
(ROOT/"verification").mkdir(exist_ok=True); (ROOT/"verification"/"summary-verification.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
print(json.dumps(checks,indent=2))


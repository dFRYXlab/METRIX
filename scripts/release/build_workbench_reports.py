#!/usr/bin/env python3
from __future__ import annotations
import csv, json, shutil, hashlib, datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(r"G:\michack3-portable\release\Workbench-Overnight-Validation-2026-12-18")
FONTS=Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("TNR",str(FONTS/"times.ttf"))); pdfmetrics.registerFont(TTFont("TNR-Bold",str(FONTS/"timesbd.ttf"))); pdfmetrics.registerFont(TTFont("TNR-Italic",str(FONTS/"timesi.ttf"))); pdfmetrics.registerFont(TTFont("TNR-BoldItalic",str(FONTS/"timesbi.ttf")))
TODAY="2026-12-18 00:55 ICT"

def jload(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def sha(p):
    h=hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()

def md_to_pdf(md_path: Path, pdf_path: Path, title: str):
    md=md_path.read_text(encoding="utf-8")
    styles={
      "title":ParagraphStyle("title",fontName="TNR-Bold",fontSize=17,leading=21,spaceAfter=5,textColor=colors.HexColor("#111111")),
      "h1":ParagraphStyle("h1",fontName="TNR-Bold",fontSize=12.5,leading=15,spaceBefore=9,spaceAfter=3,textColor=colors.HexColor("#111111")),
      "h2":ParagraphStyle("h2",fontName="TNR-Bold",fontSize=10.8,leading=13,spaceBefore=6,spaceAfter=2),
      "body":ParagraphStyle("body",fontName="TNR",fontSize=9.2,leading=11.8,spaceAfter=2.6),
      "bullet":ParagraphStyle("bullet",fontName="TNR",fontSize=9.2,leading=11.8,leftIndent=11,firstLineIndent=-8,spaceAfter=1.6),
      "small":ParagraphStyle("small",fontName="TNR",fontSize=8,leading=10,spaceAfter=2,textColor=colors.HexColor("#333333")),
    }
    def inline(t):
        t=escape(t); t=t.replace("&lt;br&gt;","<br/>")
        # bold
        import re
        t=re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",t); t=re.sub(r"`(.+?)`",r"<font face='TNR-Italic'>\1</font>",t); return t
    flow=[]; lines=md.splitlines(); i=0
    while i<len(lines):
        line=lines[i].rstrip()
        if line.startswith("|") and i+1<len(lines) and set(lines[i+1].replace("|","").replace(":","").replace("-","").replace(" ",""))==set():
            rows=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                cells=[c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c)<=set("-: ") for c in cells): rows.append(cells)
                i+=1
            data=[[Paragraph(inline(c),styles["small"]) for c in row] for row in rows]
            ncol=max(len(r) for r in rows); colw=(180*mm)/ncol
            tbl=Table(data,colWidths=[colw]*ncol,repeatRows=1)
            tbl.setStyle(TableStyle([("FONTNAME",(0,0),(-1,-1),"TNR"),("FONTSIZE",(0,0),(-1,-1),8),("LEADING",(0,0),(-1,-1),9.5),("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#888888")),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#E8E8E8")),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2)]))
            flow.append(tbl); flow.append(Spacer(1,4)); continue
        if line.startswith("```"):
            code=[]
            i+=1
            while i<len(lines) and not lines[i].startswith("```"): code.append(lines[i]); i+=1
            flow.append(Preformatted("\n".join(code),ParagraphStyle("code",fontName="Courier",fontSize=7.2,leading=9,leftIndent=4,spaceAfter=4,backColor=colors.HexColor("#F3F3F3")))); i+=1; continue
        if line.startswith("# "): flow.append(Spacer(1,2)); flow.append(Paragraph(inline(line[2:]),styles["title"]))
        elif line.startswith("## "): flow.append(Paragraph(inline(line[3:]),styles["h1"]))
        elif line.startswith("### "): flow.append(Paragraph(inline(line[4:]),styles["h2"]))
        elif line.startswith("- "): flow.append(Paragraph("• "+inline(line[2:]),styles["bullet"]))
        elif line.strip()=="": flow.append(Spacer(1,1.5))
        else: flow.append(Paragraph(inline(line),styles["body"]))
        i+=1
    def footer(canv,doc):
        canv.saveState(); canv.setFont("TNR",7.5); canv.setFillColor(colors.HexColor("#555555")); canv.drawString(18*mm,10*mm,title); canv.drawRightString(A4[0]-18*mm,10*mm,f"Page {doc.page}"); canv.restoreState()
    doc=SimpleDocTemplate(str(pdf_path),pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm,title=title,author="MTC / OpenCode overnight validation")
    doc.build(flow,onFirstPage=footer,onLaterPages=footer)

def main():
    E=ROOT/"WORKBENCH-EXPORTED-RESULTS"; E.mkdir(exist_ok=True)
    for src,name in [(ROOT/"METRIX-ENV-A-DEV"/"exports","METRIX-ENV-A-DEV"),(ROOT/"METRIX-ENV-B-ISOLATED"/"exports","METRIX-ENV-B-ISOLATED"),(ROOT/"TRIAD-ENV-A-DEV"/"exports","TRIAD-ENV-A-DEV"),(ROOT/"TRIAD-ENV-B-ISOLATED"/"exports","TRIAD-ENV-B-ISOLATED")]:
        dst=E/name
        if dst.exists(): shutil.rmtree(dst)
        shutil.copytree(src,dst)
    # copy raw reports/logs to logs
    L=ROOT/"WORKBENCH-TEST-LOGS"
    for name in ["METRIX-ENV-A-DEV","METRIX-ENV-B-ISOLATED","TRIAD-ENV-A-DEV","TRIAD-ENV-B-ISOLATED"]:
        shutil.copy2(ROOT/name/"execution-report.json",L/f"{name}--execution-report.json")
    for extra in [ROOT/"METRIX-ENV-B-ISOLATED"/"runtime-evidence.json",ROOT/"METRIX-ENV-A-DEV"/"execution-report-firstrun-22.6s.json"]:
        if extra.exists(): shutil.copy2(extra,L/extra.name)
    A=jload(ROOT/"METRIX-ENV-A-DEV"/"execution-report.json"); B=jload(ROOT/"METRIX-ENV-B-ISOLATED"/"execution-report.json"); C=jload(ROOT/"TRIAD-ENV-A-DEV"/"execution-report.json"); D=jload(ROOT/"TRIAD-ENV-B-ISOLATED"/"execution-report.json")
    # CSV METRIX
    met=[("Metric","Environment A — existing development runtime","Environment B — isolated packaged runtime"),
     ("Application launch","PASS — local server launched from source with system Python 3.14.4 workbench\\serve.py","PASS — freshly extracted verified portable v1.0 ZIP (123,429,659 bytes) launched via METRIX.exe from path with spaces"),
     ("Cold-start duration","22.62 s first clean cold run; 39.637 s confirmation rerun with --refit (cache bypassed)","47.495 s cold run with fresh cache; 12.633 s warm-cache rerun"),
     ("Dataset loading duration","0.0083 s first run; 0.0182 s rerun to GET /api/rois; /api/meta 0.0054–0.0097 s","0.0166 s GET /api/rois; /api/meta 0.0092 s; bundled processed data under extracted app"),
     ("Scientific processing duration","All 12 ROIs stepwise replay 2.429 s first run; 2.618 s rerun. Benchmark API 0.017–0.0287 s. Evaluation blocked pre-decision then allowed post-decision.","All 12 ROIs stepwise replay 1.775 s. Benchmark API 0.0198 s. Evaluation blocked pre-decision (409) then allowed post-decision (200 consistent)."),
     ("Total workflow duration","28.138 s first run; 45.593 s confirmation rerun (launch + dataset + benchmark + all-12 replay + exports)","52.213 s cold run; 17.318 s warm-cache rerun"),
     ("Report export duration","3.0637 s first run; 3.2916 s rerun for observation JSON + evaluation JSON + observation ZIP (12 files)","2.906 s for observation JSON + evaluation JSON + observation ZIP (12 files)"),
     ("CPU usage","Not captured reliably: psutil process-tree sampling in harness returned empty (instrumentation gap); app executed and shut down cleanly.","Cumulative process-tree CPU ≈30.03 s recorded at live follow-up (23.14 s user + 6.66 s system for bundled Python; plus launcher 0.23 s); includes startup fold fitting. Instantaneous CPU % not sampled."),
     ("Peak RAM usage","Not captured reliably (same harness instrumentation gap).","Peak working set sum ≈355.9 MB (bundled Python 340.6 MB + launcher 15.3 MB); post-workflow RSS 18.0 MB (Python 15.3 MB + launcher 2.7 MB)."),
     ("Runtime executable paths","C:\\Python314\\python.exe (Python 3.14.4) running G:\\michack3-wb\\workbench\\serve.py; code from G:\\michack3-wb; data G:\\michack3-work\\data\\processed; results G:\\michack3-wb\\results.","G:\\michack-portable-overnight\\METRIX ENV B Isolated\\fresh\\METRIX\\METRIX.exe (PID 23416) → bundled child PID 3476: ...\\fresh\\METRIX\\runtime\\python.exe -X utf8 ...\\fresh\\METRIX\\application\\workbench\\portable_app.py --no-browser --port 8772. Both executable paths inside extracted folder."),
     ("External dependencies","System Python 3.14.4 + installed repo dependencies (FastAPI/uvicorn/numpy/scipy/Pillow etc.); source repo and frozen results on G:. No network/CDN calls; localhost only.","None outside extracted bundle. Restricted process environment: PATH=C:\\Windows\\System32;C:\\Windows; PYTHONPATH/PYTHONHOME/NODE_PATH/VIRTUAL_ENV absent; bundled Python 3.14.4 and pinned site-packages used; Node not required; external HTTP/HTTPS/ALL_PROXY pointed to dead 127.0.0.1:9 while NO_PROXY=127.0.0.1,localhost; UI served offline."),
     ("Scientific numerical outputs","Benchmark key checks match canonical exactly (0 mismatches): coverage 11/12, accepted macro MAE 8.200461334652372 pp, pooled 8.657853711735118 pp, all-region 11.315175890922546 pp, cost 20,552,089.6, wrong-stop/all 0.5833333333333334, wrong-stop/accepted 0.611111111111111. Replay decisions/requested/cost 12/12 matched frozen rows. Nital sequence ended ABSTAIN after bse_low,se_low,bse_high; cost proxy 11,114,905.6.","Identical canonical values and 12/12 replay match; Nital sequence same REQUEST→ABSTAIN, cost proxy 11,114,905.6. Benchmark CSV SHA-256 a670f4e4fbf77d83a2fb97fe417bd1449c5bf2559342f827c19182462d0ff5ce same as Env A. No scientific discrepancy."),
     ("Exported files","Saved in WORKBENCH-EXPORTED-RESULTS\\METRIX-ENV-A-DEV: benchmark.json, benchmark_policies_summary.csv, replay_all_12_states.json, AsCast_Detail_Nital_observation.json (25,061 B), _evaluation.json (36,432 B), _observation.zip (12 files), extracted ZIP, real SEM PNGs/mask overlays.","Saved in WORKBENCH-EXPORTED-RESULTS\\METRIX-ENV-B-ISOLATED: same set; observation JSON 25,397 B, evaluation JSON 36,768 B, ZIP 12 files incl. manifest.json, trace.csv, roi_summary.csv, observations/masks/overlays PNGs; extracted and opened."),
     ("Errors and warnings","Harness bug (one http helper unpack) fixed before successful runs; application checks 12/12 PASS, no app errors. No runtime-fatal warnings.","Initial process-sampling instrumentation gap corrected via live process_iter follow-up (runtime-evidence.json); application checks 14/14 PASS, no app errors. Unsigned executable may trigger SmartScreen on interactive download; CLI launch not blocked."),
     ("Final execution status","VERIFIED — PASS 12/12 checks; real GUI interaction completed full Start→Step→REQUEST→Step→ABSTAIN; 12 browser screenshots + 3 desktop screenshots.","VERIFIED — PASS 14/14 checks; full API execution, exports, restricted environment, clean Job Object shutdown (port 8772 closed, child gone); 12 browser screenshots.")]
    with (ROOT/"METRIX-ENVIRONMENT-COMPARISON.csv").open("w",newline="",encoding="utf-8-sig") as f: csv.writer(f).writerows(met)
    # CSV TRIAD
    tri=[("Metric","Environment A — existing development runtime","Environment B — isolated packaged runtime"),
     ("Application launch","PASS — existing AFM project venv Python 3.11.9 launched G:\\michack-afm\\afm-triad\\launcher.py (source, real engines).","PASS — freshly extracted verified AFM-TRIAD-Windows-x64-Portable.zip (94,586,324 bytes; 204.1 MB extracted) launched AFM-TRIAD.exe from path with spaces."),
     ("Cold-start duration","5.342 s to ready-file + /api/health","16.38 s to ready-file + /api/health"),
     ("Dataset loading duration","/api/defaults (48 demo curves + fraction options) 4.4287 s including lazy engine/module warm-up; real NHF files loaded in module roundtrips below.","/api/defaults 9.958 s including bundled lazy warm-up; real NHF files loaded in module roundtrips below."),
     ("Scientific processing duration","SIMULATE nominal 11.857 s; ASSESS demo clean 2.661 s; ASSESS real Albert_A_1.nhf 4.847 s roundtrip; RECONSTRUCT demo default 4.084 s; RECONSTRUCT real 54.9 MB NHF 8.128 s roundtrip; heldout/custom sim, 5 assess variants, 4 reconstruct methods and alternate settings also ran.","SIMULATE nominal 5.660 s; ASSESS demo clean 3.497 s; ASSESS real Albert_A_1.nhf 3.425 s roundtrip; RECONSTRUCT demo default 2.455 s; RECONSTRUCT real 54.9 MB NHF 3.699 s roundtrip; same coverage of variants/methods ran."),
     ("Total workflow duration","41.348 s (sum of launch + timed module/default/real-data stages in harness)","45.074 s (sum of launch + timed module/default/real-data stages in harness)"),
     ("Report export duration","Embedded in each module roundtrip; response export ZIP decoded/saved and all files opened. Not separately timed per ZIP.","Embedded in each module roundtrip; all export ZIPs decoded/saved/opened. Not separately timed per ZIP."),
     ("CPU usage","Cumulative process-tree CPU ≈78.95 s after workflow (venv shim 0.3 s RSS; base Python 3.11 358.2 MB RSS / 437.0 MB peak working set).","Cumulative process-tree CPU ≈56.02 s after workflow (single AFM-TRIAD.exe, RSS 390.0 MB, peak working set 466.1 MB). Instantaneous CPU % not sampled."),
     ("Peak RAM usage","Tree peak working set ≈441.0 MB; RSS after workflow 358.5 MB.","Tree peak working set ≈466.1 MB; RSS after workflow 390.0 MB."),
     ("Runtime executable paths","G:\\michack-afm\\.venv\\Scripts\\python.exe → base C:\\Users\\worap\\AppData\\Local\\Python\\pythoncore-3.11-64\\python.exe (observed in process tree); command G:\\michack-afm\\.venv\\Scripts\\python.exe G:\\michack-afm\\afm-triad\\launcher.py --no-browser --port 8781.","G:\\michack-portable-overnight\\TRIAD ENV B Isolated\\fresh\\AFM-TRIAD.exe (single packaged PyInstaller process; all runtime code/assets inside extracted folder)."),
     ("External dependencies","Existing G:\\michack-afm project venv Python 3.11.9 with h5py 3.16.0, numpy 2.4.6, matplotlib 3.11.2, Pillow etc plus source packages; no internet used. System Python 3.14 first attempt lacked h5py needed by real NHF reader, so correct existing project venv used.","None outside extracted bundle. Restricted process env PATH included only package-prepended ...\\_internal\\pywin32_system32 plus C:\\Windows\\System32;C:\\Windows; PYTHONPATH/PYTHONHOME/NODE_PATH/VIRTUAL_ENV absent; no system Python/Node on PATH; dead external proxy vars with NO_PROXY loopback; offline UI static audit clean."),
     ("Scientific numerical outputs","SIMULATE nominal exact standalone values peak|dx|=0.2140126159237477 µm, hold Δz=56.812440015938904 nm, peak|dz|=166.991937647326 nm; custom peak dx=0.21683198057749878; ASSESS demo scores clean 79.94, spikes 33.74, noise 20.26, row_offsets 30.0, blur 97.68; real Albert_A_1.nhf score 69.47 (detail 74.99, noise 71.54, line 66.7, consistency 61.53, no warnings); RECONSTRUCT demo RMSE 0.0542 nN, peak err 0.0277 nN, adhesion err 0.0245 nN; pca/pchip/cubic/linear demo RMSE 0.0325/0.1279/0.121/0.1818 nN; real 54,900,974-byte NHF source=nhf_upload RMSE 0.0873 nN, peak err 0.0387 nN, adhesion err 0.1987 nN.","Identical numerical outputs within displayed precision: nominal exact values; custom 0.21683198057749878; assess scores 79.94/33.74/20.26/30.0/97.68; real Albert_A_1 score 69.47 same subscores; reconstruct demo 0.0542/0.0277/0.0245 nN; four method values same; real NHF RMSE 0.0873 nN, peak 0.0387 nN, adhesion 0.1987 nN, source=nhf_upload. Cross-environment scientific consistency PASS."),
     ("Exported files","WORKBENCH-EXPORTED-RESULTS\\TRIAD-ENV-A-DEV: simulate_nominal/heldout/custom export ZIPs (simulation_timeseries.csv, virtual_sensors.csv, comparison_programme_timeseries.csv, summary.json, scientific_report.html); assess demo + variants + real Albert_A_1 exports (assessment_summary.json, scientific_report.html, quality_indicators.csv, real nhf_metadata.json); reconstruct demo + real NHF exports (reconstructed_curve.csv, all_methods_comparison.csv, data_size_estimate.csv, session_summary.json, scientific_report.html); rendered PNG figures.","Same structure in WORKBENCH-EXPORTED-RESULTS\\TRIAD-ENV-B-ISOLATED; all ZIPs decoded and files opened; real reconstruct export session_summary.json confirmed source=nhf_upload and label."),
     ("Errors and warnings","System Python 3.14 dev attempt failed /api/defaults with ModuleNotFoundError h5py (environment prerequisite, not packaged app); existing project venv resolved. Harness assertion about top-level upload source corrected to read exported session_summary.json. Application handled 7 invalid inputs with HTTP 400 + 5 unknown route 404; no app exceptions in final run.","Harness initially expected exact PATH but packaged exe prepends its own bundled _internal\\pywin32_system32 (valid runtime behavior); assertion corrected. Reconstruct upload response puts source label in exported session_summary.json, not top-level; corrected. Final 33/33 PASS, no app errors."),
     ("Final execution status","VERIFIED — PASS 31/31 checks; real computer-control GUI click ran SIMULATE nominal (Completed in 8.4 s), desktop screenshot; 10 browser screenshots and exports inspected; clean POST /api/shutdown closed port 8781.","VERIFIED — PASS 33/33 checks; 10 browser screenshots; clean POST /api/shutdown closed port 8782 and process exited. Clean physical/virtual Windows machine NOT tested.")]
    with (ROOT/"TRIAD-ENVIRONMENT-COMPARISON.csv").open("w",newline="",encoding="utf-8-sig") as f: csv.writer(f).writerows(tri)
    # Markdown reports
    def csv_md(rows): return "\n".join(["| "+" | ".join(r)+" |" for r in rows])
    metrix=f"""# METRIX Workbench — Actual Execution and Environment Comparison Report

**Version:** Workbench 1.0.0, scientific engine `metrix-reliable-sem v0.1.0 · frozen METRIX v1 (policy METRIX_adaptive, otsu, T=0.70)`; portable release SHA-256 `4b12373faf3ede7d8490293e70d917acd67122fbcb1821a3a4bcbb2efc1a2311` (123,429,659 bytes).
**Test window:** 17 Dec 2026 23:54 ICT to 18 Dec 2026 00:52 ICT. **Report compiled:** {TODAY}.
**Overall status:** **VERIFIED — PASS** Environment A 12/12 checks, Environment B 14/14 checks. No critical application defect found; no scientific discrepancy.

## 1. Scope and test conditions
METRIX was executed as a real interactive local application, not as a static report. Both environments loaded the authorized Standard Starter processed data (3 specimens × 4 ROIs = 12 ROIs, 48 registered views), fit/verified the three specimen-held-out frozen v1 fold models, replayed sequential decisions, computed benchmark metrics, exposed retrospective evaluation only after final decisions, and exported real state JSON/ZIP with SEM images, masks and overlays.
- **Environment A (development):** existing Windows machine with system Python 3.14.4; command `C:\\Python314\\python.exe G:\\michack3-wb\\workbench\\serve.py --host 127.0.0.1 --port 8771 --data-dir G:\\michack3-work\\data\\processed --results-dir G:\\michack3-wb\\results --refit`. It uses development repo source, system-installed Python packages and frozen results; no permanent environment variables were modified.
- **Environment B (isolated runtime):** the verified portable ZIP was freshly extracted with Python zipfile to `G:\\michack-portable-overnight\\METRIX ENV B Isolated\\fresh` (path contains spaces; 3,225 archive entries; 271.1 MB extracted). Launched `...\\fresh\\METRIX\\METRIX.exe --no-browser --port 8772` from an isolated process environment with `PATH=C:\\Windows\\System32;C:\\Windows`, `TEMP/TMP/LOCALAPPDATA/APPDATA` redirected inside the test output folder, fresh `METRIX_CACHE_DIR`, and `PYTHONPATH`, `PYTHONHOME`, `NODE_PATH`, `VIRTUAL_ENV` absent. HTTP/HTTPS/ALL_PROXY were set to dead loopback `127.0.0.1:9` with `NO_PROXY=127.0.0.1,localhost`. No Node.js is required or invoked. The dev toolchain was not on PATH; no software was uninstalled, moved or disabled.
- **Important distinction:** Environment B is a restricted-PATH, bundled-runtime isolation test on the same Windows computer, not a separate clean physical/virtual machine. A clean-machine label is NOT claimed. The executable remains unsigned; SmartScreen may warn interactive downloaders.

## 2. Actual commands and reproducible harness
```powershell
# Environment A
C:\\Python314\\python.exe G:\\michack3-wb\\workbench\\serve.py --host 127.0.0.1 --port 8771 --data-dir G:\\michack3-work\\data\\processed --results-dir G:\\michack3-wb\\results --refit

# Environment B (fresh extraction already performed)
G:\\michack-portable-overnight\\METRIX ENV B Isolated\\fresh\\METRIX\\METRIX.exe --no-browser --port 8772

# Harness (restricted env created internally for isolated mode)
C:\\Python314\\python.exe -X utf8 scripts\\metrix_exec_harness.py --mode dev --port 8771 --out-dir <out> --refit
C:\\Python314\\python.exe -X utf8 scripts\\metrix_exec_harness.py --mode isolated --port 8772 --out-dir <out> --extracted "<fresh extracted METRIX folder>"
# GUI capture
node scripts\\gui_capture.mjs http://127.0.0.1:8771 <screenshots>\\METRIX-ENV-A metrix
```
The harness source is in `scripts\\metrix_exec_harness.py`; per-environment raw JSON reports are in each `...-ENV-*` folder and copied into `WORKBENCH-TEST-LOGS\\`; stdout logs are `WORKBENCH-TEST-LOGS\\metrix-envA-harness-final.log` and `metrix-envB-harness-final.log` (plus earlier cold-run logs). Chrome headless captures used real rendered UI at 1920×1080; computer-control OS clicks were performed through OpenCode computer-use tools as documented below.

## 3. Verification results (actual)
| Check | Environment A | Environment B |
|---|---|---|
| Application launch & health (`/api/health`: status ok, engine_ready true) | PASS, cold 22.62 s first run / 39.637 s confirmation rerun | PASS, cold 47.495 s fresh cache; warm-cache rerun 12.633 s |
| Dataset & frozen meta (12 ROIs, METRIX_adaptive, T=0.70) | PASS, engine label verified | PASS; data_dir/results_dir inside extracted folder |
| Benchmark numerical consistency + source CSV export | PASS, 0 mismatches; CSV 5,367 bytes SHA-256 `a670f4e4…ff5ce` | PASS, 0 mismatches; identical CSV SHA-256 |
| Stepwise replay all 12 ROIs vs frozen `rows.csv` | PASS 12/12 (2.429 s first / 2.618 s rerun) | PASS 12/12 (1.775 s) |
| Nital sequential REQUEST→ABSTAIN after bse_low,se_low,bse_high | PASS; cost proxy 11,114,905.6; reason `abstain_high_se_mask_disagree` | PASS; identical decision, requested views, reason and cost |
| Evaluation isolation | PASS: HTTP 409 before final decision; HTTP 200 consistent after final decision | PASS: same |
| Acquired images/mask/overlay & unacquired `se_high` guard | PASS: PNGs 200; overlay 200; `se_high` HTTP 403 | PASS: same |
| Observation JSON export (no evaluation leak) | PASS, 25,061 bytes, `evaluation_included=false` | PASS, 25,397 bytes, same |
| Evaluation JSON opt-in | PASS, 36,432 bytes, `evaluation_included=true` | PASS, 36,768 bytes, same |
| Observation ZIP export with real assets | PASS, 12 files incl. manifest.json, trace.csv, roi_summary.csv, observation/mask/overlay PNGs; extracted and opened | PASS, 12 files; extracted and opened |
| Restricted env/bundled runtime verification | n/a development environment | PASS via live runtime-evidence.json: child PID 3476 `...\\fresh\\METRIX\\runtime\\python.exe`, parent 23416 `...\\fresh\\METRIX\\METRIX.exe`; env PATH minimal, Python/Node/VIRTUAL_ENV vars absent |
| Clean shutdown | PASS: server terminated, port 8771 closed | PASS: launcher terminated, Job Object killed child, port 8772 closed |
| **Final** | **PASS 12/12 — VERIFIED** | **PASS 14/14 — VERIFIED** |

### Canonical numerical outputs (identical both environments)
Accepted coverage 11/12 = 0.9166666666666666; accepted macro MAE 8.200461334652372 pp; pooled accepted MAE 8.657853711735118 pp; all-region macro MAE 11.315175890922546 pp; accepted macro IoU 0.5209020509828342; total cost proxy 20,552,089.6; wrong-stop fraction of all 0.5833333333333334; wrong-stop fraction of accepted macro 0.611111111111111. The 12 replay rows matched frozen action, reason, requested views and cumulative cost with tolerance 1e-9. These remain retrospective/post-hoc values because the outer test was exposed before freeze.

## 4. Real GUI interaction and screenshot evidence
- **METRIX Environment A (visible Chrome window, OpenCode computer-control SendInput):** after scrolling the live app, a real cursor click on **Start replay** changed URL/state from `ready` to `replay=0`, state `awaiting_se_low`, BSE-low acquired, cost 314,572.8. A foreground click on **Step: acquire SE-low + Stage-1 gate** changed to `replay=1`, state `awaiting_bse_high`, decision **REQUEST**, cost 629,145.6. A final click on **Step: acquire BSE-high + Stage-2 gate** produced final **ABSTAIN**, state `decided`, cost proxy **11,114,905.6**. Desktop evidence: `WORKBENCH-TEST-SCREENSHOTS\\METRIX-ENV-A\\computer_use_gui_step1_awaiting_se_low.png`, `...step2_request_bse_high.png`, `...step3_final_abstain.png`.
- **Programmatic real-browser GUI runs (headless Chrome CDP at 1920×1080):** both A and B folders contain 12 PNGs covering launch ready, Step 1/2/3, evaluation on after final decision, Benchmark top and scrolled charts, Dataset & ROIs, Methods & disclosures, accepted AsCast_Detail_Vilella overview, zoom-in interaction, zoom reset and Next-ROI interaction, plus `gui-capture-log.json`. Contact sheets `contact-sheet-1.jpg` / `contact-sheet-2.jpg` were visually inspected: UI rendered correctly with real SEM images/overlays; no blank/broken panels, no clipping observed in tested views.
- **Evaluation timing:** the screenshot sequence confirms evaluation data appears only after final decision; API independently returns 409 before and 200 after with consistency check true.

## 5. Environment comparison
{csv_md(met)}

## 6. Issues, corrections and limitations
- Two harness-only bugs were found and corrected before final runs: `http()` returned four values while one line unpacked three; psutil process sampling inside the harness returned empty. The first was fixed; the second was corrected by an independent live `process_iter` follow-up saved in `METRIX-ENV-B-ISOLATED\\runtime-evidence.json` for the same PIDs. These are test-harness instrumentation issues, not application defects.
- **Resource limitation:** CPU/RAM for Environment A and cold-start RSS for Environment B were not captured reliably because of the sampling gap. Environment B post-workflow RSS (18.0 MB) and peak working set (355.9 MB) are recorded from the live follow-up; they are RSS/working-set memory, not a formal peak-memory benchmark. Only one cold + one warm launch per environment were measured; directive's optional three-run median was not performed because complete functional verification was prioritized. Timings vary with machine load (Env A cold 22.62 vs 39.637 s; both passed).
- No clean physical/virtual Windows machine was available/tested; Windows Sandbox was not enabled because that requires system changes/restart and was prohibited. Restricted-PATH Environment B is the strongest isolation actually performed.
- The app is unsigned; SmartScreen warning was not encountered in CLI/headless launches and is disclosed for interactive use.
- No frozen scientific code, benchmark values or validated outputs were modified. No new UI polish was applied; the tested release is the previously validated v1.0 portable ZIP. Any post-overnight UI polish would require a new package and fresh extracted-ZIP acceptance test.

## 7. Evidence inventory
- Raw execution reports: `METRIX-ENV-A-DEV\\execution-report.json`, `METRIX-ENV-A-DEV\\execution-report-firstrun-22.6s.json`, `METRIX-ENV-B-ISOLATED\\execution-report.json`, `...\\runtime-evidence.json`, `...\\execution-report-warmcache-rerun.json`.
- Logs: `WORKBENCH-TEST-LOGS\\metrix-envA-*.log`, `metrix-envB-*.log`, `metrix-dom-inspect.json`, copied raw JSON reports.
- Exports: `WORKBENCH-EXPORTED-RESULTS\\METRIX-ENV-A-DEV` and `METRIX-ENV-B-ISOLATED` (JSON, ZIP, extracted real PNGs/CSV/HTML).
- Screenshots: `WORKBENCH-TEST-SCREENSHOTS\\METRIX-ENV-A` (12 browser + 3 desktop) and `METRIX-ENV-B` (12 browser + 2 contact sheets).
"""
    (ROOT/"METRIX-WORKBENCH-EXECUTION-REPORT.md").write_text(metrix,encoding="utf-8"); md_to_pdf(ROOT/"METRIX-WORKBENCH-EXECUTION-REPORT.md",ROOT/"METRIX-WORKBENCH-EXECUTION-REPORT.pdf","METRIX Workbench — Actual Execution and Environment Comparison Report")
    triad=f"""# AFM TRIAD Workbench — Actual Execution and Environment Comparison Report

**Version:** AFM TRIAD v1.0.0 integrated offline workbench (Challenge 2.10 SIMULATE, 1.12 ASSESS, 1.14 RECONSTRUCT); portable ZIP 94,586,324 bytes, 204.1 MB extracted.
**Test window:** 18 Dec 2026 00:07–00:44 ICT. **Report compiled:** {TODAY}.
**Overall status:** **VERIFIED — PASS** Environment A 31/31 checks, Environment B 33/33 checks. No application defect or numerical discrepancy found in tested modules.

## 1. Scope and test conditions
Each implemented module was executed through the real local application with actual inputs and its generated exports were opened. TRIAD's packaged demo inputs for SIMULATE/ASSESS/RECONSTRUCT are explicitly labelled by the app as synthetic software demonstration inputs, not experimental evidence. To go beyond demos, both environments also uploaded authorized real Nanosurf NHF files from the existing AFM challenge datasets for ASSESS (Challenge 1.12) and RECONSTRUCT (Challenge 1.14). Raw experimental NHF data stay local and are not redistributed in the portable package.
- **Environment A (development):** existing AFM project virtual environment `G:\\michack-afm\\.venv\\Scripts\\python.exe` (Python 3.11.9; h5py 3.16.0, numpy 2.4.6, matplotlib 3.11.2), command `...\\python.exe G:\\michack-afm\\afm-triad\\launcher.py --no-browser --port 8781 --ready-file <out>\\ready.json`. An initial try with system Python 3.14 failed `/api/defaults` with `ModuleNotFoundError: h5py` because the real NHF reader needs h5py; the project venv is the correct existing development runtime and was used for all reported checks. No permanent environment changes were made.
- **Environment B (isolated packaged runtime):** fresh extraction of `G:\\michack-afm\\deliverables\\AFM-TRIAD\\Portable-Release\\AFM-TRIAD-Windows-x64-Portable.zip` to `G:\\michack-portable-overnight\\TRIAD ENV B Isolated\\fresh` (path with spaces). Launched `...\\fresh\\AFM-TRIAD.exe --no-browser --port 8782 --ready-file <out>\\ready.json` with restricted process environment: PATH=`C:\\Windows\\System32;C:\\Windows` initially, TEMP/TMP/LOCALAPPDATA/APPDATA redirected to test dirs, PYTHONPATH/PYTHONHOME/NODE_PATH/VIRTUAL_ENV absent, dead loopback external proxies with NO_PROXY loopback. The packaged executable prepended its own bundled `_internal\\pywin32_system32` to child PATH; verified PATH contained only that bundle directory plus Windows system directories, with no system Python or Node.js. This is restricted-PATH isolated-runtime testing on the same Windows computer, NOT clean physical/virtual machine verification.

## 2. Actual commands and harness
```powershell
# Environment A (existing AFM project venv)
G:\\michack-afm\\.venv\\Scripts\\python.exe G:\\michack-afm\\afm-triad\\launcher.py --no-browser --port 8781 --ready-file <out>\\ready.json
# Environment B (fresh extraction already performed)
G:\\michack-portable-overnight\\TRIAD ENV B Isolated\\fresh\\AFM-TRIAD.exe --no-browser --port 8782 --ready-file <out>\\ready.json
# Harness (restricted env created internally for isolated mode)
C:\\Python314\\python.exe -X utf8 scripts\\triad_exec_harness.py --mode dev --port 8781 --out-dir <out>
C:\\Python314\\python.exe -X utf8 scripts\\triad_exec_harness.py --mode isolated --port 8782 --out-dir <out> --extracted "<fresh extracted TRIAD folder>"
# Real GUI capture
node scripts\\gui_capture.mjs http://127.0.0.1:8781 <screenshots>\\TRIAD-ENV-A triad
```
Harness source: `scripts\\triad_exec_harness.py`; raw execution reports in `TRIAD-ENV-A-DEV\\execution-report.json`, `TRIAD-ENV-B-ISOLATED\\execution-report.json` and copied to `WORKBENCH-TEST-LOGS\\`; stdout logs `triad-envA-harness.log`, `triad-envB-harness.log`, plus GUI capture logs.

## 3. Scientific module execution results (actual)
### Module 01 — SIMULATE (Challenge 2.10, thermal drift digital twin; synthetic by design)
- Nominal programme ran and matched standalone frozen values in both environments: peak |dx| = **0.2140126159237477 µm**, Δz during hold = **56.812440015938904 nm**, peak |dz| = **166.991937647326 nm** (tolerances 1e-6 / 1e-4 relative; exact displayed).
- Held-out programme ran: peak |dx| = 0.2695270111449765 µm (recorded), comparison with nominal generated. Custom programme (heating 6 °C/min, hold 37 °C 300 s, cooling 3 °C/min) ran and changed output: peak |dx| = 0.21683198057749878 µm vs nominal 0.2140126159237477 µm.
- Four rendered figures present (thermal, displacement, maps, comparison) as base64 PNG; export ZIP contains `simulation_timeseries.csv`, `virtual_sensors.csv`, `comparison_programme_timeseries.csv`, `summary.json`, `scientific_report.html`, opened successfully.
- Scientific status note: SIMULATE is an illustrative assumed-parameter digital twin, not calibrated to a real AFM instrument; synthetic inputs are not claimed as experimental evidence.

### Module 02 — ASSESS (Challenge 1.12, AFM image quality)
- Synthetic demo clean score **79.94** (standalone expected 79.9360 ±0.01) with four subscores detail/noise/line/consistency and ≥8 indicators; export ZIP has `assessment_summary.json`, `scientific_report.html`, `quality_indicators.csv`.
- Corrupted demos all ran with expected degradation: spikes **33.74**, noise **20.26**, row_offsets **30.0**, blur **97.68** (blur "high score" reflects smoothness consistency; warnings/limitations shown by app). Clean score > spikes as required.
- **Real authorized NHF upload** `G:\\michack-afm\\datasets\\1.12\\Albert_A_1.nhf` (22,562,562 bytes, SHA-256 `4ca05be5cc79633c9a4a698924a2e51fb257dc6e257f2e241f5017a886d43da4`) ran in both environments: HTTP 200 ok=true, status "User-supplied NHF file", score **69.47**, subscores detail **74.99**, noise **71.54**, line **66.7**, consistency **61.53**, warnings none. Runtime 4.85 s dev / 3.43 s isolated. Export included `nhf_metadata.json` + `quality_indicators.csv` + report/summary, opened. App notes this is an interactive quality assessment, not a verified tip-degradation detector and has no verified real quality labels.

### Module 03 — RECONSTRUCT (Challenge 1.14, force-curve reconstruction)
- Demo default (curve 0, uniform 10%, PCA) matched standalone: RMSE **0.0542 nN**, MAE 0.0396 nN, nRMSE 1.196%, peak |err| **0.0277 nN**, adhesion error **0.0245 nN** (tolerances 0.002 nN RMSE / 0.002 nN peak). Export ZIP contains `reconstructed_curve.csv`, `all_methods_comparison.csv`, `data_size_estimate.csv`, `session_summary.json`, `scientific_report.html`.
- Alternative settings (5%, importance mask, PCHIP, curve 5) ran: 4 comparison rows, 5 data-size rows. All four methods on demo curve 3: PCA RMSE 0.0325 nN, PCHIP 0.1279, cubic 0.1210, linear 0.1818; each HTTP 200 ok.
- **Real authorized NHF upload** `G:\\michack-afm\\datasets\\1.14\\2026-10-13_11-47-28_WMNMA_WM0.8PTD_SBS-PS_SP0.06.nhf` (54,900,974 bytes, SHA-256 `7fd846716d13f571987a06c2df173382e3ebb11a2b38ab17c1ded9a4f5d38aa9`), fraction 10% uniform PCA curve 0: HTTP 200 ok=true; exported `session_summary.json` confirms source=**nhf_upload**, label "Uploaded NHF: ... — Forward scan, 166 samples, 16 training chunks (2048 training curves)", status User-supplied NHF file; selected curve RMSE **0.0873 nN**, MAE 0.0615 nN, nRMSE 1.795%, peak error **0.0387 nN**, adhesion error **0.1987 nN**, pooled RMSE 0.07783 nN, selected PCA rank 4. Runtime 8.13 s dev / 3.70 s isolated. Export ZIP 5 files opened. This is offline interactive subsampling; no instrument speed-up is claimed.

### Cross-module robustness and validation
- All 7 invalid-input cases returned HTTP 400 with `ok=false` and clear error: bogus programme, invalid custom hold temperature, non-NHF text file, fake NHF upload, invalid fraction 0.33, out-of-range curve index 9999, bad .tif for reconstruct. Unknown route returned 404. No unhandled app exception in final runs.
- UI static audit: no external CDN/resource URLs in served index/CSS/JS; only local assets served (status 200 with sizes verified).
- API defaults returned fraction options [0.5,0.25,0.1,0.05] and 48 demo test curves in both environments.

## 4. Real GUI interaction and screenshot evidence
- **Computer-control GUI:** visible Chrome launched against dev server; after foreground reload, OpenCode computer-use performed a SendInput click on the actual **Run thermal twin** button. UI reported completed in 8.4 s; real thermal plot and numeric cards appeared. Desktop evidence: `WORKBENCH-TEST-SCREENSHOTS\\TRIAD-ENV-A\\computer_use_gui_simulate_run.png`.
- **Browser UI runs (headless Chrome CDP, 1920×1080):** for each environment 10 PNGs capture initial SIMULATE form, completed thermal simulation, scrolled results, ASSESS form, completed score results, scrolled quality results/maps, RECONSTRUCT form, completed reconstruction plots, scrolled method comparison, About & limitations. `gui-capture-log.json` records UI status text: SIMULATE completed 10.86 s (CDP run), ASSESS score 79.9 no warning flags, RECONSTRUCT RMSE 0.054 nN / peak 0.028 nN / adhesion 0.025 nN. Contact sheets visually inspected; all three modules render real scientific plots/numbers with labels; no broken panels observed. TRIAD retains its own existing visual identity; this directive did not request a redesign.

## 5. Environment comparison
{csv_md(tri)}

## 6. Issues, corrections and limitations
- **Development runtime prerequisite:** system Python 3.14 lacked h5py, so `/api/defaults` lazy warm-up raised ModuleNotFoundError inside real NHF reader; this was an environment dependency gap, not packaged application failure. The existing AFM project venv Python 3.11.9 had h5py and passed every module including real uploads. Packaged Environment B had all dependencies bundled.
- **Harness corrections (not application defects):** dev condition for uploaded reconstruct source looked for top-level key; actual response places source/label under exported `session_summary.json` (authoritative and verified). Isolated PATH assumption was too strict: packaged exe prepends its own `_internal\\pywin32_system32`, still restricted to bundle + Windows dirs. Both assertions corrected based on actual exported/process evidence; final 31/31 and 33/33 PASS.
- **Synthetic versus experimental:** SIMULATE and packaged demo inputs are synthetic/illustrative; real challenge NHF uploads were additionally tested for ASSESS and RECONSTRUCT. ASSESS has no verified real quality labels and is not a validated tip-degradation detector; RECONSTRUCT interactive upload mode trains a small subset and is demonstration output, not a full-study evaluation. These limitations are stated by the app itself.
- **Clean-machine limitation:** both environments ran on the same Windows computer. Environment B restriction is real at process/PATH/env level, but it is not a clean OS image. No clean physical/virtual Windows machine was tested.
- Only one full run per environment (plus computer-use GUI click) was performed; optional three sequential runs/median were not performed because complete functional testing was prioritized. CPU/RAM are cumulative process-tree working-set/RSS observations, not formal profiler peaks.

## 7. Evidence inventory
- Raw reports: `TRIAD-ENV-A-DEV\\execution-report.json`, `TRIAD-ENV-B-ISOLATED\\execution-report.json`, copied to logs.
- Logs: `WORKBENCH-TEST-LOGS\\triad-envA-harness.log`, `triad-envB-harness.log`, `triad-envA-gui.log`, `triad-envB-gui.log`.
- Exports: `WORKBENCH-EXPORTED-RESULTS\\TRIAD-ENV-A-DEV` and `TRIAD-ENV-B-ISOLATED` with simulation/assess/reconstruct ZIP extracts, CSVs, JSON summaries, HTML reports and PNG figures.
- Screenshots: `WORKBENCH-TEST-SCREENSHOTS\\TRIAD-ENV-A` (10 browser + 1 desktop + contact sheets) and `TRIAD-ENV-B` (10 browser + contact sheets).
"""
    (ROOT/"TRIAD-WORKBENCH-EXECUTION-REPORT.md").write_text(triad,encoding="utf-8"); md_to_pdf(ROOT/"TRIAD-WORKBENCH-EXECUTION-REPORT.md",ROOT/"TRIAD-WORKBENCH-EXECUTION-REPORT.pdf","AFM TRIAD Workbench — Actual Execution and Environment Comparison Report")
    print("reports built")
if __name__=="__main__": main()

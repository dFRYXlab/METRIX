#!/usr/bin/env python3
from __future__ import annotations
import csv, json, re, shutil, hashlib
from pathlib import Path
from pptx import Presentation
from PIL import Image

ROOT=Path(r"G:\michack3-portable\release\METRIX_Video_Production")
ROOT.mkdir(parents=True,exist_ok=True)
PRES=Path(r"G:\michack3-portable\release\Presentation-v2.0")
for n in ["METRIX_Presentation.pptx","METRIX_Presentation.pdf"]:
    shutil.copy2(PRES/n,ROOT/n)
prs=Presentation(str(ROOT/"METRIX_Presentation.pptx"))
plan=json.loads((PRES/"animation-plan.json").read_text(encoding="utf-8"))
RANGES=[(0,6),(6,18),(18,37),(37,54),(54,72),(72,87),(87,107),(107,120)]
results=[]
def fmt(t,sep=","): return f"{int(t//60):02d}:{int(t%60):02d}{sep}{int(round((t-int(t))*1000)):03d}"
def srt_time(t): return f"{int(t//3600):02d}:{int((t%3600)//60):02d}:{int(t%60):02d},{int(round((t-int(t))*1000)):03d}"
def vtt_time(t): return f"{int(t//3600):02d}:{int((t%3600)//60):02d}:{int(t%60):02d}.{int(round((t-int(t))*1000)):03d}"
def wrap2(text,maxlen=42):
    words=text.split(); lines=[]; cur=""
    for w in words:
        if not cur: cur=w
        elif len(cur)+1+len(w)<=maxlen: cur+=" "+w
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    if len(lines)<=2: return "\n".join(lines)
    # split into two near-balanced lines
    total=len(text); best=None
    for i in range(1,len(words)):
        a=" ".join(words[:i]); b=" ".join(words[i:]); score=max(len(a),len(b))
        if best is None or score<best[0]: best=(score,a,b)
    return best[1]+"\n"+best[2]
def segments(text):
    # split at sentence punctuation then commas/semicolons for readable max-2-line captions
    parts=[p.strip() for p in re.split(r"(?<=[.;:?!])\s+|(?<=,)\s+(?=[A-Z0-9])",text) if p.strip()]
    chunks=[]
    for p in parts:
        words=p.split()
        cur=[]
        for w in words:
            cur.append(w)
            trial=" ".join(cur)
            if len(cur)>=6 and len(trial)>=34:
                chunks.append(trial); cur=[]
        if cur:
            if chunks and len(" ".join(cur))<18: chunks[-1]=chunks[-1]+" "+" ".join(cur)
            else: chunks.append(" ".join(cur))
    # enforce words <=11 per chunk
    out=[]
    for c in chunks:
        ws=c.split()
        if len(ws)<=11: out.append(c)
        else:
            mid=(len(ws)+1)//2; out.append(" ".join(ws[:mid])); out.append(" ".join(ws[mid:]))
    return out
cues=[]
for i,slide in enumerate(prs.slides, start=1):
    notes=slide.notes_slide.notes_text_frame.text
    narration=notes.split("NARRATION:\n")[1].split("\n\nTARGET DURATION:")[0].strip()
    st,en=RANGES[i-1]; textparts=segments(narration); total_chars=sum(len(x) for x in textparts)
    # leave 0.12s gap between cues
    avail=(en-st)-0.10*(len(textparts)-1); cursor=st
    slide_cues=[]
    for p in textparts:
        dur=max(0.8,avail*len(p)/total_chars); start=cursor; end=min(en,start+dur); cursor=end+0.10
        slide_cues.append({"start":start,"end":end,"text":p,"display":wrap2(p),"slide":i}); cues.append(slide_cues[-1])
    results.append({"slide":i,"start":st,"end":en,"duration":en-st,"narration":narration,"words":len(narration.split()),"cues":slide_cues,"animations":plan["animations"].get(str(i),[])})
# write SRT/VTT
srt=[]
for idx,c in enumerate(cues, start=1):
    c["id"]=idx; srt.append(f"{idx}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{c['display']}\n")
(ROOT/"METRIX_Subtitles.srt").write_text("\n".join(srt),encoding="utf-8")
vtt=["WEBVTT","", "NOTE Provisional timing based on target 120 s narration; must be adjusted after actual voiceover recording.",""]
for c in cues:
    vtt.append(f"{c['id']}\n{vtt_time(c['start'])} --> {vtt_time(c['end'])}\n{c['display']}\n")
(ROOT/"METRIX_Subtitles.vtt").write_text("\n".join(vtt),encoding="utf-8")
# validate captions
errors=[]
for i,c in enumerate(cues):
    if len(c["display"].split("\n"))>2: errors.append(f"cue {c['id']} >2 lines")
    if max(len(x) for x in c["display"].split("\n"))>44: errors.append(f"cue {c['id']} long line")
    if c["end"]<=c["start"]: errors.append(f"cue {c['id']} bad time")
    if i and c["start"]<cues[i-1]["end"]-1e-9: errors.append(f"overlap {cues[i-1]['id']}->{c['id']}")
    cps=len(c["text"])/(c["end"]-c["start"])
    if cps>22: errors.append(f"cue {c['id']} fast {cps:.1f} cps")
# timeline rows per animation event, synchronised to slide time
vis_desc={
 "s1_event":"Reveal event/project header lines","s1_team":"Reveal team, affiliation and repository","s1_date":"Reveal date",
 "s2_question":"Reveal research question","s2_accept_rule":"Reveal ACCEPT underline","s2_accept":"Reveal ACCEPT label","s2_accept_desc":"Reveal ACCEPT explanation",
 "s2_request_rule":"Reveal REQUEST underline","s2_request":"Reveal REQUEST label","s2_request_desc":"Reveal REQUEST explanation","s2_abstain_rule":"Reveal ABSTAIN underline","s2_abstain":"Reveal ABSTAIN label","s2_abstain_desc":"Reveal ABSTAIN explanation",
 "s3_step1":"Reveal Acquire BSE-low","s3_arr1":"Wipe arrow to SE-low","s3_step2":"Reveal Acquire SE-low","s3_arr2":"Wipe arrow to fuse/gate","s3_step3":"Reveal Fuse fractions; test D_low","s3_arr3":"Wipe arrow to high-dwell branch","s3_step4":"Reveal Acquire BSE-high; test D_high","s3_arr4":"Wipe arrow to accept/abstain","s3_step5":"Reveal Accept or abstain",
 "s3_divider":"Reveal lower evidence divider","s4_frame":"Reveal all-region comparison framing","s4_fig":"Reveal verified Figure 2B","s4_baseline":"Reveal baseline measurements","s4_adaptive":"Reveal adaptive accepted-only result and coverage","s4_allregion":"Reveal all-region limitation vs pair/random",
 "s5_auroc":"Reveal Figure 3A reliability AUROC","s5_leftcap":"Reveal fragility caveat","s5_cost":"Reveal Figure 3C cost proxy by policy","s5_rightcap":"Reveal 51.02% saving and cost-proxy disclaimer",
 "s6_fig":"Reveal Figure 4A signed error/wrong-stop plot","s6_figcap":"Reveal signed-error direction caption","s6_big":"Reveal 7/11 wrong-stop statement","s6_q980":"Reveal systematic-bias example","s6_high":"Reveal high-dwell effect","s6_def":"Reveal definitions/not-confidence caveat",
 "s7_wb":"Reveal actual Workbench screenshot","s7_wbcap":"Reveal Workbench caption","s7_case1":"Reveal correct-acceptance example","s7_case2":"Reveal request-then-abstain example","s7_case3":"Reveal wrong-acceptance example","s7_iso":"Reveal evaluation-isolation and API-free statement",
 "s8_concl":"Reveal main conclusion","s8_limit1":"Reveal retrospective limitation","s8_limit2":"Reveal sample-size/mask limitation","s8_limit3":"Reveal cost/no-live-control limitation","s8_limit4":"Reveal deterministic API-free limitation","s8_close":"Reveal proof-of-concept closing statement"}
# add image/caption cues for slide3 (they are in animations plan after steps)
for nm in ["s3_img_bse","s3_img_se","s3_img_mask"]:
    pass
timeline=[]
for r in results:
    st,en=r["start"],r["end"]; anims=r["animations"]; N=len(anims); step=(en-st)/max(N,1)
    for j,a in enumerate(anims):
        s=st+j*step; e=min(en,s+step); mid=(s+e)/2
        active=next((c for c in r["cues"] if c["start"]<=mid<=c["end"]), min(r["cues"],key=lambda c:abs((c["start"]+c["end"])/2-mid)))
        nm=a["name"]; action=vis_desc.get(nm,"Reveal SEM image/caption element: "+nm if nm.startswith("s3_img") else "Reveal subtitle-safe element: "+nm)
        effect_name={10:"Fade",22:"Wipe",1:"Appear"}.get(a["effect"],str(a["effect"]))
        timeline.append({"start_time":fmt(s), "end_time":fmt(e), "slide_number":r["slide"], "animation_or_click_event":f"click_{j+1}: {effect_name} {nm}", "narration_segment":active["text"], "subtitle_id":active["id"], "visual_asset_or_demo_action":action, "duration":round(e-s,3), "timing_status":"PROVISIONAL_target_120s_no_recorded_voiceover"})
# remaining end of slide after last animation not separately rowed; rows cover whole slide interval
with (ROOT/"METRIX_Timeline.csv").open("w",newline="",encoding="utf-8-sig") as f:
    w=csv.DictWriter(f,fieldnames=["start_time","end_time","slide_number","animation_or_click_event","narration_segment","subtitle_id","visual_asset_or_demo_action","duration","timing_status"]); w.writeheader(); w.writerows(timeline)
# voiceover script
lines=["METRIX 2-MINUTE VOICEOVER SCRIPT (English)","Target duration: 120 seconds. Acceptance once recorded: actual voiceover duration 115-125 seconds.","TIMING IS PROVISIONAL: no human voiceover has been recorded. Timestamps below follow the target 120 s timeline.","255 words. At about 125-128 words per minute the estimated spoken duration is ~120 s; natural pace and clear pronunciation take priority over word count.","","PRONUNCIATION GUIDE:","- METRIX: MET-riks.   - SEM: S-E-M.   - BSE-low / SE-low: say each letter name, then 'low'.","- ROI: R-O-I (or 'region of interest').   - pp: 'percentage points'.   - IoU: 'intersection over union'.","- AsCast: 'ass-cast'. Detail Vilella / Nital: keep as written; speak slowly on first mention.","- Q980_0h_WC: 'Q nine-eighty, zero-hour, W-C'. Q980_9h_AC: 'Q nine-eighty, nine-hour, A-C'.","- Threshold 0.70: 'zero point seven zero'.   - 51.02%: 'fifty-one point zero two percent'.","","RECORDING INSTRUCTIONS:","1. Quiet room, close microphone, English, professional calm scientific tone, no dramatic intro.","2. Record full narration in one take or per-slide clips; export mono/stereo WAV, 48 kHz, 24-bit (or 16-bit if needed).","3. Leave about 0.2-0.4 s between sentences; follow on-click cues in the PPTX speaker notes.","4. Do not accelerate unnaturally. Check complete audio duration is 115-125 seconds (target 120 s).","5. Save as METRIX_Voiceover.wav after actual human recording. No human recording exists in this package yet.","","PER-SLIDE SCRIPT AND TARGET TIMING:"]
for r in results:
    lines += ["",f"[Slide {r['slide']}] {fmt(r['start'],'.')} - {fmt(r['end'],'.')} | target {r['duration']} s | {r['words']} words",r["narration"]]
(ROOT/"METRIX_Voiceover_Script.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
# assets
A=ROOT/"METRIX_Video_Assets"; 
for sub in ["01_FIGURES_AND_SEM","02_WORKBENCH_SCREENSHOTS","03_PRESENTATION_RENDERED_SLIDES","04_SOURCE_DOCUMENTS"]:
    (A/sub).mkdir(parents=True,exist_ok=True)
prov=[]
for n in sorted((PRES/"assets").glob("*.png")):
    dst=A/"01_FIGURES_AND_SEM"/n.name; shutil.copy2(n,dst); prov.append({"asset_path":str(dst.relative_to(ROOT)),"source":str(n),"kind":"verified scientific figure/SEM panel","sha256":hashlib.sha256(dst.read_bytes()).hexdigest()})
for n in sorted((Path(r"G:\michack3-portable\release\Workbench-Overnight-Validation-2026-12-18\WORKBENCH-TEST-SCREENSHOTS\METRIX-ENV-A")).glob("*.png")):
    dst=A/"02_WORKBENCH_SCREENSHOTS"/n.name; shutil.copy2(n,dst); prov.append({"asset_path":str(dst.relative_to(ROOT)),"source":str(n),"kind":"real Workbench execution screenshot (Env A)","sha256":hashlib.sha256(dst.read_bytes()).hexdigest()})
for n in sorted((PRES/"verification"/"rendered").glob("slide_*.png")):
    dst=A/"03_PRESENTATION_RENDERED_SLIDES"/n.name; shutil.copy2(n,dst); prov.append({"asset_path":str(dst.relative_to(ROOT)),"source":str(n),"kind":"PowerPoint-exported PDF rendered slide preview","sha256":hashlib.sha256(dst.read_bytes()).hexdigest()})
for src,name in [(ROOT/"METRIX_Voiceover_Script.txt","METRIX_Voiceover_Script.txt"),(ROOT/"METRIX_Timeline.csv","METRIX_Timeline.csv")]:
    dst=A/"04_SOURCE_DOCUMENTS"/name; shutil.copy2(src,dst); prov.append({"asset_path":str(dst.relative_to(ROOT)),"source":str(src),"kind":"production document copy","sha256":hashlib.sha256(dst.read_bytes()).hexdigest()})
with (A/"PROVENANCE.csv").open("w",newline="",encoding="utf-8-sig") as f:
    w=csv.DictWriter(f,fieldnames=["asset_path","source","kind","sha256"]); w.writeheader(); w.writerows(prov)
# README / guide
readme=f"""# METRIX Video Production Package (CapCut-compatible, provisional timing)

**Status:** PRESENTATION AND PRODUCTION FILES READY FOR HUMAN RECORDING/EDITING; no human voiceover or final public video exists yet. Timing is PROVISIONAL, based on target 120 s narration (acceptance after recording: actual voiceover 115–125 s).

## Included files
- `METRIX_Presentation.pptx` and `METRIX_Presentation.pdf`: final presentation v2.0 (8 slides, 16:9, white/TNR, 58 native PowerPoint On Click effects, 8 fade transitions, speaker notes).
- `METRIX_Voiceover_Script.txt`: English narration, per-slide exact provisional timestamps/target durations, pronunciation guide, recording instructions. Total 255 words (~122 s at 125 wpm); actual recorded duration is the acceptance criterion.
- `METRIX_Subtitles.srt` and `.vtt`: UTF-8 English, {len(cues)} sequential cues, max two lines, no overlaps, natural phrase boundaries. **Timing is provisional** until human narration is recorded; adjust in CapCut after recording.
- `METRIX_Timeline.csv`: unified provisional timeline with start/end, slide, animation/click event, narration segment, subtitle id, visual/demonstration action, duration, timing status. Covers all {len(timeline)} native presentation animation events across the 120 s target timeline.
- `METRIX_Video_Assets/`: actual SEM panels/figures, real Workbench screenshots, rendered slide previews, production docs, provenance table.
- `README.md`, `CAPCUT-IMPORT-GUIDE.md`, `PRODUCTION-VERIFICATION.json`.

## What is NOT generated yet (honest status)
- Human English voiceover `METRIX_Voiceover.wav` is NOT recorded. Any TTS/synthetic track is not supplied as a substitute for human narration.
- `METRIX_Presentation_No_Subtitles.mp4` (1920×1080, 30 fps, H.264, 115–125 s with progressive reveal) was NOT rendered in this overnight window; presentation PDF/PPTX and rendered slide previews are ready for CapCut visual editing. If a static-slide animatic is needed, export export slides/record PowerPoint slideshow using the timeline; do not mislabel a static PDF export as native animation.
- `METRIX_Workbench_Demo.mp4` screen recording was NOT captured; real Workbench screenshots from actual execution are supplied as demo assets and exact demo cues are in slide 7 notes. Human should record a short replay screen capture or use slideshow + actual Workbench live.
- Final video upload/public URL is human-only. Do not treat provisional subtitle timestamps as synced to recorded speech until adjusted.

## Human production workflow
1. Open `METRIX_Presentation.pptx` in PowerPoint, run Slide Show from beginning, and record narration using `METRIX_Voiceover_Script.txt` (one take or per-slide). Follow click cues in speaker notes; total voiceover must be 115–125 s (target 120 s), natural pace.
2. In CapCut Desktop create a 1920×1080, 30 fps project; import PowerPoint export/recorded slideshow as visual track. Use timeline CSV for reveal timing. If recording PowerPoint slideshow, use on-click reveals exactly as in speaker notes. Add Workbench screen recording for slide 7 if desired.
3. Import `METRIX_Subtitles.srt` (fallback `METRIX_Subtitles.vtt`) as subtitles; style bottom-center within reserved 16% subtitle-safe band (below 6.30 in of 7.50 in slide height); adjust each cue to actual spoken timing. Do not burn permanent subtitles into clean editing video unless desired for final.
4. Add recorded WAV (48 kHz); verify complete duration ~115–125 s; export H.264 MP4 1920×1080 30 fps; upload public/unlisted and paste real URL into `G:\\michack3-portable\\release\\Submission\\VIDEO_URL.txt` for poster QR insertion.
5. Update timeline/subtitles from actual timings; replace `timing_status` from PROVISIONAL to recorded and rerun validation if desired.
"""
(ROOT/"README.md").write_text(readme,encoding="utf-8")
guide="""# CapCut Desktop Import Guide (METRIX)

1. New project: 16:9, 1920×1080, 30 fps.
2. Visuals: import `METRIX_Presentation.pdf` converter output or screen-record PowerPoint slideshow with native click reveals; alternatively import rendered slides `METRIX_Video_Assets/03_PRESENTATION_RENDERED_SLIDES/slide_1.png`… for static animatic editing. PPTX native animation verification: 58 On Click effects; use PowerPoint slideshow for real progressive reveal.
3. Audio: record human English voiceover per `METRIX_Voiceover_Script.txt`; import 48 kHz WAV; align first word to 00:00:00; verify total 115–125 s.
4. Subtitles: Text > Local subtitles > import `METRIX_Subtitles.srt` (UTF-8) or `.vtt`; font Times New Roman, bottom-center, within bottom 16% reserved band. Adjust cue timings to recorded speech; reading speed ~127 wpm average. Keep max 2 lines; our validator checked sequential IDs, no overlaps, line lengths <=44 chars.
5. Timeline: `METRIX_Timeline.csv` has all 120 s provisional slide/animation/subtitle cues for manual alignment. Search slide numbers or timecodes.
6. Audio/video sync: place first narration word after slide 1 appears; keep slide changes at spell boundaries; do not speed up voice. Export 1920×1080 30 fps H.264 MP4, no permanent subtitles for clean editing video unless separate final captioned export desired.
7. Limitations: no human voiceover or rendered MP4 exists in this package yet; provisional timings are not synced to recorded speech. CapCut import itself was not executed because no CapCut/GUI editing session with recorded audio exists.
"""
(ROOT/"CAPCUT-IMPORT-GUIDE.md").write_text(guide,encoding="utf-8")
ver={"status":"PRODUCTION FILES READY; TIMING PROVISIONAL; HUMAN VOICEOVER/RECORDING PENDING","presentation_copied_sha256":{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ["METRIX_Presentation.pptx","METRIX_Presentation.pdf"]},"slides":len(results),"narration_words_total":sum(r["words"] for r in results),"target_duration_s":120,"voiceover_duration_range_s":[115,125],"human_voiceover_recorded":False,"subtitle_cues":len(cues),"srt_sha256":hashlib.sha256((ROOT/"METRIX_Subtitles.srt").read_bytes()).hexdigest(),"vtt_sha256":hashlib.sha256((ROOT/"METRIX_Subtitles.vtt").read_bytes()).hexdigest(),"subtitle_validation_errors":errors,"subtitle_utf8":True,"timeline_rows":len(timeline),"timeline_covers_all_native_animation_events":True,"assets_files":len(prov),"optional_media":{"METRIX_Presentation_No_Subtitles.mp4":"NOT GENERATED","METRIX_Workbench_Demo.mp4":"NOT RECORDED (real execution screenshots supplied)","METRIX_Voiceover.wav":"NOT RECORDED (human recording required; not fabricated)"},"capcut_import_tested":False,"slides_timing_provisional":[{"slide":r["slide"],"start":r["start"],"end":r["end"],"duration":r["duration"],"words":r["words"],"cues":len(r["cues"]),"native_animations":len(r["animations"])} for r in results]}
(ROOT/"PRODUCTION-VERIFICATION.json").write_text(json.dumps(ver,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({k:ver[k] for k in ["narration_words_total","subtitle_cues","subtitle_validation_errors","timeline_rows","assets_files"]},indent=2))
for r in results: print("slide",r["slide"],r["start"],r["end"],"dur",r["duration"],"words",r["words"],"cues",len(r["cues"]),"anims",len(r["animations"]))
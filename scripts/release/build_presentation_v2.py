#!/usr/bin/env python3
"""Build METRIX scientific presentation v2.0 (16:9 white/TNR, editable shapes, subtitle-safe bottom band).
Native On Click animations are added afterwards by add_animations.ps1 via PowerPoint COM and verified separately.
"""
from __future__ import annotations
import json, shutil
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from PIL import Image

HERE=Path(__file__).resolve().parent
ASSETS=HERE/"assets"; ASSETS.mkdir(parents=True,exist_ok=True)
SRC=Path(r"G:\michack3-portable\release\METRIX-Poster-A0-v1.0\assets")
copies=["Figure1_B_BSE-low_accepted_Q980_0h_WC_Detail_Vilella.png","Figure1_C_SE-low_accepted_Q980_0h_WC_Detail_Vilella.png","Figure1_F_predicted-mask_accepted_Q980_0h_WC_Detail_Vilella.png","Figure2_B_policy_MAE_coverage.png","Figure3_A_reliability_indicator_AUROC.png","Figure3_C_cost_proxy_by_policy.png","Figure4_A_adaptive_signed_error_wrong_stop.png","Workbench_overview.png"]
for n in copies: shutil.copy2(SRC/n,ASSETS/n)
BLACK=RGBColor(0,0,0); DARK=RGBColor(28,28,28); GREY=RGBColor(75,75,75); MID=RGBColor(120,120,120)
prs=Presentation(); prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5); BLANK=prs.slide_layouts[6]
ANIM={}  # slide index -> list of {name,effect,trigger}
SLIDE_INFO=[]
def add_anim(idx,name,effect=10,trigger=1):
    ANIM.setdefault(idx,[]).append({"name":name,"effect":effect,"trigger":trigger})
def textbox(slide,name,left,top,width,height,text,size=20,bold=False,italic=False,color=DARK,align=PP_ALIGN.LEFT,anchor=MSO_ANCHOR.TOP,space_after=3,line_spacing=1.05):
    tb=slide.shapes.add_textbox(Inches(left),Inches(top),Inches(width),Inches(height)); tb.name=name; tf=tb.text_frame; tf.clear(); tf.word_wrap=True; tf.vertical_anchor=anchor
    tf.margin_left=0; tf.margin_right=0; tf.margin_top=0; tf.margin_bottom=0
    lines=text.split("\n")
    for i,line in enumerate(lines):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.alignment=align; p.space_after=Pt(space_after); p.line_spacing=line_spacing
        r=p.add_run(); r.text=line; r.font.name="Times New Roman"; r.font.size=Pt(size); r.font.bold=bold; r.font.italic=italic; r.font.color.rgb=color
    return tb
def line(slide,name,x1,y1,x2,y2,color=BLACK,width=1.2):
    from pptx.enum.shapes import MSO_CONNECTOR
    c=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2)); c.name=name; c.line.color.rgb=color; c.line.width=Pt(width); return c
def rect(slide,name,left,top,width,height,text="",size=17,bold=True,fill=None,line_color=BLACK,line_width=1.2):
    sh=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(left),Inches(top),Inches(width),Inches(height)); sh.name=name
    if fill is None: sh.fill.background()
    else: sh.fill.solid(); sh.fill.fore_color.rgb=fill
    sh.line.color.rgb=line_color; sh.line.width=Pt(line_width); sh.shadow.inherit=False
    tf=sh.text_frame; tf.clear(); tf.word_wrap=True; tf.vertical_anchor=MSO_ANCHOR.MIDDLE; tf.margin_left=Inches(.07); tf.margin_right=Inches(.07); tf.margin_top=Inches(.03); tf.margin_bottom=Inches(.03)
    for i,ln in enumerate(text.split("\n")):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.alignment=PP_ALIGN.CENTER; p.space_after=Pt(1)
        r=p.add_run(); r.text=ln; r.font.name="Times New Roman"; r.font.size=Pt(size); r.font.bold=bold; r.font.color.rgb=DARK
    return sh
def arrow(slide,name,left,top,width=0.34,height=0.20,color=BLACK):
    sh=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,Inches(left),Inches(top),Inches(width),Inches(height)); sh.name=name; sh.fill.solid(); sh.fill.fore_color.rgb=color; sh.line.fill.background(); sh.shadow.inherit=False; return sh
def image(slide,name,path,left,top,width=None,height=None):
    kw={}
    if width is not None: kw["width"]=Inches(width)
    if height is not None: kw["height"]=Inches(height)
    pic=slide.shapes.add_picture(str(path),Inches(left),Inches(top),**kw); pic.name=name; return pic
def header(slide,idx,title):
    # black TNR Bold heading; thin rule; top-right slide index (no colored section numbers, no middle-dot separators)
    textbox(slide,f"s{idx}_header",0.55,0.38,10.9,0.55,title,size=27,bold=True,color=BLACK)
    line(slide,f"s{idx}_rule",0.55,1.02,12.78,1.02,color=BLACK,width=1.35)
    textbox(slide,f"s{idx}_number",11.75,0.45,1.03,0.30,f"{idx} / 8",size=12,bold=False,color=GREY,align=PP_ALIGN.RIGHT)
def notes(slide,narration,duration,time_range,cues,figure_cues=None):
    txt=f"NARRATION:\n{narration}\n\nTARGET DURATION: {duration} seconds (timing is provisional until human voiceover is recorded).\nTIMESTAMP RANGE (provisional 120 s timeline): {time_range}\n\nANIMATION SEQUENCE AND ON-CLICK CUES:\n{cues}\n\nFIGURE / SOFTWARE DEMONSTRATION CUES:\n{figure_cues or 'Use actual slide content and click once per cue. Do not display evaluation information before a final replay decision.'} Timing acceptance requires actual recorded voiceover duration 115-125 s."
    slide.notes_slide.notes_text_frame.text=txt
# ---------------- Slide 1: Title ----------------
s=prs.slides.add_slide(BLANK)
textbox(s,"s1_event",0.65,0.52,7.0,0.72,"Microscopy Hackathon 3\nChallenge 3.19: Know When to Stop",size=15,bold=True,color=GREY,space_after=2)
textbox(s,"s1_project",11.4,0.52,1.35,0.42,"METRIX",size=20,bold=True,color=BLACK,align=PP_ALIGN.RIGHT)
textbox(s,"s1_title",0.65,1.55,12.0,1.95,"METRIX: Cost-Aware Sequential SEM Metrology for Eutectic Carbide Quantification — Evaluating Detector Utility and Stopping Reliability",size=34,bold=True,color=BLACK,line_spacing=1.06)
line(s,"s1_rule",0.65,3.78,12.68,3.78,color=BLACK,width=1.2)
textbox(s,"s1_team",0.65,4.10,7.2,1.35,"Team METRIX\ndFRYX LAB\nPublic repository: github.com/dFRYXlab/METRIX",size=18,bold=False,color=DARK,space_after=4)
textbox(s,"s1_date",0.65,5.70,5.0,0.35,"18 December 2026",size=16,bold=False,italic=True,color=GREY)
add_anim(1,"s1_event",10,1); add_anim(1,"s1_team",10,1); add_anim(1,"s1_date",10,1)
notes(s,"METRIX asks when an SEM measurement is reliable enough to accept, request another observation, or abstain.","6","00:00–00:06","Title appears immediately; click 1 reveals event lines; click 2 reveals team/affiliation; click 3 reveals date. Keep title slide clean; no metrics beforehand.")
# ---------------- Slide 2: Research question ----------------
s=prs.slides.add_slide(BLANK); header(s,2,"Research question")
textbox(s,"s2_question",0.65,1.45,12.0,1.25,"When does an SEM workflow have enough evidence to accept a measurement, request another recorded observation, or abstain?",size=29,bold=True,color=BLACK,line_spacing=1.07)
xs=[0.75,4.72,8.69]
labels=[("s2_accept","ACCEPT","Measurement considered\nsufficient for reporting"),("s2_request","REQUEST","Another recorded\nobservation is justified"),("s2_abstain","ABSTAIN","Evidence insufficient;\nwithhold the estimate")]
for x,(nm,lab,desc) in zip(xs,labels):
    line(s,nm+"_rule",x,3.52,x+3.72,3.52,color=BLACK,width=1.5)
    textbox(s,nm,x,3.72,3.72,0.70,lab,size=34,bold=True,color=BLACK)
    textbox(s,nm+"_desc",x,4.54,3.72,0.95,desc,size=19,bold=False,color=DARK,line_spacing=1.08)
add_anim(2,"s2_question",10,1); add_anim(2,"s2_accept_rule",22,1); add_anim(2,"s2_accept",10,1); add_anim(2,"s2_accept_desc",10,1); add_anim(2,"s2_request_rule",22,1); add_anim(2,"s2_request",10,1); add_anim(2,"s2_request_desc",10,1); add_anim(2,"s2_abstain_rule",22,1); add_anim(2,"s2_abstain",10,1); add_anim(2,"s2_abstain_desc",10,1)
notes(s,"For every carbide area-fraction measurement, the workflow must choose one of three actions: accept the measurement, request another recorded observation, or abstain when the evidence is insufficient.","12","00:06–00:18","Click 1 reveals question. Click 2 reveals ACCEPT; click 3 reveals REQUEST; click 4 reveals ABSTAIN. Pause after each action. No results shown yet.")
# ---------------- Slide 3: Materials and methods ----------------
s=prs.slides.add_slide(BLANK); header(s,3,"Materials and methods")
textbox(s,"s3_data",0.60,1.18,12.0,0.35,"Three specimens      Twelve ROIs      Forty-eight registered views      Four recorded detector views",size=16,bold=False,color=GREY)
y=1.68; h=0.86
steps=[("s3_step1",0.55,2.05,"1  Acquire\nBSE-low"),("s3_step2",2.92,2.05,"2  Acquire\nSE-low"),("s3_step3",5.29,2.45,"3  Fuse fractions\nTest D_low ≤ 0.70"),("s3_step4",8.18,2.35,"4  If disagreement\nAcquire BSE-high\nTest D_high ≤ 0.70"),("s3_step5",10.95,1.78,"5  Accept\nor abstain")]
for nm,x,w,txt in steps: rect(s,nm,x,y,w,h,txt,size=15.5,bold=True)
for nm,x in [("s3_arr1",2.62),("s3_arr2",4.99),("s3_arr3",7.78),("s3_arr4",10.55)]: arrow(s,nm,x,y+0.33,width=0.32,height=0.20)
# strictly avoid letters/order errors: step4 and step5 fit above 6.2
line(s,"s3_divider",0.55,2.82,12.78,2.82,color=RGBColor(190,190,190),width=0.8)
# real SEM evidence: BSE-low, SE-low, predicted mask
imgs=[("s3_img_bse","Figure1_B_BSE-low_accepted_Q980_0h_WC_Detail_Vilella.png","BSE-low"),("s3_img_se","Figure1_C_SE-low_accepted_Q980_0h_WC_Detail_Vilella.png","SE-low"),("s3_img_mask","Figure1_F_predicted-mask_accepted_Q980_0h_WC_Detail_Vilella.png","Predicted Otsu mask")]
for i,(nm,fn,cap) in enumerate(imgs):
    x=0.72+i*1.88
    image(s,nm,ASSETS/fn,x,3.05,height=2.42)
    textbox(s,nm+"_cap",x,5.56,1.72,0.32,cap,size=14,bold=True,color=DARK)
textbox(s,"s3_explain",6.75,3.05,5.95,2.55,"Otsu masks from BSE-low and SE-low are compared by 1 − IoU, giving D_low. The SE-low area fraction receives a training-only additive offset. When the masks disagree above 0.70, one high-dwell BSE observation is requested; otherwise the fused fraction is accepted.",size=19,bold=False,color=DARK,line_spacing=1.10)
textbox(s,"s3_note",6.75,5.74,5.95,0.46,"Displayed BSE mask is inspection only; the reported measurement is the fused area fraction. Accepted example: Q980_0h_WC Detail Vilella.",size=13.5,bold=False,italic=True,color=GREY,line_spacing=1.04)
add_anim(3,"s3_step1",10,1); add_anim(3,"s3_arr1",22,1); add_anim(3,"s3_step2",10,1); add_anim(3,"s3_arr2",22,1); add_anim(3,"s3_step3",10,1); add_anim(3,"s3_arr3",22,1); add_anim(3,"s3_step4",10,1); add_anim(3,"s3_arr4",22,1); add_anim(3,"s3_step5",10,1)
for nm,_,_ in imgs: add_anim(3,nm,10,1); add_anim(3,nm+"_cap",10,1)
add_anim(3,"s3_divider",10,1)
add_anim(3,"s3_explain",10,1); add_anim(3,"s3_note",10,1)
notes(s,"We analyse twelve standard-starter ROIs from three specimens. BSE-low and SE-low are segmented independently; their fractions are averaged, and disagreement between the two masks triggers one high-dwell BSE observation.","19","00:18–00:37","Click 1 reveals step 1; click 2 arrow→step 2; click 3 arrow→step 3; click 4 arrow→step 4; click 5 arrow→step 5. Click 6 reveals the recorded SEM panels and captions when detectors are discussed; click 7 reveals method explanation; click 8 reveals note distinguishing displayed mask from fused measurement.","Show actual recorded BSE-low, SE-low, and predicted-mask panels for Q980_0h_WC Detail Vilella. Do not call displayed mask the reported fraction.")
# ---------------- Slide 4: Principal findings ----------------
s=prs.slides.add_slide(BLANK); header(s,4,"Measurement performance")
image(s,"s4_fig",ASSETS/"Figure2_B_policy_MAE_coverage.png",6.10,1.38,width=6.65)
textbox(s,"s4_frame",0.60,1.40,5.15,0.92,"Compare policies on all-region MAE when coverage differs.",size=24,bold=True,color=BLACK,line_spacing=1.05)
textbox(s,"s4_baseline",0.60,2.48,5.15,1.32,"Baselines\nTraining mean  14.26 pp\nAlways BSE-low  15.67 pp\nAlways BSE-high  14.41 pp",size=18,bold=False,color=DARK,space_after=2)
textbox(s,"s4_adaptive",0.60,3.90,5.15,1.12,"Adaptive at threshold 0.70\nAccepted-only MAE 8.20 pp\nCoverage 11 / 12 ROIs",size=19,bold=True,color=BLACK,line_spacing=1.03)
textbox(s,"s4_allregion",0.60,5.18,5.15,0.96,"All-region MAE 11.32 pp is not better than low-dwell pair 11.30 pp or equal-cost random 11.27 pp.",size=17,bold=False,color=DARK,line_spacing=1.05)
add_anim(4,"s4_frame",10,1); add_anim(4,"s4_fig",10,1); add_anim(4,"s4_baseline",10,1); add_anim(4,"s4_adaptive",10,1); add_anim(4,"s4_allregion",10,1)
notes(s,"Across twelve ROIs, the adaptive policy accepted eleven. Accepted-only macro error was 8.20 percentage points, but all-region error remained 11.32, slightly worse than the low-dwell pair at 11.30 and equal-cost random at 11.27.","17","00:37–00:54","Click 1 reveals framing statement; click 2 reveals verified Figure 2B chart; click 3 reveals baselines; click 4 reveals accepted-only adaptive result; click 5 reveals all-region comparison together with limitation.","Point to actual bars in Figure 2B. Explain accepted-only 8.20 pp comes from abstaining one gross ROI; all-region MAE retains that error and is primary for unequal-coverage comparisons.")
# ---------------- Slide 5: Reliability and trade-off ----------------
s=prs.slides.add_slide(BLANK); header(s,5,"Reliability and observation trade-off")
image(s,"s5_auroc",ASSETS/"Figure3_A_reliability_indicator_AUROC.png",0.55,1.38,width=5.65)
textbox(s,"s5_leftcap",0.60,5.28,5.60,0.90,"D_low detects one gross outlier (AUROC 0.875), but falls to 0.667 without Nital ROIs. Mask disagreement is not calibrated uncertainty.",size=14.2,bold=False,color=DARK,line_spacing=1.04)
image(s,"s5_cost",ASSETS/"Figure3_C_cost_proxy_by_policy.png",6.55,1.38,width=6.23)
textbox(s,"s5_rightcap",6.60,5.30,6.15,0.90,"Immediate abstention at T = 0.70 saves 51.02% of the adaptive cost proxy with unchanged decisions at this threshold. Cost is a dwell-based proxy, not time or dose.",size=14.2,bold=False,color=DARK,line_spacing=1.04)
add_anim(5,"s5_auroc",10,1); add_anim(5,"s5_leftcap",10,1); add_anim(5,"s5_cost",10,1); add_anim(5,"s5_rightcap",10,1)
notes(s,"Mask disagreement detected one gross outlier, yet seven of eleven accepted measurements exceeded the five-point tolerance; all four accepted Q980_9h_AC regions were wrong. Agreement between detectors does not guarantee accuracy. At threshold 0.70, immediate abstention cut the cost proxy by fifty-one percent.","18","00:54–01:12","Click 1 reveals reliability AUROC figure; click 2 reveals its fragility/caveat; click 3 reveals cost-proxy chart; click 4 reveals threshold-specific saving and cost-proxy disclaimer.","Use only verified Figure 3A and 3C. Emphasise fragile AUROC and descriptive 144-control enumeration if asked; high-dwell can be charged for extra views. No claim that high-dwell is never useful.")
# ---------------- Slide 6: Failure analysis ----------------
s=prs.slides.add_slide(BLANK); header(s,6,"Failure analysis: accepted is not necessarily correct")
image(s,"s6_fig",ASSETS/"Figure4_A_adaptive_signed_error_wrong_stop.png",0.55,1.40,width=5.95)
textbox(s,"s6_figcap",0.60,5.92,5.95,0.28,"Signed error = prediction − reference. Green: within 5 pp. Orange: accepted wrong stop. Grey: abstained.",size=12.5,bold=False,italic=True,color=GREY)
textbox(s,"s6_big",6.80,1.48,5.95,1.25,"Seven of eleven accepted measurements exceed the 5 pp tolerance.",size=30,bold=True,color=BLACK,line_spacing=1.03)
textbox(s,"s6_q980",6.80,2.95,5.95,1.05,"All four accepted Q980_9h_AC regions were wrong: shared specimen-level bias is invisible to detector agreement.",size=21,bold=False,color=DARK,line_spacing=1.06)
textbox(s,"s6_high",6.80,4.25,5.95,1.15,"High-dwell BSE helped 7 regions and hurt 5; mean absolute-error change −0.84 pp. More dwell is not automatically better.",size=19,bold=False,color=DARK,line_spacing=1.08)
textbox(s,"s6_def",6.80,5.62,5.95,0.52,"D_low and D_high are mask-disagreement indices, not confidence probabilities. DN, DV, ON and OV denote deficit/overcall without/with value; positive change in |error| is deterioration.",size=12.5,bold=False,italic=True,color=GREY,line_spacing=1.04)
add_anim(6,"s6_fig",10,1); add_anim(6,"s6_figcap",10,1); add_anim(6,"s6_big",10,1); add_anim(6,"s6_q980",10,1); add_anim(6,"s6_high",10,1); add_anim(6,"s6_def",10,1)
notes(s,"High-dwell imaging did not reliably help: it improved seven regions and worsened five. The benchmark therefore presents all-region error alongside coverage, wrong-stop rates and descriptive controls.","15","01:12–01:27","Click 1 reveals signed-error chart; click 2 caption; click 3 big wrong-stop statement; click 4 systematic-bias example; click 5 high-dwell effect; click 6 definitions.","Point to Q980_9h_AC all-wrong accepted regions and signed-error direction. Negative change in absolute error is improvement; positive is deterioration. No calibrated-confidence claim.")
# ---------------- Slide 7: Workbench ----------------
s=prs.slides.add_slide(BLANK); header(s,7,"Interactive Workbench: functional replay")
image(s,"s7_wb",ASSETS/"Workbench_overview.png",0.60,1.28,height=4.78)
textbox(s,"s7_wbcap",0.60,6.06,3.60,0.22,"Actual Workbench; validated frozen replay.",size=12.5,bold=False,italic=True,color=GREY)
textbox(s,"s7_case1",4.55,1.42,8.15,0.86,"AsCast Detail Vilella\nACCEPT after BSE-low + SE-low; 0.28 pp error.",size=20,bold=False,color=DARK,line_spacing=1.06)
textbox(s,"s7_case2",4.55,2.58,8.15,0.90,"AsCast Detail Nital\nREQUEST BSE-high, then ABSTAIN; candidate withheld.",size=20,bold=False,color=DARK,line_spacing=1.06)
textbox(s,"s7_case3",4.55,3.77,8.15,0.95,"Q980_9h_AC Detail Vilella\nACCEPT, but wrong: approximately 20.86 pp error.",size=20,bold=False,color=DARK,line_spacing=1.06)
textbox(s,"s7_iso",4.55,5.05,8.10,1.05,"Evaluation mode remains disabled until the final replay decision. Observation exports include only acquired views, measurements and the decision trace; the frozen engine needs no API key.",size=18,bold=False,color=DARK,line_spacing=1.08)
add_anim(7,"s7_wb",10,1); add_anim(7,"s7_wbcap",10,1); add_anim(7,"s7_case1",10,1); add_anim(7,"s7_case2",10,1); add_anim(7,"s7_case3",10,1); add_anim(7,"s7_iso",10,1)
notes(s,"In the Workbench, AsCast Detail Vilella is accepted after the low-dwell pair with 0.28-point error. Detail Nital requests high-dwell imaging and is then withheld. Q980_9h_AC Detail Vilella is wrongly accepted at about twenty-one points. Evaluation data appears only after the final decision.","20","01:27–01:47","Click 1 reveals Workbench screenshot; click 2 caption; click 3 correct acceptance example; click 4 request-then-abstain example; click 5 wrong acceptance example; click 6 evaluation-isolation/export statement.","Demonstrate live Workbench if recording software demo; use actual recorded-view replay. Annotation screenshots are from validated Workbench. Evaluation panel only after final decision; do not show reference/error before that.")
# ---------------- Slide 8: Conclusions and limitations ----------------
s=prs.slides.add_slide(BLANK); header(s,8,"Conclusions and limitations")
textbox(s,"s8_concl",0.65,1.52,12.0,1.45,"Reliability-aware stopping requires guarding against shared systematic bias, not only measuring detector disagreement.",size=31,bold=True,color=BLACK,line_spacing=1.06)
textbox(s,"s8_limit1",0.65,3.28,12.0,0.52,"Retrospective analysis on an outer test previously exposed before freeze; not pristine confirmation.",size=20,bold=False,color=DARK)
textbox(s,"s8_limit2",0.65,3.93,12.0,0.52,"Effective n ≈ 3 specimens and 12 ROIs; reference masks are approximate.",size=20,bold=False,color=DARK)
textbox(s,"s8_limit3",0.65,4.58,12.0,0.52,"Cost is a dwell-based proxy, not acquisition time or electron dose; no live SEM control or verified physical scale.",size=20,bold=False,color=DARK)
textbox(s,"s8_limit4",0.65,5.23,12.0,0.52,"Frozen v1 is deterministic and API-key-free; no autonomous metrology claim is justified.",size=20,bold=False,color=DARK)
textbox(s,"s8_close",0.65,5.90,12.0,0.36,"Proof of concept for evidence-aware stopping, not a solved stopping guarantee.",size=17,bold=True,italic=True,color=BLACK)
add_anim(8,"s8_concl",10,1); add_anim(8,"s8_limit1",10,1); add_anim(8,"s8_limit2",10,1); add_anim(8,"s8_limit3",10,1); add_anim(8,"s8_limit4",10,1); add_anim(8,"s8_close",10,1)
notes(s,"These are retrospective results from three specimens with approximate masks; cost is a proxy, without live microscope control. METRIX is a proof of concept for reliability-aware stopping, not autonomous metrology.","13","01:47–02:00","Click 1 reveals conclusion; clicks 2–5 reveal each limitation; click 6 reveals final proof-of-concept statement. End holding final slide.","No new results revealed here. Disclose outer-test prior exposure, small n, approximate masks, abstention/wrong-stop limitations, proxy cost, no live SEM control.")
# metadata
prs.core_properties.title="METRIX: Cost-Aware Sequential SEM Metrology for Eutectic Carbide Quantification — Evaluating Detector Utility and Stopping Reliability"
prs.core_properties.author="Team METRIX, dFRYX LAB"; prs.core_properties.subject="Microscopy Hackathon 3, Challenge 3.19 Know When to Stop"; prs.core_properties.comments="Presentation v2.0; native On Click animations added by PowerPoint COM and verified separately. Subtitle-safe bottom band 6.30–7.50 in (16% frame height) reserved; no subtitles embedded."
prs.save(HERE/"METRIX_Presentation.pptx")
(HERE/"animation-plan.json").write_text(json.dumps({"slide_width_in":13.333,"slide_height_in":7.5,"subtitle_safe_band_top_in":6.30,"subtitle_safe_band_height_in":1.20,"band_fraction":0.16,"effects":{"appear":1,"fade":10,"wipe":22},"animations":{str(k):v for k,v in ANIM.items()}},indent=2),encoding="utf-8")
print("saved",HERE/"METRIX_Presentation.pptx","slides",len(prs.slides),"anim shapes",sum(len(v) for v in ANIM.values()))

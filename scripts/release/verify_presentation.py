#!/usr/bin/env python3
import zipfile, re, json, hashlib
from pathlib import Path
from pptx import Presentation
import fitz
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parent
pptx=root/"METRIX_Presentation.pptx"; pdf=root/"METRIX_Presentation.pdf"
prs=Presentation(str(pptx)); slides=[]
with zipfile.ZipFile(pptx) as z:
    names=z.namelist()
    for i in range(1,len(prs.slides)+1):
        xml=z.read(f"ppt/slides/slide{i}.xml").decode("utf-8")
        slide=prs.slides[i-1]; txt=" ".join(sh.text for sh in slide.shapes if sh.has_text_frame); notes=slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        max_bottom=0; viol=[]
        for sh in slide.shapes:
            try:
                b=(sh.top+sh.height)/914400.0; max_bottom=max(max_bottom,b)
                if b>6.32: viol.append((sh.name,round(b,3)))
            except Exception: pass
        slides.append({"slide":i,"shapes":len(slide.shapes),"text_chars":len(txt),"pictures":sum(1 for sh in slide.shapes if sh.shape_type==13),"native_click_effects":xml.count('nodeType="clickEffect"'),"native_entrance_effects":xml.count('presetClass="entr"'),"notes_present":bool(notes.strip()),"notes_chars":len(notes),"notes_has_narration":"NARRATION:" in notes,"notes_has_duration":"TARGET DURATION:" in notes,"notes_has_timestamp":"TIMESTAMP RANGE" in notes,"notes_has_animation_cues":"ON-CLICK CUES" in notes,"max_shape_bottom_in":round(max_bottom,3),"shapes_below_safe_band":viol})
doc=fitz.open(pdf); fonts=sorted({f[3] for p in doc for f in p.get_fonts()}); page_sizes=[(round(p.rect.width/72,3),round(p.rect.height/72,3)) for p in doc]
text=json.loads((root/"verification"/"com-animation-verification.json").read_text(encoding="utf-8-sig"))
triggers=sorted({e["trigger_type"] for s in text["per_slide"] for e in s["effects"]}); etypes=sorted({e["effect_type"] for s in text["per_slide"] for e in s["effects"]})
narration=[prs.slides[i].notes_slide.notes_text_frame.text.split("NARRATION:\n")[1].split("\n\nTARGET DURATION:")[0] for i in range(len(prs.slides))]
words=sum(len(re.findall(r"[A-Za-z0-9][A-Za-z0-9’'\-]*",n)) for n in narration)
report={"pptx":str(pptx),"pptx_sha256":hashlib.sha256(pptx.read_bytes()).hexdigest(),"pdf":str(pdf),"pdf_sha256":hashlib.sha256(pdf.read_bytes()).hexdigest(),"slides":len(prs.slides),"slide_width_in":round(prs.slide_width/914400,3),"slide_height_in":round(prs.slide_height/914400,3),"aspect_ratio":round(prs.slide_width/prs.slide_height,4),"subtitle_safe_band":{"top_in":6.30,"height_in":1.20,"fraction_of_frame":0.16},"native_com_effects_total":text["native_animation_effects_total"],"native_trigger_types_observed":triggers,"native_effect_types_observed":etypes,"slide_level_native_click_effects":sum(s["native_click_effects"] for s in slides),"pdf_pages":doc.page_count,"pdf_page_sizes_in":page_sizes,"pdf_fonts":fonts,"narration_words_total":words,"estimated_speech_seconds_125wpm":round(words/125*60,1),"estimated_speech_seconds_130wpm":round(words/130*60,1),"per_slide":slides}
(root/"verification"/"presentation-verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps({k:report[k] for k in ["slides","slide_width_in","slide_height_in","aspect_ratio","native_com_effects_total","native_trigger_types_observed","native_effect_types_observed","slide_level_native_click_effects","pdf_pages","pdf_fonts","narration_words_total","estimated_speech_seconds_125wpm"]},indent=2))
for s in slides: print(s["slide"],"shapes",s["shapes"],"click",s["native_click_effects"],"notes",s["notes_chars"],"maxbottom",s["max_shape_bottom_in"],"viol",s["shapes_below_safe_band"])
thumbdir=root/"verification"/"rendered"; thumbdir.mkdir(exist_ok=True); imgs=[]
for i,p in enumerate(doc):
    pix=p.get_pixmap(dpi=110); out=thumbdir/f"slide_{i+1}.png"; pix.save(out); imgs.append(Image.open(out).convert("RGB"))
W,H=imgs[0].size; scale=520/W; tw,th=520,int(H*scale); cols=2; rows=(len(imgs)+1)//2; sheet=Image.new("RGB",(tw*cols,(th+22)*rows),(230,230,230)); dr=ImageDraw.Draw(sheet)
for i,im in enumerate(imgs):
    im=im.resize((tw,th)); x=(i%cols)*tw; y=(i//cols)*(th+22); sheet.paste(im,(x,y)); dr.text((x+5,y+th+4),f"Slide {i+1}",fill=(0,0,0))
sheet.save(root/"verification"/"contact-sheet.jpg",quality=90); print("sheet",sheet.size)

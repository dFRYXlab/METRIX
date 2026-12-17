#!/usr/bin/env python3
"""AFM TRIAD Workbench actual execution harness (Environment A dev / B isolated portable)."""
from __future__ import annotations
import argparse, base64, csv, hashlib, io, json, os, shutil, socket, subprocess, sys, time, urllib.error, urllib.request, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
import psutil
ICT=timezone(timedelta(hours=7))
def now(): return datetime.now(ICT).isoformat(timespec="seconds")
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def http(method,url,body=None,timeout=180):
    data=None; headers={}
    if body is not None: data=json.dumps(body).encode(); headers["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=data,headers=headers,method=method); t0=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r:
            b=r.read(); return r.status,b,time.perf_counter()-t0,dict(r.headers)
    except urllib.error.HTTPError as e:
        b=e.read(); return e.code,b,time.perf_counter()-t0,dict(e.headers)
def jget(url,timeout=120):
    s,b,t,h=http("GET",url,None,timeout); return s,(json.loads(b.decode("utf-8")) if b else None),t
def jpost(url,obj=None,timeout=300):
    s,b,t,h=http("POST",url,obj,timeout); return s,(json.loads(b.decode("utf-8")) if b else None),t
def close(a,b,tol=1e-6):
    if a is None or b is None: return False
    a=float(a); b=float(b); return abs(a-b)<=tol*max(1.0,abs(a),abs(b))
def snapshot(root_pids):
    out=[]
    for p in psutil.process_iter(['pid','ppid','name','exe','cmdline']):
        try:
            if p.info['pid'] in root_pids or p.info['ppid'] in root_pids:
                mi=p.memory_info(); ct=p.cpu_times()
                out.append({"pid":p.info['pid'],"ppid":p.info['ppid'],"name":p.info['name'],"exe":p.info['exe'],"cmd":" ".join(p.info['cmdline'] or [])[:600],"rss_mb":round(mi.rss/1e6,1),"peak_working_set_mb":round(getattr(mi,'peak_wset',mi.rss)/1e6,1),"cpu_user_s":round(ct.user,3),"cpu_system_s":round(ct.system,3)})
        except Exception: pass
    return out
def save_zip_b64(b64, outdir:Path, prefix=""):
    names=[]
    if not b64: return names
    raw=base64.b64decode(b64); outdir.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        for n in names:
            target=(outdir/n).resolve()
            if not str(target).startswith(str(outdir.resolve())): continue
            if n.endswith('/'): target.mkdir(parents=True,exist_ok=True)
            else: target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(z.read(n))
    return names

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["dev","isolated"],required=True); ap.add_argument("--port",type=int,required=True); ap.add_argument("--out-dir",required=True); ap.add_argument("--extracted",default=None); ap.add_argument("--keep-running",action="store_true"); ap.add_argument("--skip-real-uploads",action="store_true")
    args=ap.parse_args(); out=Path(args.out_dir); out.mkdir(parents=True,exist_ok=True); exports=out/"exports"; exports.mkdir(exist_ok=True); host="127.0.0.1"; base=f"http://{host}:{args.port}"
    report={"app":"AFM TRIAD","mode":args.mode,"started_at":now(),"host":host,"port":args.port,"checks":{},"timings":{}}
    def check(name,ok,detail=""):
        report["checks"][name]={"pass":bool(ok),"detail":str(detail)[:1500]}
        print(("PASS " if ok else "FAIL ")+name+(" | "+str(detail)[:260] if detail else ""),flush=True)
    ready_file=out/"ready.json"
    if ready_file.exists(): ready_file.unlink()
    if args.mode=="dev":
        app=Path(r"G:\michack-afm\afm-triad")
        cmd=[r"G:\michack-afm\.venv\Scripts\python.exe",str(app/"launcher.py"),"--no-browser","--port",str(args.port),"--ready-file",str(ready_file)]
        env=os.environ.copy(); cwd=str(app); report["cmd"]=cmd; report["cwd"]=cwd; report["runtime_note"]="Development computer existing project venv Python 3.11.9 (h5py 3.16.0, numpy 2.4.6, matplotlib 3.11.2) + source launcher.py and engines; system Python 3.14 lacked h5py for real NHF reader, so the existing AFM project venv is the correct development environment."
    else:
        if not args.extracted: raise SystemExit("--extracted required")
        ext=Path(args.extracted); exe=ext/"AFM-TRIAD.exe"; cmd=[str(exe),"--no-browser","--port",str(args.port),"--ready-file",str(ready_file)]
        env={"SystemRoot":os.environ.get("SystemRoot",r"C:\Windows"),"WINDIR":os.environ.get("WINDIR",r"C:\Windows"),"TEMP":str(out/"tmp"),"TMP":str(out/"tmp"),"USERPROFILE":os.environ.get("USERPROFILE",""),"LOCALAPPDATA":str(out/"localappdata"),"APPDATA":str(out/"appdata"),"PATH":r"C:\Windows\System32;C:\Windows","NUMBER_OF_PROCESSORS":os.environ.get("NUMBER_OF_PROCESSORS","4"),"HTTP_PROXY":"http://127.0.0.1:9","HTTPS_PROXY":"http://127.0.0.1:9","ALL_PROXY":"http://127.0.0.1:9","NO_PROXY":"127.0.0.1,localhost"}
        for d in ["tmp","localappdata","appdata"]: (out/d).mkdir(parents=True,exist_ok=True)
        cwd=str(out); report["cmd"]=cmd; report["cwd"]=cwd; report["extracted"]=str(ext); report["restricted_path"]=env["PATH"]; report["env_isolated"]={"PATH":env["PATH"],"PYTHONPATH":"<absent>","PYTHONHOME":"<absent>","NODE_PATH":"<absent>","VIRTUAL_ENV":"<absent>"}
    log=(out/"launch-stdout.log").open("w",encoding="utf-8",errors="replace"); t0=time.perf_counter()
    proc=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
    info=None
    for _ in range(240):
        if ready_file.exists():
            try:
                info=json.loads(ready_file.read_text(encoding="utf-8")); break
            except Exception: pass
        if proc.poll() is not None: break
        time.sleep(0.25)
    launch_s=round(time.perf_counter()-t0,3); report["timings"]["cold_start_to_ready_s"]=launch_s; report["launcher_pid"]=proc.pid
    health=None
    if info:
        base=info["url"].rstrip("/"); port=int(info["port"]); report["base_url"]=base; report["port"]=port; report["reported_pid"]=info.get("pid")
        try: s,health,t=jget(base+"/api/health",timeout=5)
        except Exception as e: health=None
    check("application_launch_and_health", info is not None and proc.poll() is None and isinstance(health,dict) and health.get("ok") is True and health.get("version")=="1.0.0", f"cold_start={launch_s}s info={info} health={health}")
    if not info or not health:
        report["failed_at"]=now(); (out/"execution-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        try: proc.kill()
        except Exception: pass
        return 2
    time.sleep(0.5)
    procs=snapshot({proc.pid,int(info.get("pid",proc.pid))}); report["processes_after_ready"]=procs
    if args.mode=="isolated":
        extl=str(Path(args.extracted)).lower()
        exe_ok=all((p["exe"] or "").lower().startswith(extl) for p in procs) and len(procs)>=1
        # environment of main pid
        env_ok=False; env_detail={}
        try:
            p=psutil.Process(int(info.get("pid",proc.pid))); e=p.environ(); env_detail={k:e.get(k) for k in ["PATH","PYTHONPATH","PYTHONHOME","NODE_PATH","VIRTUAL_ENV","NO_PROXY"]}
            env_ok=e.get("PATH")==r"C:\Windows\System32;C:\Windows" and not e.get("PYTHONPATH") and not e.get("PYTHONHOME") and not e.get("NODE_PATH") and not e.get("VIRTUAL_ENV")
        except Exception as ex: env_detail={"error":str(ex)}
        check("bundled_runtime_executable_paths",exe_ok,[{"pid":p["pid"],"name":p["name"],"exe":p["exe"],"cmd":p["cmd"][:220]} for p in procs])
        check("restricted_environment_inherited",env_ok,env_detail); report["runtime_env"]=env_detail; report["runtime_executables"]=procs
    try:
        # UI/static/offline
        s,body,t_ui,_=http("GET",base+"/"); html=body.decode("utf-8","replace"); check("ui_index_served",s==200 and "AFM TRIAD" in html and "SIMULATE" in html and "ASSESS" in html and "RECONSTRUCT" in html,f"bytes={len(body)}")
        assets_ok=True; asset_details={}
        for rel in ["static/style.css","static/app.js","assets/research_examples/fig05_corruption_response.png","assets/research_examples/fig08_success_failure_cases.png"]:
            sa,ba,ta,_=http("GET",base+"/"+rel); assets_ok &= (sa==200 and len(ba)>500); asset_details[rel]=[sa,len(ba)]
        check("ui_static_assets_served",assets_ok,asset_details)
        ext_hits=[]
        for label,txt in [("index.html",html)]+[("static/"+rel,(out/"x").read_text() if False else http("GET",base+"/static/"+rel)[1].decode("utf-8","replace")) for rel in ["style.css","app.js"]]:
            for token in ["http://","https://","//cdn","fonts.googleapis","unpkg","jsdelivr"]:
                if token in txt: ext_hits.append((label,token))
        check("offline_ui_no_external_resource_urls",len(ext_hits)==0,ext_hits)
        s,defaults,t_def=jget(base+"/api/defaults"); report["timings"]["api_defaults_s"]=round(t_def,4); check("api_defaults",s==200 and defaults.get("ok") and defaults.get("demo_curves")==48,defs:=str(defaults)[:250])
        # SIMULATE nominal
        t=time.perf_counter(); s,js,t_sim=jpost(base+"/api/simulate",{"programme":"nominal"},timeout=180); t_sim_nom=time.perf_counter()-t
        report["timings"]["simulate_nominal_s"]=round(t_sim_nom,3)
        sm=js.get("summary",{}) if isinstance(js,dict) else {}
        check("simulate_nominal_runs",s==200 and js.get("ok") is True,f"module={js.get('module')} summary={sm}")
        check("simulate_nominal_numerical_consistency_peak_dx",close(sm.get("peak_abs_dx_um"),0.2140126159237477,1e-6),sm.get("peak_abs_dx_um"))
        check("simulate_nominal_numerical_consistency_hold_dz",close(sm.get("dz_change_during_hold_nm"),56.812440015938904,1e-4),sm.get("dz_change_during_hold_nm"))
        check("simulate_nominal_numerical_consistency_peak_dz",close(sm.get("peak_abs_dz_nm"),166.991937647326,1e-4),sm.get("peak_abs_dz_nm"))
        figs=js.get("figures",{}); check("simulate_four_figures_base64_png",all(k in figs and str(figs[k]).startswith("data:image/png;base64,") for k in ["thermal","displacement","maps","comparison"]),list(figs.keys()))
        for k,v in figs.items():
            if str(v).startswith("data:image/png;base64,"): (exports/f"simulate_{k}.png").write_bytes(base64.b64decode(v.split(",",1)[1]))
        znames=save_zip_b64(js.get("export_zip_b64"),exports/"simulate_nominal_export"); report["simulate_nominal_export_files"]=znames
        check("simulate_export_zip_valid_and_numeric",set(["simulation_timeseries.csv","virtual_sensors.csv","summary.json"]).issubset(znames) and (exports/"simulate_nominal_export"/"simulation_timeseries.csv").exists(),znames)
        # heldout/custom
        s,jh,_=jpost(base+"/api/simulate",{"programme":"heldout"},timeout=180); check("simulate_heldout_runs",s==200 and jh.get("ok") is True,f"summary={jh.get('summary')}"); save_zip_b64(jh.get("export_zip_b64"),exports/"simulate_heldout_export")
        s,jc,_=jpost(base+"/api/simulate",{"programme":"custom","heating_rate_C_per_min":6.0,"hold_temperature_C":37.0,"hold_duration_s":300,"cooling_rate_C_per_min":3.0},timeout=180); check("simulate_custom_programme_changes_output",s==200 and jc.get("ok") is True and abs(float(jc["summary"]["peak_abs_dx_um"])-float(sm.get("peak_abs_dx_um",0)))>1e-4,f"custom peak dx={jc.get('summary',{}).get('peak_abs_dx_um')} nominal={sm.get('peak_abs_dx_um')}")
        save_zip_b64(jc.get("export_zip_b64"),exports/"simulate_custom_export")
        # ASSESS demo clean + corrupted
        s,ja,t_assess=jpost(base+"/api/assess",{"source":"demo","demo_variant":"clean"},timeout=180); report["timings"]["assess_demo_clean_s"]=round(t_assess,3); sa=ja.get("summary",{}) if isinstance(ja,dict) else {}
        check("assess_demo_clean_runs",s==200 and ja.get("ok") is True,f"score={sa.get('score')} status={sa.get('status')}")
        check("assess_clean_score_matches_standalone",close(sa.get("score"),79.9360175915376,0.01/79.936),sa.get("score"))
        check("assess_subscores_and_indicators",all(k in sa.get("subscores",{}) for k in ["detail","noise","line","consistency"]) and len(ja.get("indicators",{}))>=8,list(sa.get("subscores",{}).keys()))
        for k,v in (ja.get("figures") or {}).items():
            if str(v).startswith("data:image/png;base64,"): (exports/f"assess_demo_{k}.png").write_bytes(base64.b64decode(v.split(",",1)[1]))
        znames=save_zip_b64(ja.get("export_zip_b64"),exports/"assess_demo_clean_export"); report["assess_demo_export_files"]=znames
        check("assess_export_zip_valid", "quality_indicators.csv" in znames and "assessment_summary.json" in znames,znames)
        s,jsp,_=jpost(base+"/api/assess",{"source":"demo","demo_variant":"spikes"},timeout=180); check("assess_corrupted_spikes_score_drops",s==200 and jsp.get("ok") is True and float(jsp["summary"]["score"])<float(sa["score"]),f"spikes={jsp.get('summary',{}).get('score')} clean={sa.get('score')}")
        variants={}
        for variant in ["noise","row_offsets","blur"]:
            sv,jv,_=jpost(base+"/api/assess",{"source":"demo","demo_variant":variant},timeout=180); variants[variant]={"http":sv,"ok":jv.get("ok"),"score":(jv.get("summary") or {}).get("score")}; save_zip_b64(jv.get("export_zip_b64"),exports/f"assess_demo_{variant}_export")
        report["assess_demo_variants"]=variants; check("assess_demo_all_variants_run",all(v["http"]==200 and v["ok"] for v in variants.values()),variants)
        # ASSESS real uploaded NHF from authorized local challenge 1.12 dataset
        if not args.skip_real_uploads:
            f12=Path(r"G:\michack-afm\datasets\1.12\Albert_A_1.nhf")
            try:
                t_up=time.perf_counter(); b64=base64.b64encode(f12.read_bytes()).decode(); s,ju,t_real=jpost(base+"/api/assess",{"source":"nhf_upload","filename":f12.name,"file_base64":b64},timeout=300); t_real_up=time.perf_counter()-t_up
                su=ju.get("summary",{}) if isinstance(ju,dict) else {}
                report["timings"]["assess_real_nhf_upload_roundtrip_s"]=round(t_real_up,3); report["assess_real_nhf"]={"file":str(f12),"bytes":f12.stat().st_size,"sha256":sha_bytes(f12.read_bytes()),"http":s,"ok":ju.get("ok"),"summary":su}
                check("assess_real_challenge_1_12_nhf_upload_runs",s==200 and ju.get("ok") is True and su.get("status")=="User-supplied NHF file" and su.get("score") is not None,f"score={su.get('score')} subscores={su.get('subscores')} warnings={su.get('warnings')} elapsed={t_real_up:.2f}s")
                for k,v in (ju.get("figures") or {}).items():
                    if str(v).startswith("data:image/png;base64,"): (exports/f"assess_real_{k}.png").write_bytes(base64.b64decode(v.split(",",1)[1]))
                znames=save_zip_b64(ju.get("export_zip_b64"),exports/"assess_real_Albert_A_1_export"); report["assess_real_export_files"]=znames
                check("assess_real_nhf_export_includes_metadata_and_indicators","nhf_metadata.json" in znames and "quality_indicators.csv" in znames,znames)
                (exports/"assess_real_Albert_A_1_summary.json").write_text(json.dumps({"file":str(f12),"sha256":sha_bytes(f12.read_bytes()),"summary":su,"indicators":ju.get("indicators"),"baselines":ju.get("baselines")},indent=2),encoding="utf-8")
            except Exception as ex:
                check("assess_real_challenge_1_12_nhf_upload_runs",False,f"{type(ex).__name__}: {ex}")
        # RECONSTRUCT demo default
        s,jr,t_recon=jpost(base+"/api/reconstruct",{"source":"demo","fraction":0.1,"mask":"uniform","method":"pca","curve_index":0},timeout=180); report["timings"]["reconstruct_demo_default_s"]=round(t_recon,3); sc=jr.get("selected_curve",{}) if isinstance(jr,dict) else {}
        check("reconstruct_demo_default_runs",s==200 and jr.get("ok") is True,json.dumps(sc)[:400])
        check("reconstruct_numerical_consistency_rmse",close(sc.get("rmse_nN"),0.0542,0.002/0.0542),sc.get("rmse_nN"))
        check("reconstruct_numerical_consistency_peak_err",close(sc.get("peak_abs_err_nN"),0.0277,0.002/0.0277),sc.get("peak_abs_err_nN"))
        for k,v in (jr.get("figures") or {}).items():
            if str(v).startswith("data:image/png;base64,"): (exports/f"reconstruct_demo_{k}.png").write_bytes(base64.b64decode(v.split(",",1)[1]))
        znames=save_zip_b64(jr.get("export_zip_b64"),exports/"reconstruct_demo_default_export"); report["reconstruct_demo_export_files"]=znames
        check("reconstruct_export_zip_valid", "reconstructed_curve.csv" in znames and "all_methods_comparison.csv" in znames,znames)
        s,jr2,_=jpost(base+"/api/reconstruct",{"source":"demo","fraction":0.05,"mask":"importance","method":"pchip","curve_index":5},timeout=180); check("reconstruct_other_settings_work",s==200 and jr2.get("ok") is True and len(jr2.get("comparison",[]))==4 and len(jr2.get("data_size",[]))==5,f"comparison={len(jr2.get('comparison',[]))} size={len(jr2.get('data_size',[]))}")
        demo_methods={}
        for method in ["pca","pchip","cubic","linear"]:
            sm_,jm_,_=jpost(base+"/api/reconstruct",{"source":"demo","fraction":0.1,"mask":"uniform","method":method,"curve_index":3},timeout=180); demo_methods[method]={"http":sm_,"ok":jm_.get("ok") is True,"rmse_nN":(jm_.get("selected_curve") or {}).get("rmse_nN")}
        report["reconstruct_demo_methods"]=demo_methods; check("reconstruct_all_methods_run",all(v["http"]==200 and v["ok"] for v in demo_methods.values()),demo_methods)
        # RECONSTRUCT real uploaded NHF from authorized challenge 1.14 dataset
        if not args.skip_real_uploads:
            f14=sorted(Path(r"G:\michack-afm\datasets\1.14").glob("*.nhf"), key=lambda p:p.stat().st_size)[0]
            try:
                t_up=time.perf_counter(); b64=base64.b64encode(f14.read_bytes()).decode(); s,jru,t_real=jpost(base+"/api/reconstruct",{"source":"nhf_upload","filename":f14.name,"file_base64":b64,"fraction":0.1,"mask":"uniform","method":"pca","curve_index":0},timeout=420); t_real_up=time.perf_counter()-t_up
                scu=jru.get("selected_curve",{}) if isinstance(jru,dict) else {}; su=jru.get("summary",{}) if isinstance(jru,dict) else {}
                sess=jru.get("session",{}) if isinstance(jru,dict) else {}
                report["timings"]["reconstruct_real_nhf_upload_roundtrip_s"]=round(t_real_up,3); report["reconstruct_real_nhf"]={"file":str(f14),"bytes":f14.stat().st_size,"sha256":sha_bytes(f14.read_bytes()),"http":s,"ok":jru.get("ok"),"selected_curve":scu,"session":sess}
                check("reconstruct_real_challenge_1_14_nhf_upload_runs",s==200 and jru.get("ok") is True and scu.get("rmse_nN") is not None and sess.get("source")=="nhf_upload",f"rmse={scu.get('rmse_nN')} peak={scu.get('peak_abs_err_nN')} label={sess.get('label')} elapsed={t_real_up:.2f}s")
                for k,v in (jru.get("figures") or {}).items():
                    if str(v).startswith("data:image/png;base64,"): (exports/f"reconstruct_real_{k}.png").write_bytes(base64.b64decode(v.split(",",1)[1]))
                znames=save_zip_b64(jru.get("export_zip_b64"),exports/"reconstruct_real_nhf_export"); report["reconstruct_real_export_files"]=znames
                check("reconstruct_real_nhf_export_contains_curves","reconstructed_curve.csv" in znames and "all_methods_comparison.csv" in znames,znames)
                (exports/"reconstruct_real_summary.json").write_text(json.dumps({"file":str(f14),"sha256":sha_bytes(f14.read_bytes()),"selected_curve":scu,"summary":su},indent=2),encoding="utf-8")
            except Exception as ex:
                check("reconstruct_real_challenge_1_14_nhf_upload_runs",False,f"{type(ex).__name__}: {ex}")
        # validation errors and unknown route
        bad_cases=[("simulate",{"programme":"bogus"}),("simulate",{"programme":"custom","hold_temperature_C":10}),("assess",{"source":"nhf_upload","filename":"not_an_nhf.txt","file_base64":"aGVsbG8="}),("assess",{"source":"nhf_upload","filename":"fake.nhf","file_base64":"aGVsbG8="}),("reconstruct",{"source":"demo","fraction":0.33}),("reconstruct",{"source":"demo","curve_index":9999}),("reconstruct",{"source":"nhf_upload","filename":"bad.tif","file_base64":"aGVsbG8="})]
        all_bad=True; details=[]
        for ep,pl in bad_cases:
            rr,jj,_=jpost(base+"/api/"+ep,pl,timeout=60); okbad=(rr==400 and jj.get("ok") is False and bool(jj.get("error"))); all_bad &= okbad; details.append((ep,rr,jj.get("error","")[:100]))
        check("input_validation_and_graceful_unsupported_data",all_bad,details)
        rr,_,_,_=http("GET",base+"/nonexistent",None,10); check("unknown_route_404",rr==404,rr)
        procs=snapshot({proc.pid,int(info.get("pid",proc.pid))}); report["processes_after_workflow"]=procs
        report["resources"]={"rss_after_workflow_mb":round(sum(x["rss_mb"] for x in procs),1),"peak_working_set_tree_mb":round(sum(x["peak_working_set_mb"] for x in procs),1),"cpu_tree_after_workflow_s":round(sum(x["cpu_user_s"]+x["cpu_system_s"] for x in procs),2)}
        report["timings"]["total_workflow_s"]=round(launch_s+sum(v for k,v in report["timings"].items() if k!="cold_start_to_ready_s" and isinstance(v,(int,float))),3)
        report["connected"]={"base":base,"port":port}; (out/"connection.json").write_text(json.dumps(report["connected"],indent=2),encoding="utf-8")
    finally:
        report["finished_tests_at"]=now()
        if not args.keep_running:
            try: proc.terminate(); proc.wait(timeout=15)
            except Exception:
                try: proc.kill()
                except Exception: pass
            time.sleep(1.0); closed=False
            for _ in range(20):
                try:
                    with socket.create_connection((host,port),timeout=0.3): time.sleep(0.3)
                except OSError: closed=True; break
            report["cleanup"]={"port_closed":closed,"launcher_exit":proc.poll()}
        else: report["cleanup"]={"left_running":True}
        (out/"execution-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    ok=all(v["pass"] for v in report["checks"].values()); print("OVERALL","PASS" if ok else "FAIL",sum(1 for v in report["checks"].values() if v["pass"]),"/",len(report["checks"])); return 0 if ok else 1
if __name__=="__main__": raise SystemExit(main())

#!/usr/bin/env python3
"""METRIX Workbench actual-execution harness (Environment A dev / B isolated portable).

Performs real launch, dataset load, frozen-engine replay over all 12 ROIs, benchmark,
evaluation isolation, exports and resource sampling. Writes raw evidence to --out-dir.
Optionally leaves the server running for GUI interaction/evidence capture.
"""
from __future__ import annotations
import argparse, csv, hashlib, io, json, os, socket, subprocess, sys, time, urllib.error, urllib.request, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
import psutil

ICT = timezone(timedelta(hours=7))
def now(): return datetime.now(ICT).isoformat(timespec="seconds")
def sha_bytes(b): return hashlib.sha256(b).hexdigest()

def http(method, url, body=None, timeout=90):
    data = None; headers = {}
    if body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read(); return r.status, b, time.perf_counter() - t0, dict(r.headers)
    except urllib.error.HTTPError as e:
        b = e.read(); return e.code, b, time.perf_counter() - t0, dict(e.headers)

def jget(url, timeout=90):
    s, b, t, h = http("GET", url, None, timeout)
    return s, (json.loads(b.decode("utf-8")) if b else None), t
def jpost(url, obj=None, timeout=90):
    s, b, t, h = http("POST", url, obj, timeout)
    return s, (json.loads(b.decode("utf-8")) if b else None), t

def close(a, b, tol=1e-9):
    if a is None or b is None: return False
    a=float(a); b=float(b); return abs(a-b) <= tol*max(1.0, abs(a), abs(b))

def proc_tree(root):
    out=[]
    for x in psutil.process_iter(['pid','ppid']):
        try:
            if x.info['pid'] != root.pid and x.info['ppid'] != root.pid:
                continue
            with x.oneshot():
                mi=x.memory_info()
                out.append({"pid":x.pid,"ppid":x.info['ppid'],"name":x.name(),"exe":x.exe(),"cmd":" ".join(x.cmdline())[:500],"rss_mb":round(mi.rss/1e6,1),"peak_working_set_mb":round(getattr(mi,'peak_wset',mi.rss)/1e6,1),"cpu_user_s":round(x.cpu_times().user,2),"cpu_system_s":round(x.cpu_times().system,2)})
        except Exception:
            pass
    return out

def snapshot(proc):
    tr=proc_tree(proc.pid)
    return {"time":now(),"rss_total_mb":round(sum(x["rss_mb"] for x in tr),1),"peak_working_set_total_mb":round(sum(x["peak_working_set_mb"] for x in tr),1),"cpu_total_s":round(sum(x["cpu_user_s"]+x["cpu_system_s"] for x in tr),2),"processes":tr}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--mode",choices=["dev","isolated"],required=True)
    ap.add_argument("--port",type=int,required=True)
    ap.add_argument("--out-dir",required=True)
    ap.add_argument("--extracted",default=None)
    ap.add_argument("--keep-running",action="store_true")
    ap.add_argument("--refit",action="store_true")
    args=ap.parse_args()
    out=Path(args.out_dir); out.mkdir(parents=True,exist_ok=True)
    exports=out/"exports"; exports.mkdir(exist_ok=True)
    host="127.0.0.1"; base=f"http://{host}:{args.port}"
    report={"app":"METRIX","mode":args.mode,"started_at":now(),"host":host,"port":args.port,"checks":{},"timings":{},"process_samples":{}}
    def check(name, ok, detail=""):
        report["checks"][name]={"pass":bool(ok),"detail":str(detail)[:1200]}
        print(("PASS " if ok else "FAIL ")+name+(" | "+str(detail)[:240] if detail else ""),flush=True)
    # launch environment
    if args.mode=="dev":
        repo=Path(r"G:\michack3-wb")
        cmd=[r"C:\Python314\python.exe",str(repo/"workbench"/"serve.py"),"--host",host,"--port",str(args.port),"--data-dir",str(r"G:\michack3-work\data\processed"),"--results-dir",str(repo/"results")]
        if args.refit: cmd.append("--refit")
        env=os.environ.copy()
        env["METRIX_CACHE_DIR"]=str(out/"metrix_dev_cache")
        cwd=str(repo)
        report["cmd"]=cmd; report["cwd"]=cwd; report["runtime_note"]="Development Python 3.14 + repo workbench + repo results"
    else:
        if not args.extracted: raise SystemExit("--extracted required")
        ext=Path(args.extracted)
        exe=ext/"METRIX.exe"
        cmd=[str(exe),"--no-browser","--port",str(args.port)]
        # restricted process environment: no PYTHONPATH/PYTHONHOME/NODE_PATH/VIRTUAL_ENV, minimal PATH
        env={"SystemRoot":os.environ.get("SystemRoot",r"C:\Windows"),"WINDIR":os.environ.get("WINDIR",r"C:\Windows"),"TEMP":str(out/"tmp"),"TMP":str(out/"tmp"),"USERPROFILE":os.environ.get("USERPROFILE",""),"LOCALAPPDATA":str(out/"localappdata"),"APPDATA":str(out/"appdata"),"PATH":r"C:\Windows\System32;C:\Windows","NUMBER_OF_PROCESSORS":os.environ.get("NUMBER_OF_PROCESSORS","4"),"METRIX_CACHE_DIR":str(out/"fresh_portable_cache"),"HTTP_PROXY":"http://127.0.0.1:9","HTTPS_PROXY":"http://127.0.0.1:9","ALL_PROXY":"http://127.0.0.1:9","NO_PROXY":"127.0.0.1,localhost"}
        for d in ["tmp","localappdata","appdata"]: (out/d).mkdir(parents=True,exist_ok=True)
        cwd=str(ext)
        report["cmd"]=cmd; report["cwd"]=cwd; report["extracted"]=str(ext); report["restricted_path"]=env["PATH"]
        report["env_isolated"]={"PATH":env["PATH"],"PYTHONPATH":"<absent>","PYTHONHOME":"<absent>","NODE_PATH":"<absent>","VIRTUAL_ENV":"<absent>"}
    stdout_log=(out/"launch-stdout.log").open("w",encoding="utf-8",errors="replace")
    t_launch=time.perf_counter()
    proc=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=stdout_log,stderr=subprocess.STDOUT)
    report["launcher_pid"]=proc.pid
    health=None
    for _ in range(360):
        if proc.poll() is not None: break
        try:
            s,h,t=jget(base+"/api/health",timeout=3)
            if s==200 and h.get("status")=="ok" and h.get("engine_ready"):
                health=h; break
        except Exception: pass
        time.sleep(0.5)
    launch_s=round(time.perf_counter()-t_launch,3)
    report["timings"]["cold_start_to_ready_s"]=launch_s
    report["health"]=health
    check("application_launch_and_health", health is not None, f"cold_start={launch_s}s pid={proc.pid} exit={proc.poll()} health={health}")
    if health is None:
        report["failed_at"]=now(); (out/"execution-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        try: proc.kill()
        except Exception: pass
        return 2
    time.sleep(1.0)
    report["process_samples"]["after_ready"]=snapshot(proc)
    if args.mode=="isolated":
        # inspect actual executable paths and command lines in process tree
        tr=report["process_samples"]["after_ready"]["processes"]
        py=[x for x in tr if x["name"].lower()=="python.exe"]
        ext_lower=str(Path(args.extracted)).lower()
        bundled=all(p["exe"].lower().startswith(ext_lower) for p in py) and len(py)>=1
        check("bundled_runtime_executable_paths", bundled, [{"pid":p["pid"],"name":p["name"],"exe":p["exe"],"cmd":p["cmd"][:180]} for p in py])
        env_ok=False; env_detail={}
        try:
            e=psutil.Process(py[0]["pid"]).environ() if py else {}
            env_detail={k:e.get(k) for k in ["PATH","PYTHONPATH","PYTHONHOME","NODE_PATH","VIRTUAL_ENV","NO_PROXY"]}
            env_ok=(e.get("PATH")==r"C:\Windows\System32;C:\Windows" and not e.get("PYTHONPATH") and not e.get("PYTHONHOME") and not e.get("NODE_PATH") and not e.get("VIRTUAL_ENV"))
        except Exception as ex:
            env_detail={"error":str(ex)}
        check("restricted_environment_inherited", env_ok, env_detail)
        report["runtime_env"]=env_detail
        report["runtime_executables"]=[{"pid":p["pid"],"name":p["name"],"exe":p["exe"],"cmd":p["cmd"]} for p in tr]
    try:
        # dataset load
        t0=time.perf_counter(); s,rois,t_rois=jget(base+"/api/rois"); s2,meta,t_meta=jget(base+"/api/meta")
        report["timings"]["dataset_roi_list_s"]=round(t_rois,4); report["timings"]["api_meta_s"]=round(t_meta,4)
        roi_list=rois.get("rois",[]) if isinstance(rois,dict) else []
        check("dataset_loading_12_rois", s==200 and len(roi_list)==12 and meta.get("policy")=="METRIX_adaptive" and meta.get("threshold")==0.7, f"n_rois={len(roi_list)} policy={meta.get('policy')} threshold={meta.get('threshold')} engine={meta.get('engine_version')}")
        (out/"meta.json").write_text(json.dumps({"meta":meta,"rois_response":rois},indent=2),encoding="utf-8")
        # benchmark
        t0=time.perf_counter(); s,bench,t_bench=jget(base+"/api/benchmark",timeout=120)
        report["timings"]["benchmark_api_s"]=round(t_bench,4)
        kc=bench.get("key_checks",{}) if isinstance(bench,dict) else {}
        expected={"coverage":11/12,"n_accepted":11,"accepted_mae_macro_pp":8.200461334652372,"accepted_mae_pooled_pp":8.657853711735118,"all_region_mae_macro_pp":11.315175890922546,"total_cost_proxy_all_rois":20552089.6,"wrong_stop_fraction_of_all":0.5833333333333334,"wrong_stop_fraction_of_accepted":0.611111111111111}
        mism=[k for k,v in expected.items() if not close(kc.get(k),v,1e-8)]
        check("benchmark_numerical_consistency", s==200 and bench.get("available") is True and not mism and bench.get("retrospective") is True and bench.get("evaluation_only") is True and bench.get("crosscheck",{}).get("policies_summary_vs_rows_consistent") is True, f"mismatches={mism} key_checks={kc}")
        (exports/"benchmark.json").write_text(json.dumps(bench,indent=2),encoding="utf-8")
        # compare CSV sources from app
        s_csv,csv_bytes,t_csv,_=http("GET",base+"/api/benchmark/source/policies_summary.csv")
        (exports/"benchmark_policies_summary.csv").write_bytes(csv_bytes)
        check("benchmark_csv_export_source", s_csv==200 and b"METRIX_adaptive" in csv_bytes, f"bytes={len(csv_bytes)} sha={sha_bytes(csv_bytes)}")
        # replay all 12 ROIs step-by-step and compare frozen rows
        frozen_path=Path(cwd)/("results/v1_outer/rows.csv" if args.mode=="dev" else "application/results/v1_outer/rows.csv")
        with frozen_path.open(newline="",encoding="utf-8-sig") as fh:
            frozen={r["roi"]:r for r in csv.DictReader(fh) if r["policy"]=="METRIX_adaptive"}
        replay_results=[]; all_ok=True; t_replay=time.perf_counter()
        for roi,row in frozen.items():
            s,st,t0=jpost(base+"/api/replay/start",{"roi":roi})
            if s!=200: all_ok=False; replay_results.append({"roi":roi,"error":f"start http {s}"}); continue
            sid=st["session_id"]; steps=[]; pre_eval_code=None
            if sid:
                pe,_,_=jget(base+f"/api/evaluation/session/{sid}")
                pre_eval_code=pe
            guard=True
            for _ in range(8):
                if st.get("state")=="decided": break
                s,st,t0=jpost(base+f"/api/replay/{sid}/step")
                steps.append({"state":st.get("state"),"acquired":st.get("acquired")})
                if st.get("state")!="decided":
                    pe,_,_=jget(base+f"/api/evaluation/session/{sid}")
                    if pe!=409: guard=False
            dec=st.get("decision",{}) if isinstance(st,dict) else {}
            checks={"state":st.get("state")=="decided","action":dec.get("action")==("ACCEPT" if row["accepted"]=="True" else "ABSTAIN"),"reason":dec.get("reason")==row["reason"],"requested":";".join(dec.get("requested",[]))==row["requested"],"cost":close(st.get("cost",{}).get("cumulative_cost_proxy"),row["cost_proxy"],1e-9),"eval_guard_before_final":pre_eval_code==409 and guard,"distinct_acquired":st.get("acquired")==row["requested"].split(";")}
            if not all(checks.values()): all_ok=False
            replay_results.append({"roi":roi,"session_id":sid,"steps":steps,"state":st.get("state"),"decision":dec,"cost":st.get("cost",{}).get("cumulative_cost_proxy"),"acquired":st.get("acquired"),"checks":checks,"step_trace":st.get("trace")})
        t_replay_total=time.perf_counter()-t_replay
        report["timings"]["scientific_replay_all_12_s"]=round(t_replay_total,3)
        check("replay_all_12_vs_frozen_rows", all_ok and len(replay_results)==12, f"passed={sum(1 for r in replay_results if all(r.get('checks',{}).values()))}/12 elapsed={t_replay_total:.3f}s")
        (exports/"replay_all_12_states.json").write_text(json.dumps(replay_results,indent=2),encoding="utf-8")
        # detailed sequential flow on AsCast_Detail_Nital + exports
        s,st,t0=jpost(base+"/api/replay/start",{"roi":"AsCast_Detail_Nital"}); sid=st["session_id"]
        pre,_ ,_=jget(base+f"/api/evaluation/session/{sid}")
        step_states=[{"state":st.get("state"),"acquired":st.get("acquired"),"decision":st.get("decision")}]
        t_sci0=time.perf_counter()
        while st.get("state")!="decided":
            s,st,t0=jpost(base+f"/api/replay/{sid}/step"); step_states.append({"state":st.get("state"),"acquired":st.get("acquired"),"decision":st.get("decision"),"cost":st.get("cost",{}).get("cumulative_cost_proxy")})
        t_sci=time.perf_counter()-t_sci0
        check("sequential_replay_request_then_abstain", st.get("state")=="decided" and st["decision"].get("action")=="ABSTAIN" and st.get("acquired")==["bse_low","se_low","bse_high"], f"steps={len(step_states)-1} acquired={st.get('acquired')} action={st['decision'].get('action')} reason={st['decision'].get('reason')}")
        check("evaluation_blocked_before_final_decision", pre==409, f"http={pre} before={[x.get('state') for x in step_states[:2]]}")
        s_ev,ev,_=jget(base+f"/api/evaluation/session/{sid}")
        check("evaluation_after_final_opt_in", s_ev==200 and ev.get("session_check",{}).get("consistent_with_session_decision") is True, f"http={s_ev} consistent={ev.get('session_check',{}).get('consistent_with_session_decision')}")
        # images/masks/overlay and forbidden se_high
        png_ok=True
        for view in ("bse_low","se_low","bse_high"):
            si,bi,_,_=http("GET",base+f"/api/replay/{sid}/image/{view}.png"); png_ok &= (si==200 and bi[:8]==b"\x89PNG\r\n\x1a\n"); (exports/f"sem_{view}.png").write_bytes(bi)
        so,bo,_,_=http("GET",base+f"/api/replay/{sid}/overlay/bse_low.png"); (exports/"overlay_bse_low.png").write_bytes(bo)
        s_na,_,_,_=http("GET",base+f"/api/replay/{sid}/image/se_high.png")
        check("observed_images_mask_overlay_and_unacquired_guard", png_ok and so==200 and bo[:8]==b"\x89PNG\r\n\x1a\n" and s_na in (403,404,409), f"images={png_ok} overlay_http={so} se_high_http={s_na}")
        # exports timing
        t_exp=time.perf_counter()
        sj,bj,_,_=http("GET",base+f"/api/export/{sid}?format=json&include_evaluation=0"); ej=json.loads(bj.decode())
        se,be,_,_=http("GET",base+f"/api/export/{sid}?format=json&include_evaluation=1"); ee=json.loads(be.decode())
        sz,bz,_,_=http("GET",base+f"/api/export/{sid}?format=zip&include_evaluation=0")
        t_exp_total=time.perf_counter()-t_exp
        report["timings"]["report_exports_s"]=round(t_exp_total,4)
        (exports/"AsCast_Detail_Nital_observation.json").write_bytes(bj)
        (exports/"AsCast_Detail_Nital_evaluation.json").write_bytes(be)
        (exports/"AsCast_Detail_Nital_observation.zip").write_bytes(bz)
        znames=[]
        if sz==200:
            with zipfile.ZipFile(io.BytesIO(bz)) as z:
                znames=z.namelist()
                for n in znames:
                    # extract safely
                    target=(exports/"AsCast_Detail_Nital_export_extracted")/n
                    if not str(target.resolve()).startswith(str((exports/"AsCast_Detail_Nital_export_extracted").resolve())): continue
                    if n.endswith("/"): target.mkdir(parents=True,exist_ok=True)
                    else: target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(z.read(n))
        check("export_observation_json_no_eval_leak", sj==200 and ej.get("evaluation_included") is False and ej.get("evaluation_only") is None, f"bytes={len(bj)}")
        check("export_evaluation_json_opt_in", se==200 and ee.get("evaluation_included") is True, f"bytes={len(be)}")
        check("export_zip_contains_real_state_assets", sz==200 and any(n.endswith("manifest.json") for n in znames) and any(n.endswith("trace.csv") for n in znames) and any(n.endswith("roi_summary.csv") for n in znames) and any(n.endswith(".png") for n in znames), f"files={len(znames)} names={znames[:12]}")
        (exports/"export_zip_names.json").write_text(json.dumps(znames,indent=2),encoding="utf-8")
        report["workflow_breakdown"]={"sequence_states":[{"state":x.get("state"),"acquired":x.get("acquired"),"action":(x.get("decision") or {}).get('action') if isinstance(x.get('decision'),dict) else None,"cost":x.get("cost")} for x in step_states],"export_duration_s":round(t_exp_total,4),"export_zip_names":znames}
        # optional refit evidence: meta may carry model verification
        time.sleep(0.5)
        report["process_samples"]["after_workflow"]=snapshot(proc)
        tr_end=report["process_samples"]["after_workflow"]["processes"]
        report["resources"]={"rss_after_ready_mb":report["process_samples"]["after_ready"]["rss_total_mb"],"peak_working_set_after_ready_mb":report["process_samples"]["after_ready"]["peak_working_set_total_mb"],"rss_after_workflow_mb":report["process_samples"]["after_workflow"]["rss_total_mb"],"peak_working_set_after_workflow_mb":report["process_samples"]["after_workflow"]["peak_working_set_total_mb"],"cpu_tree_after_workflow_s":report["process_samples"]["after_workflow"].get("cpu_total_s",0)}
        report["timings"]["total_workflow_s"]=round(launch_s+report["timings"]["dataset_roi_list_s"]+report["timings"]["benchmark_api_s"]+t_replay_total+t_exp_total,3)
        report["connected"]={"base":base,"port":args.port,"pid":proc.pid}
        (out/"connection.json").write_text(json.dumps(report["connected"],indent=2),encoding="utf-8")
    finally:
        report["finished_tests_at"]=now()
        if not args.keep_running:
            try:
                proc.terminate(); proc.wait(timeout=15)
            except Exception:
                try: proc.kill()
                except Exception: pass
            time.sleep(1.0)
            closed=False
            for _ in range(20):
                try:
                    with socket.create_connection((host,args.port),timeout=0.3): time.sleep(0.3)
                except OSError: closed=True; break
            report["cleanup"]={"port_closed":closed,"launcher_exit":proc.poll()}
        else:
            report["cleanup"]={"left_running":True}
        (out/"execution-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    ok=all(v["pass"] for v in report["checks"].values())
    print("OVERALL", "PASS" if ok else "FAIL", sum(1 for v in report["checks"].values() if v["pass"]), "/", len(report["checks"]))
    return 0 if ok else 1

if __name__=="__main__":
    raise SystemExit(main())

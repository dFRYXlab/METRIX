"""Acceptance test for the extracted METRIX Windows x64 portable application.

Runs only against an EXTRACTED release folder (never the development repo), using the
bundled runtime via METRIX.exe. Uses Python stdlib from the test host; all scientific
computation is performed by the extracted application.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HOST = "127.0.0.1"
EXPECTED_PRIMARY = {
    "coverage": 11 / 12,
    "n_accepted": 11,
    "accepted_mae_macro_pp": 8.200461334652372,
    "accepted_mae_pooled_pp": 8.657853711735118,
    "all_region_mae_macro_pp": 11.315175890922546,
    "total_cost_proxy_all_rois": 20552089.6,
    "wrong_stop_fraction_of_all": 0.5833333333333334,
    "wrong_stop_fraction_of_accepted": 0.611111111111111,
}


def http(method: str, url: str, body=None, timeout=60):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def jget(url, timeout=60):
    s, b, _ = http("GET", url, None, timeout)
    return s, (json.loads(b.decode("utf-8")) if b else None)


def jpost(url, obj=None, timeout=60):
    s, b, _ = http("POST", url, obj, timeout)
    return s, (json.loads(b.decode("utf-8")) if b else None)


def close(a, b, tol=1e-6):
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(a)), abs(float(b)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extracted", required=True, help="Path to extracted METRIX folder containing METRIX.exe")
    ap.add_argument("--report", default=None)
    args = ap.parse_args()
    ext = Path(args.extracted).resolve()
    exe = ext / "METRIX.exe"
    if not exe.is_file():
        print("FAIL: METRIX.exe missing in", ext)
        return 2
    results = {}

    def record(name, ok, detail=""):
        results[name] = {"ok": bool(ok), "detail": str(detail)}
        print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail else ""))

    # 1/13/14/15 file presence, sizes, notices
    record("archive_extraction_layout", (ext / "runtime" / "python.exe").is_file() and (ext / "application" / "workbench" / "portable_app.py").is_file() and (ext / "data" / "processed" / "index.json").is_file(), str(ext))
    record("license_and_notices_present", (ext / "LICENSE").is_file() and (ext / "THIRD-PARTY-NOTICES.md").is_file() and (ext / "runtime" / "LICENSE.txt").is_file(), "")
    size_extracted_mb = round(sum(p.stat().st_size for p in ext.rglob("*") if p.is_file()) / 1e6, 1)
    record("extracted_size_measured", size_extracted_mb > 100, f"{size_extracted_mb} MB")

    # pick free port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        port = s.getsockname()[1]
    env = os.environ.copy()
    env.update({
        "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9",
        "ALL_PROXY": "http://127.0.0.1:9", "NO_PROXY": "127.0.0.1,localhost",
        "METRIX_DATA_DIR": str(ext / "data" / "processed"),
        "METRIX_RESULTS_DIR": str(ext / "application" / "results"),
        "METRIX_CACHE_DIR": str(ext.parent / "metrix_acceptance_cache"),
    })
    log_path = ext.parent / "metrix_acceptance_launch.log"
    proc = subprocess.Popen([str(exe), "--no-browser", "--port", str(port)], cwd=str(ext), env=env,
                            stdout=open(log_path, "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    base = f"http://{HOST}:{port}"
    t0 = time.time()
    health = None
    try:
        for _ in range(360):
            if proc.poll() is not None:
                break
            try:
                s, h = jget(base + "/api/health", timeout=3)
                if s == 200 and h.get("status") == "ok" and h.get("engine_ready"):
                    health = h
                    break
            except Exception:
                pass
            time.sleep(0.5)
        elapsed = round(time.time() - t0, 1)
        record("application_launch_and_init", health is not None, f"ready_in_{elapsed}s; exit={proc.poll()}; status={health.get('status') if health else None}")
        if health is None:
            raise RuntimeError("server did not become ready")
        record("scientific_assets_available", health.get("engine_ready") is True and health.get("benchmark_available") is True, f"engine_ready={health.get('engine_ready')} benchmark_available={health.get('benchmark_available')}")
        record("extracted_path_independence", str(ext) in health.get("data_dir", "") and "G:" not in health.get("data_dir", ""), health.get("data_dir"))
        # child runtime process is bundled python
        ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                             "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*portable_app.py*' -and $_.ExecutablePath -like '*\\runtime\\python.exe' } | Select-Object ProcessId,ExecutablePath,Name | ConvertTo-Json -Compress"],
                            capture_output=True, text=True, timeout=30)
        try:
            procs = json.loads(ps.stdout.strip() or "[]")
            if isinstance(procs, dict):
                procs = [procs]
        except Exception:
            procs = []
        record("bundled_runtime_child_process", len(procs) >= 1 and all(str(p.get("ExecutablePath", "")).lower().startswith(str(ext).lower()) for p in procs),
               str(procs[:2]))

        # meta
        s, meta = jget(base + "/api/meta")
        record("api_meta", s == 200 and meta.get("policy") == "METRIX_adaptive" and meta.get("threshold") == 0.7 and meta.get("dataset", {}).get("n_rois") == 12,
               f"policy={meta.get('policy')} threshold={meta.get('threshold')} rois={meta.get('dataset', {}).get('n_rois')} engine={meta.get('engine_version')}")
        s, rois = jget(base + "/api/rois")
        record("roi_browser_12_rois", s == 200 and len(rois.get("rois", [])) == 12, f"n={len(rois.get('rois', []))}")
        # static UI
        s, html, _ = http("GET", base + "/")
        html_s = html.decode("utf-8", "replace")
        record("static_ui_served", s == 200 and "METRIX" in html_s and "/static/" in html_s, f"bytes={len(html)}")
        # no external CDN links in served page
        record("offline_no_external_cdn_in_index", "http://" not in html_s.replace("http://127.0.0.1", "") and "https://" not in html_s, "")

        # benchmark consistency
        s, bench = jget(base + "/api/benchmark", timeout=60)
        kc = bench.get("key_checks", {})
        prim_ok = all(close(kc.get(k), v) for k, v in EXPECTED_PRIMARY.items() if k in kc)
        record("benchmark_numerical_consistency", s == 200 and bench.get("available") is True and prim_ok and bench.get("retrospective") is True and bench.get("evaluation_only") is True and bench.get("crosscheck", {}).get("policies_summary_vs_rows_consistent") is True,
               f"coverage={kc.get('coverage')} accepted_macro_mae={kc.get('accepted_mae_macro_pp')} accepted_pooled_mae={kc.get('accepted_mae_pooled_pp')} all_region={kc.get('all_region_mae_macro_pp')} cost={kc.get('total_cost_proxy_all_rois')}")

        # replay all 12 ROIs and compare frozen rows
        rows_path = ext / "application" / "results" / "v1_outer" / "rows.csv"
        with rows_path.open(newline="", encoding="utf-8-sig") as fh:
            frozen = {r["roi"]: r for r in csv.DictReader(fh) if r["policy"] == "METRIX_adaptive"}
        all_ok = True
        mismatches = []
        replay_states = {}
        for roi, row in frozen.items():
            s1, st = jpost(base + "/api/replay/full", {"roi": roi})
            if s1 != 200:
                all_ok = False; mismatches.append(f"{roi}:http{s1}"); continue
            replay_states[roi] = st
            dec = st["decision"]; cost = st["cost"]["cumulative_cost_proxy"]
            checks = {
                "state": st.get("state") == "decided",
                "action": dec.get("action") == ("ACCEPT" if row["accepted"] == "True" else "ABSTAIN"),
                "reason": dec.get("reason") == row["reason"],
                "requested": ";".join(dec.get("requested", [])) == row["requested"],
                "cost": abs(float(cost) - float(row["cost_proxy"])) < 1e-6,
            }
            if not all(checks.values()):
                all_ok = False
                mismatches.append(f"{roi}:{ {k:v for k,v in checks.items() if not v} }")
        record("replay_consistency_12_rois_vs_frozen_rows", all_ok and len(replay_states) == 12, f"checked={len(replay_states)} mismatches={mismatches[:4]}")

        # sequential replay + pre-decision evaluation guard + observation-only image access + export
        s, st = jpost(base + "/api/replay/start", {"roi": "AsCast_Detail_Nital"})
        sid = st["session_id"]
        s_eval_pre, _ = jget(base + f"/api/evaluation/session/{sid}")
        record("evaluation_requires_final_decision", s == 200 and s_eval_pre == 409, f"start={s} pre_eval={s_eval_pre}")
        steps = 0
        while st.get("state") != "decided" and steps < 6:
            s, st = jpost(base + f"/api/replay/{sid}/step")
            steps += 1
        record("sequential_replay_escalation_abstain", st.get("state") == "decided" and st["decision"].get("action") == "ABSTAIN" and st.get("acquired") == ["bse_low", "se_low", "bse_high"], f"steps={steps} acquired={st.get('acquired')} reason={st['decision'].get('reason')}")
        s, ev = jget(base + f"/api/evaluation/session/{sid}")
        record("evaluation_mode_after_decision", s == 200 and ev.get("session_check", {}).get("consistent_with_session_decision") is True, f"status={s} consistent={ev.get('session_check', {}).get('consistent_with_session_decision')}")
        # acquired observation PNGs
        png_ok = True
        for view in ("bse_low", "se_low", "bse_high"):
            s_img, b_img, _ = http("GET", base + f"/api/replay/{sid}/image/{view}.png")
            png_ok = png_ok and s_img == 200 and b_img[:8] == b"\x89PNG\r\n\x1a\n"
        s_ov, b_ov, _ = http("GET", base + f"/api/replay/{sid}/overlay/bse_low.png")
        s_na, _, _ = http("GET", base + f"/api/replay/{sid}/image/se_high.png")
        record("sem_image_mask_overlay_endpoints", png_ok and s_ov == 200 and b_ov[:8] == b"\x89PNG\r\n\x1a\n" and s_na in (403, 404, 409), f"images_ok={png_ok} overlay={s_ov} se_high={s_na}")
        # export JSON observation-mode (no eval) and ZIP
        s_j, b_j, _ = http("GET", base + f"/api/export/{sid}?format=json&include_evaluation=0")
        ej = json.loads(b_j.decode("utf-8"))
        record("export_json_actual_state", s_j == 200 and ej.get("evaluation_included") is False and ej.get("evaluation_only") is None, f"status={s_j} bytes={len(b_j)}")
        s_e, b_e, _ = http("GET", base + f"/api/export/{sid}?format=json&include_evaluation=1")
        ej2 = json.loads(b_e.decode("utf-8"))
        record("export_json_evaluation_opt_in", s_e == 200 and ej2.get("evaluation_included") is True, f"status={s_e}")
        s_z, b_z, _ = http("GET", base + f"/api/export/{sid}?format=zip&include_evaluation=0")
        z_ok = False; names = []
        if s_z == 200:
            with zipfile.ZipFile(io.BytesIO(b_z)) as z:
                names = z.namelist()
                z_ok = any(n.endswith("manifest.json") for n in names) and any(n.endswith("trace.csv") for n in names) and any(n.endswith("roi_summary.csv") for n in names)
        record("export_zip", s_z == 200 and z_ok, f"status={s_z} files={len(names)}")

        # benchmark source asset endpoint
        s_src, b_src, _ = http("GET", base + "/api/benchmark/source/policies_summary.csv")
        record("benchmark_source_artefact", s_src == 200 and b"METRIX_adaptive" in b_src, f"status={s_src} bytes={len(b_src)}")

        # clean shutdown: terminate launcher; job object must kill child and free port
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except Exception:
            proc.kill()
        closed = False
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                with socket.create_connection((HOST, port), timeout=0.5):
                    time.sleep(0.3)
            except OSError:
                closed = True
                break
        time.sleep(1.0)
        ps2 = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*portable_app.py*' -and $_.ExecutablePath -like '*\\runtime\\python.exe' } | Select-Object ProcessId | ConvertTo-Json -Compress"],
                             capture_output=True, text=True, timeout=30)
        leftover = ps2.stdout.strip()
        record("clean_process_shutdown", closed and leftover in ("", "[]", "null"), f"port_closed={closed} leftover={leftover or 'none'}")
    except Exception as exc:
        record("acceptance_harness_completed", False, f"{type(exc).__name__}: {exc}")
        try:
            proc.terminate()
        except Exception:
            pass
    finally:
        if proc.poll() is None:
            try:
                proc.kill()
            except Exception:
                pass
    ok = all(v["ok"] for v in results.values())
    print(f"OVERALL={'PASS' if ok else 'FAIL'} passed={sum(1 for v in results.values() if v['ok'])}/{len(results)}")
    if args.report:
        Path(args.report).write_text(json.dumps({"overall": "PASS" if ok else "FAIL", "checks": results, "extracted": str(ext), "port": port}, indent=2), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

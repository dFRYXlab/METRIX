import { spawn } from 'node:child_process';
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const base=process.argv[2]; const outDir=process.argv[3]; const app=process.argv[4]||'metrix';
fs.mkdirSync(outDir,{recursive:true});
const CHROME='C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const port=9400+Math.floor(Math.random()*300); const profile=fs.mkdtempSync(path.join(os.tmpdir(),'cdp_gui_'));
const chrome=spawn(CHROME,['--headless=new','--disable-gpu','--hide-scrollbars','--no-first-run','--no-default-browser-check','--disable-extensions','--disable-background-networking','--mute-audio','--force-device-scale-factor=1','--window-size=1920,1080',`--user-data-dir=${profile}`,`--remote-debugging-port=${port}`,'about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let target; for(let i=0;i<100;i++){try{const l=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); target=l.find(t=>t.type==='page'); if(target)break;}catch{} await sleep(250);} if(!target)throw new Error('no target');
const ws=new WebSocket(target.webSocketDebuggerUrl); await new Promise((res,rej)=>{ws.onopen=res;ws.onerror=rej;}); let seq=0; const pend=new Map(); ws.onmessage=ev=>{const m=JSON.parse(ev.data); if(m.id&&pend.has(m.id)){const p=pend.get(m.id);pend.delete(m.id);m.error?p.rej(new Error(JSON.stringify(m.error))):p.res(m.result);}}; const send=(method,params={})=>new Promise((res,rej)=>{const id=++seq;pend.set(id,{res,rej});ws.send(JSON.stringify({id,method,params}));});
const evaluate=async expr=>{const r=await send('Runtime.evaluate',{expression:expr,returnByValue:true,awaitPromise:true}); if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails)); return r.result.value;};
await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
const log=[];
async function shot(name){const s=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false}); const p=path.join(outDir,name); fs.writeFileSync(p,Buffer.from(s.data,'base64')); log.push({action:'screenshot',name,at:new Date().toISOString(),body:(await evaluate(`document.body.innerText.slice(0,380)`)).replace(/\s+/g,' ')}); console.log('SHOT',name);}
async function clickExpr(desc,expr,wait=1800){const r=await evaluate(expr); console.log('CLICK',desc,JSON.stringify(r)); log.push({action:'click',desc,result:r,at:new Date().toISOString()}); await sleep(wait);}
async function nav(url,wait=5000){await send('Page.navigate',{url}); await sleep(wait);}
const clickButtonByText=(text)=>`(()=>{const b=Array.from(document.querySelectorAll('button')).find(e=>e.offsetParent&&e.innerText.replace(/\\s+/g,' ').includes(${JSON.stringify(text)})); if(!b)return {found:false}; b.click(); return {found:true,text:b.innerText.trim(),id:b.id};})()`;
const stateSummary=`(()=>{const txt=document.body.innerText; const m=txt.match(/state:\\s*[^\\n]+/i); const d=txt.match(/decision:\\s*[^\\n]+/i); const c=txt.match(/cost proxy:\\s*[^\\n]+/i); return {state:m&&m[0],decision:d&&d[0],cost:c&&c[0],body:txt.slice(0,500).replace(/\\s+/g,' ')};})()`;
if(app==='metrix'){
  // 1 ready state at start (replay=ready should have BSE-low acquired and waiting)
  await nav(base+'/?roi=AsCast_Detail_Nital&replay=ready&tab=workbench',6000);
  log.push({action:'state',label:'after_ready',data:await evaluate(stateSummary)}); await shot('01_metrix_launch_replay_ready.png');
  // click Step (awaiting SE-low)
  await clickExpr('Step 1 (acquire SE-low)',`document.querySelector('#btn-step').click(); 'clicked'`,1800);
  log.push({action:'state',label:'after_step1',data:await evaluate(stateSummary)}); await shot('02_metrix_after_step_se_low_request.png');
  // click Step again (request BSE-high) if enabled
  const s1=await evaluate(`document.querySelector('#btn-step').disabled`);
  if(!s1){await clickExpr('Step 2 (request BSE-high)',`document.querySelector('#btn-step').click(); 'clicked'`,1800); log.push({action:'state',label:'after_step2',data:await evaluate(stateSummary)}); await shot('03_metrix_request_bse_high.png');}
  // click Step again to final abstain if enabled
  const s2=await evaluate(`document.querySelector('#btn-step').disabled`);
  if(!s2){await clickExpr('Step 3 (final decision)',`document.querySelector('#btn-step').click(); 'clicked'`,2000); log.push({action:'state',label:'after_step3',data:await evaluate(stateSummary)}); await shot('04_metrix_final_abstain_observation_mode.png');}
  // toggle evaluation mode after final
  await clickExpr('Evaluation mode toggle',`(()=>{const t=document.querySelector('#eval-toggle'); if(!t)return {found:false}; if(!t.checked)t.click(); return {found:true,checked:t.checked};})()`,2500);
  log.push({action:'state',label:'after_eval_toggle',data:await evaluate(stateSummary)}); await shot('05_metrix_evaluation_mode_after_decision.png');
  // benchmark tab
  await clickExpr('Benchmark tab',clickButtonByText('Benchmark'),2500); await shot('06_metrix_benchmark_top.png');
  await evaluate(`window.scrollTo(0, 850); 'scrolled'`); await sleep(800); await shot('07_metrix_benchmark_scrolled.png');
  await evaluate(`window.scrollTo(0, 0); 'top'`);
  // dataset tab
  await clickExpr('Dataset & ROIs tab',clickButtonByText('Dataset & ROIs'),2500); await shot('08_metrix_dataset_rois.png');
  // methods tab
  await clickExpr('Methods & disclosures tab',clickButtonByText('Methods & disclosures'),2500); await shot('09_metrix_methods_disclosures.png');
  // accepted ROI with zoom in/zoom out and overlay
  await nav(base+'/?roi=AsCast_Detail_Vilella&replay=full&tab=workbench',6000);
  log.push({action:'state',label:'accepted_vilella',data:await evaluate(stateSummary)}); await shot('10_metrix_accepted_vilella_overview.png');
  await clickExpr('Zoom in',`(()=>{const b=document.querySelector('#zoom-in'); if(!b)return {found:false}; b.click(); return {found:true};})()`,1200); await shot('11_metrix_accepted_vilella_zoomed.png');
  await clickExpr('Zoom reset',`(()=>{const b=document.querySelector('#zoom-reset'); if(!b)return {found:false}; b.click(); return {found:true};})()`,1000);
  // next ROI button
  await clickExpr('Next ROI',`(()=>{const b=document.querySelector('#btn-next-roi'); if(!b)return {found:false}; b.click(); return {found:true};})()`,2500); await shot('12_metrix_next_roi_interaction.png');
} else {
  // TRIAD: real UI module runs with actual screenshots
  await nav(base+'/',5000); await shot('01_triad_launch_simulate.png');
  const info=await evaluate(`(()=>({title:document.title,body:document.body.innerText.slice(0,1200),buttons:Array.from(document.querySelectorAll('button')).filter(e=>e.offsetParent).map(e=>({id:e.id,text:e.innerText.replace(/\\s+/g,' ').slice(0,60)}))}))()`);
  console.log(JSON.stringify(info,null,1)); log.push({action:'dom',info});
  await clickExpr('Run SIMULATE nominal',`(()=>{const b=document.querySelector('#sim_run'); if(!b)return {found:false}; b.click(); return {found:true};})()`,16000);
  log.push({action:'status',label:'simulate',data:await evaluate(`document.querySelector('#sim_status')?.innerText||''`)}); await shot('02_triad_simulate_completed.png');
  await evaluate(`window.scrollTo(0, 520); 'scrolled'`); await sleep(800); await shot('03_triad_simulate_results_scrolled.png'); await evaluate(`window.scrollTo(0,0); 'top'`);
  await clickExpr('Open ASSESS tab',`document.querySelector('[data-tab="assess"]').click(); 'clicked'`,1500); await shot('04_triad_assess_form.png');
  await clickExpr('Run ASSESS demo',`(()=>{const b=document.querySelector('#assess_run'); if(!b)return {found:false}; b.click(); return {found:true};})()`,5000);
  log.push({action:'status',label:'assess',data:await evaluate(`document.querySelector('#assess_status')?.innerText||''`)}); await shot('05_triad_assess_completed.png');
  await evaluate(`window.scrollTo(0, 520); 'scrolled'`); await sleep(800); await shot('06_triad_assess_results_scrolled.png'); await evaluate(`window.scrollTo(0,0); 'top'`);
  await clickExpr('Open RECONSTRUCT tab',`document.querySelector('[data-tab="reconstruct"]').click(); 'clicked'`,1500); await shot('07_triad_reconstruct_form.png');
  await clickExpr('Run RECONSTRUCT demo',`(()=>{const b=document.querySelector('#recon_run'); if(!b)return {found:false}; b.click(); return {found:true};})()`,6500);
  log.push({action:'status',label:'reconstruct',data:await evaluate(`document.querySelector('#recon_status')?.innerText||''`)}); await shot('08_triad_reconstruct_completed.png');
  await evaluate(`window.scrollTo(0, 520); 'scrolled'`); await sleep(800); await shot('09_triad_reconstruct_results_scrolled.png'); await evaluate(`window.scrollTo(0,0); 'top'`);
  await clickExpr('Open About & limitations tab',`document.querySelector('[data-tab="about"]').click(); 'clicked'`,1200); await shot('10_triad_about_limitations.png');
}
fs.writeFileSync(path.join(outDir,'gui-capture-log.json'),JSON.stringify(log,null,2));
console.log('DONE',path.join(outDir,'gui-capture-log.json'));
ws.close(); chrome.kill(); process.exit(0);

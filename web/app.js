"use strict";
const $ = selector=>document.querySelector(selector);
const main = $("#main"), modal = $("#modal");
const icons = {
  file:'<path d="M6 3h8l5 5v13H5V3z M14 3v6h5M9 13h6M9 17h4"/>',
  compare:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M12 4v16M7.5 11v5m9-8v8"/>',
  tune:'<path d="M4 7h5m4 0h7M4 17h9m4 0h3"/><circle cx="11" cy="7" r="2.4"/><circle cx="15" cy="17" r="2.4"/>',
  github:'<path fill="currentColor" stroke="none" d="M12 .8A11.4 11.4 0 0 0 8.4 23c.6.1.8-.2.8-.5v-2.2c-3.2.7-3.9-1.4-3.9-1.4-.5-1.4-1.3-1.7-1.3-1.7-1-.7.1-.7.1-.7 1.1.1 1.8 1.2 1.8 1.2 1 1.8 2.6 1.3 3.3 1 .1-.7.4-1.2.7-1.4-2.5-.3-5.2-1.3-5.2-5.7 0-1.3.5-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.2 1.2a11 11 0 0 1 5.8 0C17.2 5.1 18.2 5.4 18.2 5.4c.6 1.6.2 2.8.1 3.1.7.8 1.2 1.8 1.2 3.1 0 4.4-2.7 5.4-5.2 5.7.4.4.8 1.1.8 2.1v3.1c0 .3.2.6.8.5A11.4 11.4 0 0 0 12 .8"/>',
  arrow:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
  close:'<path d="m6 6 12 12M6 18 18 6"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  lock:'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 4v3"/>',
  upload:'<path d="M4 15v5h16v-5M12 16V3m-5 5 5-5 5 5"/>',
  download:'<path d="M4 16v4h16v-4m-8-2V3m-5 6 5 5 5-5"/>',
  check:'<path d="m4 12 5 5L20 6"/>',
  model:'<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10"/>',
  year:'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18"/>',
  search:'<circle cx="10" cy="10" r="7"/><path d="m15.5 15.5 5 5"/>',
  sample:'<path d="M16 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-5-5v5h5M8 17v-3m4 3v-6m4 6v-4"/>'
};
function ic(name) {return '<svg viewBox="0 0 24 24" class="ic" aria-hidden="true">'+icons[name]+'</svg>';}
document.querySelectorAll("[data-i]").forEach(elem=>elem.outerHTML=ic(elem.dataset.i));
const esc = value=>String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const labels={supported:"Supported",conflict:"Conflict",insufficient:"Insufficient",U:"Up",D:"Down",F:"Flat",X:"Unclear"};
const names={local:"Local keywords","gpt-6-luna":"GPT-6 Luna","deepseek-flash":"DeepSeek Flash",custom:"Custom API"};
const options=(opts,value)=>Object.entries(opts).map(([k,v])=>`<option value="${esc(k)}" ${k===String(value)?"selected":""}>${esc(v)}</option>`).join("");
const badge=v=>`<span class="badge ${v}">${labels[v]}</span>`;
const select=(name,icon,opts,value)=>`<div class="select">${ic(icon)}<select id="${name}">${options(opts,value)}</select>${ic("down")}</div>`;
const target=r=>FP.targets[r.target][1];
const value=s=>s.replace(/\B(?=(\d{3})+(?!\d))/g,",");
const notice=msg=>{ $("#status").textContent=msg; clearTimeout(notice.timer); notice.timer=setTimeout(()=>$("#status").textContent="",4500); };
const heading=(title,sub)=>`<section class="intro"><h1>${title}</h1><p>${sub}</p></section>`;
const summary=(key)=>{
  const n=FP.samples.filter(r=>verdict(r[key],r.table)===r.reference).length;
  return {n,percent:(100*n/FP.samples.length).toFixed(1)};
};
function chart(){
  return ["luna","flash"].map((k,i)=>{
    const s=summary(k);
    return `<div class="chartrow"><span>${i?"DeepSeek Flash":"GPT-6 Luna"}</span><div class="track"><div style="width:${s.percent}%"></div></div><b>${s.percent}%</b></div>`;
  }).join("");
}
const paper=`<svg width="122" height="84" viewBox="0 0 122 84" aria-hidden="true">
<g fill="#ffe9eb" stroke="#efb4bc"><rect x="30" y="12" width="48" height="62" rx="6" transform="rotate(-14 54 43)"/>
<rect x="47" y="12" width="48" height="62" rx="6" transform="rotate(14 71 43)"/></g>
<path d="M40 5h28l15 15v49q0 6-6 6H40q-6 0-6-6V11q0-6 6-6" fill="#fff" stroke="#de7b89" stroke-width="1.6"/>
<path d="M68 5v11q0 4 4 4h11" fill="#ffedf0" stroke="#de7b89" stroke-width="1.6"/>
<path d="M44 26h15m-15 7h28M44 40h28m-28 7h20" stroke="#dfdbdf" stroke-linecap="round" stroke-width="3"/>
<rect x="27" y="51" width="35" height="18" rx="4" fill="#c61b33"/><text x="44" y="64" font-size="11" fill="white" text-anchor="middle" font-weight="700">PDF</text>
<circle cx="85" cy="59" r="16" fill="#d81d39" stroke="#fff" stroke-width="2.5"/><path d="M85 66V52m-6 6 6-6 6 6" stroke="white" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
let report=null, selection="local", cfg=null, running=null, busy=false, result=null, scanID=0;
const years = Object.fromEntries(Array.from({length:40},(_,i)=>[new Date().getFullYear()-i,new Date().getFullYear()-i]));
function yearsList(value) {
  return `<div class="select">${ic("year")}<select id="fy"><option value="">Auto-detect</option>${Object.keys(years).reverse().map(y=>`<option ${Number(y)===value?"selected":""}>${y}</option>`).join("")}</select>${ic("down")}</div>`;
}
let year=null;
function workspace() {
  main.innerHTML=heading("Annual report review","Check management explanations against the numbers in the financial statements.")+`
  <div class="workspace">
    <section class="card upload"><h2>${ic("file")}Annual report</h2>
    <input type="file" accept=".pdf,application/pdf" id="pdf" hidden>
    <div id="filearea"></div>
    <p class="footnote">${ic("lock")} Your PDF stays in this browser.</p></section>
    <section class="card settings"><h2>${ic("tune")}Review settings</h2>
    <label for="model">Review method</label>${select("model","model",names,selection)}
    <div id="hint"></div>
    <label for="fy">Fiscal year</label>${yearsList(year)}
    <button id="run" class="primary"></button></section>
  </div>
  <section class="benchmark"><div><div class="eyebrow"><i></i> Model comparison</div><h2>Two models, one benchmark</h2>
  <p>Explore 125 checks across 66 annual reports.</p><a href="#demo" class="explore">View model demo ${ic("arrow")}</a></div>
  <div class="chart"><div class="charttitle">Three-way accuracy</div>${chart()}</div></section>`;
  $("#model").onchange=e=>{
    selection=e.target.value; updateRun();
    if (selection!=="local" && selection!==cfg?.kind) settings(selection);
  };
  $("#fy").onchange=e=>year=Number(e.target.value)||null;
  $("#pdf").onchange=e=>{if(e.target.files[0]) scan(e.target.files[0]);};
  fileArea();
}
function updateRun(){
  if (!$("#run")) return;
  const local=selection==="local", ready=selection===cfg?.kind;
  $("#model").disabled=busy;$("#fy").disabled=busy;
  $("#hint").innerHTML=local?"Runs offline. No API key needed.":`<button class="link" id="setup">${ready?"Edit API settings":"Configure provider"} ↗</button>`;
  if ($("#setup")) $("#setup").onclick=()=>settings(selection);
  $("#run").innerHTML=(local?"Run review":ready?"Preview review":"Set up API")+" "+ic("arrow");
  $("#run").disabled=busy || Boolean(report && !report.rows.length);
  if (!local && !ready) $("#run").onclick=()=>settings(selection);
  else $("#run").onclick=()=>report?review():$("#pdf").click();
}
function fileArea(error="") {
  const area=$("#filearea");
  if (!area) return;
  if (!report) {
    area.innerHTML=`<button class="drop" id="choose">${paper}<strong>Drop your annual report here</strong>
      <span>Chinese-language PDF with selectable text · Up to 80 MB</span>
      <span class="browse">${ic("upload")}Choose PDF</span></button>
      ${error?`<p class="error" role="alert">${esc(error)}</p>`:""}
      <button class="link sample" id="sample">${ic("sample")}Try a sample report</button>`;
    const button=$("#choose");
    button.onclick=()=>$("#pdf").click();
    button.ondragover=e=>{e.preventDefault();button.classList.add("over");};
    button.ondragleave=()=>button.classList.remove("over");
    button.ondrop=e=>{e.preventDefault();button.classList.remove("over");if(e.dataTransfer.files[0])scan(e.dataTransfer.files[0]);};
    $("#sample").disabled=busy;$("#choose").disabled=busy;
    $("#sample").onclick=()=>{
      const pages=[["经营活动产生的现金流量净额同比增加，主要系购买商品、接受劳务支付的现金减少所致。"],
        ["合并现金流量表","单位：元","购买商品、接受劳务支付的现金 500.00 470.00","经营活动产生的现金流量净额 300.00 260.00"]];
      report={name:"Demo Factory · Fictional sample",pages:2,rows:extract(pages)};
      year=2025;workspace();
    };
  } else {
    const n=report.rows.length, matched=report.rows.filter(r=>r.table).length;
    area.innerHTML=`<div class="loaded"><div class="filename">${ic("file")}<strong>${esc(report.name)}</strong>
      <button class="icon" id="remove" aria-label="Remove report">${ic("close")}</button></div>
      <div class="counts"><div><strong>${report.pages}</strong>Pages</div><div><strong>${n}</strong>Checks</div><div><strong>${matched}</strong>Table matches</div></div>
      ${!n?'<p class="error">No matching Chinese explanations in the first 80 pages. Try a different text PDF.</p>':
        `<p>${matched<n?"Unmatched items will show as insufficient. ":""}Check the fiscal year and confirm the table lists current then prior year in yuan.</p>`}</div>
      <button class="link sample" id="replace">${ic("upload")}Choose another PDF</button>`;
    $("#remove").onclick=()=>{reset();workspace();};
    $("#replace").onclick=()=>$("#pdf").click();
  }
  updateRun();
}
function reset(){
  if (report?.url) URL.revokeObjectURL(report.url);
  report=null; year=null; result=null; scanID++; busy=false;
}
async function scan(file) {
  const selected=year;
  const keep=!report && selected;
  reset();
  const ticket=scanID;
  busy=true;
  $("#pdf").value="";
  $("#filearea").innerHTML='<div class="loaded center"><strong id="progress">Opening PDF…</strong><progress></progress></div>';
  updateRun();
  try {
    const pages=await readPDF(file,(n,total)=>{
      if(ticket!==scanID || !$("#progress")) return;
      $("#progress").textContent=`Reading page ${n} of ${total}`;
      $("progress").value=n/total;
    });
    if(ticket!==scanID) return;
    const guessed=normalize(pages.slice(0,3).flat().join("")).match(/((?:19|20)\d\d)年(?:年?度)?报告/);
    year=keep || (guessed && years[guessed[1]]) || null;
    report={name:file.name,rows:extract(pages),pages:pages.length,url:URL.createObjectURL(file)};
    busy=false;
    if ($("#filearea")) workspace();
  } catch(err) {
    if(ticket!==scanID) return;
    busy=false;
    fileArea(/^(Choose |No selectable|This file)/.test(err.message)?err.message:"Unable to read this PDF. Check that it is valid, unlocked and has selectable text.");
  }
}
function clearKey() {
  const field=$("#key");
  if (field) field.value="";
}
function closeDialog() {
  clearKey();
  modal.close();
}
function dialog(title,html) {
  modal.innerHTML=`<div class="dialogTitle"><h2 id="modalTitle">${title}</h2><button class="icon" id="close" aria-label="Close">${ic("close")}</button></div>${html}`;
  $("#close").onclick=closeDialog;
  modal.oncancel=clearKey;
  modal.onclose=()=>{if(!modal.open){clearKey(); modal.innerHTML="";}};
  modal.showModal();
  modal.scrollTop=0;
}
function settings(kind) {
  if (busy) return notice("Please wait for the current review.");
  const initial=kind || cfg?.kind || (selection==="local"?"deepseek-flash":selection);
  const {local,...providers}=names;
  dialog("API settings",`<p>Choose a provider and a budget. Enter a restricted API key only on the final preview for each run.</p>
    <form id="config" autocomplete="off"><label for="kind">Provider</label>${select("kind","model",providers,initial)}
    <div id="fields"></div>
    <label for="cap">Estimated spending limit per run (CNY)</label>
    <input type="number" id="cap" min="0.01" max="2" step="0.01" value="${cfg?.cap||1}" required>
    <p class="note">Up to ¥2 per run. Estimates depend on token rates. Use a restricted key and a service that permits browser requests.</p>
    <p class="error" role="alert" id="error"></p>
    <div class="actions"><button type="button" class="link" id="clear">Reset settings</button><button class="primary" type="submit">Use provider ${ic("check")}</button></div></form>`);
  function fields() {
    const type=$("#kind").value, prev=cfg?.kind===type ? cfg:null;
    $("#fields").innerHTML=type==="custom"?`
      <label for="base">HTTPS base URL</label><input type="url" required id="base" placeholder="https://gateway.example/v1">
      <label for="modelID">Model ID</label><input id="modelID" required placeholder="your-model-id" maxlength="200">
      <div class="pair">${["input","output"].map(k=>`<div><label for="${k}">${k==="input"?"Input":"Output"} ¥ / 1M tokens</label>
      <input id="${k}" type="number" required min="0.000001" max="1000000" step="any"></div>`).join("")}</div>`:
      `<p class="note">${FP.models[type].url}<br>Estimated input / output per million tokens　¥${FP.models[type].input} / ¥${FP.models[type].output}</p>`;
    if(type==="custom") {
      if (prev) for (const [id,k] of [["base","base"],["modelID","model"],["input","input"],["output","output"]]) $("#"+id).value=prev[k];
    }
    $("#error").textContent="";
  }
  fields();$("#kind").onchange=fields;
  $("#clear").onclick=()=>{cfg=null;selection="local";closeDialog();refreshSettings();notice("Using local keywords.");};
  $("#config").onsubmit=e=>{
    e.preventDefault();
    try {
      const k=$("#kind").value;
      const base=$("#base")?.value.trim();
      const provider=FP.models[k] || {url:endpoint(base),input:Number($("#input").value),output:Number($("#output").value)};
      const model=k==="custom"?$("#modelID").value.trim():k;
      if(!/^[a-zA-Z0-9][a-zA-Z0-9_.:/@-]{0,199}$/.test(model)) throw Error("Check your model ID.");
      if (/sk-[a-z0-9_-]{16,}/i.test(model+" "+provider.url)) throw Error("Keep API keys out of the model ID and URL.");
      cfg={...provider,kind:k,model,base,cap:Number($("#cap").value)};
      selection=k;closeDialog();
      refreshSettings();notice("Provider ready. No request sent.");
    } catch(err) {$("#error").textContent=err.message;}
  };
}
function refreshSettings(){
  $("#configure").classList.toggle("ready",!!cfg);
  if($("#model")) {$("#model").value=selection;updateRun();}
}
$("#configure").onclick=()=>settings();
function review() {
  if(!year){notice("Choose the fiscal year for this report.");$("#fy").focus();return;}
  result=null;
  if(selection==="local") {
    complete(report.rows.map(r=>keyword(mask(r.text))),"Local keywords");
    return;
  }
  if(window.top!==window.self) return notice("Open FinPeer directly in its own tab for cloud review.");
  if(!cfg || cfg.kind!==selection) return settings(selection);
  const active=report.rows.filter(r=>r.table);
  if(!active.length) {complete(report.rows.map(()=>"X"),"No comparable evidence · no API call");return;}
  const {jobs,reserve}=plan(active,cfg);
  const over=reserve>cfg.cap;
  dialog("Review before sending",`<p><b>${esc(cfg.model)}</b> · ${jobs.length} request(s)</p><div class="destination">${esc(cfg.url)}</div>
    <p>Estimated reservation <b>¥${reserve.toFixed(6)}</b> of ¥${cfg.cap.toFixed(2)}. Your provider sets the final charge.</p>
    <p>Only the instructions, target names and masked text below go to this endpoint with your key. Names may remain in the text.</p>
    <div class="preview">${active.map(r=>`<div><b>${target(r)}</b><p>${esc(mask(r.text))}</p></div>`).join("")}</div>
    <details><summary>System instructions</summary><p>${esc(FP.prompt)}</p></details>
    ${over?"":`<label for="key">API key for this run</label>
    <input type="password" id="key" required maxlength="2048" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="Paste a restricted provider key">
    <p class="privacy note">${ic("lock")}FinPeer sends the key directly to the provider above. It is never saved for another run or included in exports.</p>`}
    ${over?'<p class="error">Estimate exceeds your budget. No request sent.</p>':'<label class="consent"><input type="checkbox" id="agree"> I trust this endpoint and approve sending these excerpts and paying my provider.</label>'}
    <div class="actions"><button class="link" id="cancel">Cancel</button><button class="primary" disabled id="send">Send &amp; review ${ic("arrow")}</button></div>`);
  $("#cancel").onclick=closeDialog;
  if(over) return;
  const approved=()=>$("#agree").checked && /^[!-~]+$/.test($("#key").value.trim());
  $("#agree").onchange=$("#key").oninput=()=>$("#send").disabled=!approved();
  $("#send").onclick=async()=>{
    if(busy || !approved())return;
    const key=$("#key").value.trim();
    if (key.length>=8 && [cfg.url,cfg.model,...jobs.map(j=>j.request)].some(v=>v.includes(key))) {
      clearKey();
      $("#send").disabled=true;
      $("#key").placeholder="Remove the key from URL, model or text";
      return;
    }
    clearKey();
    busy=true;
    const control=new AbortController();
    running=control;
    modal.innerHTML='<h2 id="modalTitle">Review in progress</h2><p id="request"></p><progress></progress><button class="outline" id="stop">Stop review</button>';
    $("#stop").onclick=()=>control.abort();
    modal.oncancel=e=>{e.preventDefault();control.abort();};
    try {
      const response=await infer({jobs,reserve},cfg,key,(i,n)=>{
        $("#request").textContent=`Sending batch ${i} of ${n}`;
        $("dialog progress").value=(i-1)/n;
      },control.signal);
      if (control.signal.aborted) return;
      let n=0;
      modal.close();
      complete(report.rows.map(r=>r.table?response.codes[n++]:"X"),cfg.model,response.tokens);
    } catch(e) {
      const reason=control.signal.aborted?"Stopped.":e.name==="TimeoutError"?"Timed out.":
        e instanceof TypeError?"Request failed. Check your network and whether the provider allows this browser origin (CORS).":
        e instanceof ReviewError?e.message:"Invalid provider response.";
      modal.innerHTML=`<h2 id="modalTitle">Review interrupted</h2><p class="error">${esc(reason)}</p><p>Sent requests may be billable. No automatic retries.</p><button class="outline" id="dismiss">Close</button>`;
      $("#dismiss").onclick=()=>modal.close();
    } finally {busy=false;running=null;modal.oncancel=null;}
  };
}
function complete(codes,method,tokens=0) {
  result={method,tokens,year,filename:report.name,rows:report.rows.map((r,i)=>({...r,code:codes[i],verdict:verdict(codes[i],r.table)}))};
  location.hash="results";
}
function pageLink(n){
  return report.url?`<a href="${report.url}#page=${n}" target="_blank" rel="noopener">p. ${n} ↗</a>`:`p. ${n}`;
}
function results(){
  const {method,tokens,year,filename,rows}=result;
  main.innerHTML=`<div class="titlebar">${heading("Review results",esc(filename)+" · FY"+year+" · "+esc(method)+(tokens?" · "+tokens+" tokens":""))}
    <button class="outline" id="export">${ic("download")}Export JSON</button></div>
    <div class="actions"><a class="link" href="#review">← Review settings</a><button class="link" id="again">New report</button></div>
    <div class="filters" id="filters"></div>
    <p class="notice">${method==="Local keywords"?"The local baseline uses the first direction word and can misread causes. ":""}Check the cited pages, scope and wording before drawing conclusions. A conflict alone does not establish fraud.</p>
    <div id="cards"></div>`;
  $("#again").onclick=()=>{reset();location.hash="review";};
  $("#export").onclick=()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));
    a.download="finpeer-"+year+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
  };
  function draw(filter) {
    $("#filters").innerHTML=["all","conflict","supported","insufficient"].map(k=>`<button class="outline" aria-pressed="${filter===k}" data-filter="${k}">${labels[k]||"All checks"} <b>${rows.filter(r=>k==="all"||r.verdict===k).length}</b></button>`).join("");
    $("#filters").querySelectorAll("button").forEach(b=>b.onclick=()=>draw(b.dataset.filter));
    $("#cards").innerHTML=rows.filter(r=>filter==="all"||r.verdict===filter).map(r=>`
      <article class="card evidence"><div class="actions"><h2>${target(r)}</h2>${badge(r.verdict)}</div>
      <blockquote>${esc(r.text)}　${pageLink(r.page)}</blockquote>
      <div class="facts"><div>Statement<b>${labels[r.code]}</b></div>${r.evidence?`
      <div>FY${year-1} · CNY<b>${value(r.evidence.prior)}</b></div><div>FY${year} · CNY<b>${value(r.evidence.current)}</b></div>
      <div>Table ${pageLink(r.evidence.page)}<b>${labels[r.table]}</b></div>`:'<p>No unambiguous consolidated line found.</p>'}</div></article>`).join("") || '<p class="notice">No checks in this category.</p>';
  }
  draw("all");
}
function demo(){
  main.innerHTML=heading("Model demo","Replay two recorded API runs on the same 125 checks from 66 Chinese annual reports.")+`
  <div class="duo">${["luna","flash"].map((k,i)=>{
    const {percent,n}=summary(k);
    const flags=FP.samples.filter(r=>verdict(r[k],r.table)==="conflict");
    const tp=flags.filter(r=>r.reference==="conflict").length;
    return `<article class="card score"><h2><i class="dot"></i>${i?"DeepSeek Flash":"GPT-6 Luna"}</h2>
      <div><strong>${percent}%</strong> accuracy · ${n} / 125</div>
      <div class="track"><div style="width:${percent}%"></div></div>
      <span>${tp}/2 conflicts found</span><span>${flags.length-tp}/123 false alarms</span></article>`;
  }).join("")}</div>
  <p class="notice">No API calls. Predictions used masked Chinese text. The English paraphrases below came later. An assistant labeled just two conflicts, one with ambiguous scope. Accuracy covers three verdicts and does not measure fraud detection.</p>
  <section class="card tablecard"><div class="tabletools"><h2>Recorded checks <small id="total"></small></h2>
    <div class="search">${ic("search")}<input id="query" type="search" placeholder="Search text or metric" aria-label="Search checks"></div>
    <select id="filter" aria-label="Filter examples">${options({all:"All checks",different:"Models disagree",flag:"Reference conflicts",errors:"False alarms"},"all")}</select></div>
    <div class="scroll"><table><thead><tr><th>Statement &amp; metric</th><th>Table</th><th>GPT-6 Luna</th><th>DeepSeek Flash</th><th>Reference</th></tr></thead><tbody id="rows"></tbody></table></div></section>`;
  const ordered=FP.samples.slice().sort((a,b)=>Number(b.reference==="conflict")-Number(a.reference==="conflict")||Number(b.luna!==b.flash)-Number(a.luna!==a.flash));
  function draw(){
    const mode=$("#filter").value,q=$("#query").value.toLowerCase().trim();
    const data=ordered.filter(r=>(target(r)+" "+r.text+" "+r.id).toLowerCase().includes(q) &&
      (mode==="all" || mode==="different" && r.luna!==r.flash || mode==="flag" && r.reference==="conflict" ||
       mode==="errors" && r.reference!=="conflict" && [r.luna,r.flash].some(c=>verdict(c,r.table)==="conflict")));
    $("#total").textContent=data.length;
    $("#rows").innerHTML=data.map(r=>`<tr><td><b>${target(r)}</b><div>${esc(r.text)}</div></td><td>${labels[r.table]}</td>
      ${[r.luna,r.flash].map(c=>`<td>${badge(verdict(c,r.table))}<small>${labels[c]}</small></td>`).join("")}
      <td>${badge(r.reference)}</td></tr>`).join("")||'<tr><td colspan="5">No matching checks.</td></tr>';
  }
  $("#filter").onchange=draw;$("#query").oninput=draw;draw();
}
function route(){
  $("#status").textContent="";
  const showDemo=location.hash==="#demo";
  $("#reviewNav").classList.toggle("active",!showDemo);
  $("#demoNav").classList.toggle("active",showDemo);
  if(showDemo) demo();
  else if(location.hash==="#results" && result) results();
  else workspace();
  window.scrollTo(0,0);
}
window.addEventListener("hashchange",()=>{
  if (modal.open && !running) closeDialog();
  route();
});
window.addEventListener("pagehide",()=>{running?.abort();cfg=null;selection="local";closeDialog();modal.replaceChildren();});
window.addEventListener("pageshow",event=>{if(event.persisted){route();refreshSettings();}});
for(const name of ["drop","dragover"]) window.addEventListener(name,e=>e.preventDefault());
route();

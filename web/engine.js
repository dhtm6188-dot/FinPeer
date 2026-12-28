"use strict";
// This file also runs in Node against the Python reference fixtures.
const normalize = s => s.normalize("NFKC").replace(/\s+/g,"");
const cents = s => BigInt(s.replace(".", ""));
const delta = f => cents(f.current) - cents(f.prior);
const direction = f => !f ? null : delta(f)>0n ? "U" : delta(f)<0n ? "D" : "F";
const verdict = (code, table) => !table || code==="X" ? "insufficient" : code===table ? "supported" : "conflict";
const mask = s => s.replace(/\d[\d,.]*/g,"N");
function keyword(text) {
  const m = text.match(/增加|增长|提高|上升|增多|增幅|减少|降低|下降|下滑|缩减|持平|不变/);
  if (!m) return "X";
  return /持平|不变/.test(m[0]) ? "F" : /减少|降低|下降|下滑|缩减/.test(m[0]) ? "D" : "U";
}

function financials(pages) {
  let table, start;
  const rows = {}, facts = {};
  pages.forEach((lines, n) => {
    for (const line of lines) {
      const t = normalize(line);
      const head = t.match(/^(?:\d+、)?(合并|母公司)(资产负债表|利润表|现金流量表)$/);
      if (head) {
        table = head[1]==="合并" ? head[2] : null;
        start = n;
        continue;
      }
      if (!table || n-start>2) continue;
      if (/单位:(?:人民币)?(?:万元|千元|百万元|亿元|美元)/.test(t)) { table = null; continue; }
      for (const [k,pattern] of Object.entries(FP.lines)) {
        const expected = k==="revenue" ? "利润表" : ["inventory","receivables"].includes(k) ? "资产负债表" : "现金流量表";
        if (expected!==table || !new RegExp("^"+pattern).test(t)) continue;
        const amounts = line.match(/(?<![\d,])[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}(?![\d%])/g);
        if (amounts?.length!==2 || /[(（]\s*\d[\d,]*\.\d\d\s*[)）]/.test(line)) continue;
        const [current,prior] = amounts.map(s => s.replace(/,/g,"").replace("−","-"));
        (rows[k] ??= []).push({page:n+1,current,prior});
      }
    }
  });
  for (const [name, values] of Object.entries(rows)) if (values.length===1) facts[name] = values[0];
  if (facts.inflow && facts.outflow && facts.operating &&
      ["prior","current"].some(k => cents(facts.inflow[k])-cents(facts.outflow[k])!==cents(facts.operating[k]))) {
    for (const k of ["inflow","outflow","operating"]) delete facts[k];
  }
  return facts;
}

function extract(pages) {
  const facts = financials(pages), seen = new Set(), claims = [];
  const op = new RegExp(FP.patterns.operating);
  pages.slice(0,80).forEach((lines,n) => lines.forEach((line,j) => {
    if (!op.test(normalize(line))) return;
    const text = normalize(lines.slice(j,j+4).join("")).split(/[。；;]|投资活动|筹资活动|[2-9]、/)[0].replace(/^[（(0-9）)、.]*/,"");
    if (text.length<12 || text.length>200 || !/主要|所致|原因|系因|由于/.test(text) ||
        /净利润|是否|追溯调整|重大差异|立案|处罚|证监|调查|退市/.test(text) || !op.test(text)) return;
    for (const [target,pat] of Object.entries(FP.patterns)) {
      const key = target+"|"+text.replace(/[\d,.%+\-]+/g,"#");
      if (seen.has(key) || !new RegExp(pat).test(text)) continue;
      seen.add(key);
      const evidence = facts[target];
      claims.push({text,target,page:n+1,evidence,table:direction(evidence)});
    }
  }));
  return claims;
}

async function readPDF(file, progress) {
  if (file.size>80*1024*1024) throw Error("Choose a PDF up to 80 MB.");
  if (!(await file.slice(0,1024).text()).includes("%PDF-")) throw Error("This file does not look like a PDF.");
  const pdf = await import("./pdfjs/pdf.min.mjs");
  pdf.GlobalWorkerOptions.workerSrc = new URL("./pdfjs/pdf.worker.min.mjs",location.href).href;
  const task = pdf.getDocument({data:new Uint8Array(await file.arrayBuffer()), isEvalSupported:false,
    cMapUrl:new URL("./pdfjs/cmaps/",location.href).href, cMapPacked:true,
    standardFontDataUrl:new URL("./pdfjs/standard_fonts/",location.href).href});
  try {
    const doc = await task.promise;
    if (doc.numPages>800) throw Error("Choose a report of 800 pages or fewer.");
    const pages = [];
    for (let i=1; i<=doc.numPages; i++) {
      progress(i,doc.numPages);
      const page = await doc.getPage(i);
      const {items} = await page.getTextContent();
      const fragments = items.filter(t=>t.str?.trim()).map(t=>({x:t.transform[4],y:-t.transform[5],s:t.str.trim()}));
      const rows = [];
      for (const f of fragments.sort((a,b)=>a.y-b.y)) {
        if (!rows.length || f.y-rows.at(-1)[0].y>3.8) rows.push([]);
        rows.at(-1).push(f);
      }
      pages.push(rows.map(row=>row.sort((a,b)=>a.x-b.x).map(f=>f.s).join(" ")));
      page.cleanup();
    }
    if (!pages.some(p=>p.length)) throw Error("No selectable text found. Use a text PDF or apply OCR first.");
    return pages;
  } finally {
    await task.destroy();
  }
}

function endpoint(base) {
  let url;
  try { url = new URL(base); } catch { throw Error("Enter a valid HTTPS base URL."); }
  if (url.protocol!=="https:" || url.username || url.password || /[?#\\\s]/.test(base) ||
      /\/chat\/completions\/*$/.test(url.pathname)) throw Error("Use a trusted HTTPS base without credentials, query, fragment or /chat/completions.");
  return url.href.replace(/\/+$/,"")+"/chat/completions";
}
function plan(rows, cfg) {
  const jobs = [];
  let reserve = 0;
  for (let i=0;i<rows.length;i+=12) {
    const batch = rows.slice(i,i+12).map(r=>({"项目":FP.targets[r.target][0],"句子":mask(r.text)}));
    const limit = 96 + 12*batch.length;
    const body = {model:cfg.model,messages:[{role:"system",content:FP.prompt},{role:"user",content:JSON.stringify(batch)}],
      response_format:{type:"json_object"}};
    if (cfg.kind==="gpt-6-luna") Object.assign(body,{reasoning_effort:"none",max_completion_tokens:limit,store:false});
    else {
      Object.assign(body,{temperature:0,max_tokens:limit});
      if (cfg.kind==="deepseek-flash") body.thinking={type:"disabled"};
    }
    const request = JSON.stringify(body);
    const bound = new TextEncoder().encode(request).length+1024;
    reserve += Math.ceil(bound*cfg.input+limit*cfg.output);
    jobs.push({request,bound,limit,count:batch.length});
  }
  return {jobs,reserve:reserve/1e6};
}
// Only local, fixed messages may be shown in the UI. Never echo a response body.
class ReviewError extends Error {}
async function infer(prepared,cfg,key,progress,signal) {
  if (!key || !prepared.jobs.length || !(prepared.reserve>0 && prepared.reserve<=cfg.cap && cfg.cap<=2))
    throw new ReviewError("Check the key and the estimated budget before sending.");
  const codes = [];
  let tokens=0;
  for (const [i,job] of prepared.jobs.entries()) {
    progress(i+1,prepared.jobs.length);
    const response = await fetch(cfg.url,{method:"POST",redirect:"error",credentials:"omit",
      referrerPolicy:"no-referrer",cache:"no-store",signal:AbortSignal.any([signal,AbortSignal.timeout(100000)]),
      headers:{"Content-Type":"application/json",Authorization:"Bearer "+key},body:job.request});
    if (!response.ok) throw new ReviewError("Provider returned HTTP "+response.status+". Check your endpoint, key and quota.");
    const data = await response.json();
    if (typeof data?.model!=="string" || !(data.model===cfg.model || data.model.startsWith(cfg.model+"-")))
      throw new ReviewError("Unexpected model in response.");
    const usage = data.usage;
    if (![usage?.prompt_tokens,usage?.completion_tokens].every(x=>Number.isSafeInteger(x)&&x>=0) ||
        usage.prompt_tokens>job.bound || usage.completion_tokens>job.limit)
      throw new ReviewError("Invalid or unexpected token usage. Stopped.");
    tokens += usage.prompt_tokens+usage.completion_tokens;
    const content = JSON.parse(data.choices[0].message.content);
    if (Object.keys(content).length!==1 || !Array.isArray(content.answers) ||
        content.answers.length!==job.count || content.answers.some(x=>!["U","D","X","F"].includes(x)))
      throw new ReviewError("The returned direction codes did not match the questions.");
    codes.push(...content.answers);
  }
  return {codes,tokens};
}

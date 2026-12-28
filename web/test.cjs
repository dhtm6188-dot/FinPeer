const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const dir = process.argv[2];
const src = name => readFileSync(join(dir,name),"utf8");
const key = "ephemeral-test-only";
let calls = 0;
const sandbox = {URL,TextEncoder,AbortSignal,fetch:async (url,opts)=>{
  calls++;
  assert.equal(url,"https://gateway.example/v1/chat/completions");
  assert.equal(opts.redirect,"error");
  assert.equal(opts.credentials,"omit");
  assert.equal(opts.headers.Authorization,"Bearer "+key);
  assert.equal(opts.referrerPolicy,"no-referrer");
  assert.equal(opts.cache,"no-store");
  assert.ok(!opts.body.includes(key));
  assert.ok(!url.includes(key));
  return {ok:true,json:async ()=>({model:"reader",usage:{prompt_tokens:120,completion_tokens:8},
    choices:[{message:{content:JSON.stringify({answers:calls===1?["D","U"]:["unknown"]})}}]})};
}};
const {FP,extract,endpoint,verdict,plan,infer}=vm.runInNewContext(
  [src("data.js"),src("engine.js"),"({FP,extract,endpoint,verdict,plan,infer})"].join("\n"),sandbox);
assert.equal(FP.samples.length,125);
for(const [key,n] of [["luna",99],["flash",108]]) {
  assert.equal(FP.samples.filter(r=>verdict(r[key],r.table)===r.reference).length,n);
}
const text=["经营活动产生的现金流量净额增加10.45万元，主要系采购付款减少所致。"];
const lines=["合并现金流量表","单位：元","购买商品、接受劳务支付的现金 500.00 470.00",
  "经营活动产生的现金流量净额 300.00 260.00","母公司现金流量表","购买商品、接受劳务支付的现金 90.00 100.00"];
const rows=extract([text,lines]);
assert.equal(rows.length,2);
assert.equal(rows[0].target,"purchases");
assert.equal(rows[0].evidence.current,"500.00");
assert.equal(verdict("D",rows[0].table),"conflict");
assert.equal(verdict("X",rows[0].table),"insufficient");
assert.equal(verdict("U",rows[1].table),"supported");
for(const t of [[],lines.slice(4),["合并现金流量表","单位：万元",lines[2]],lines.slice(0,3).concat(lines[2])]){
  assert.equal(extract([text,t])[0].table,null);
}
for(const base of ["http://gateway.example","https://gateway.example?query","https://gateway.example/#fragment",
  "https://gateway.example/chat/completions"]) assert.throws(()=>endpoint(base));
const cfg={url:endpoint("https://gateway.example/v1/"),model:"reader",kind:"custom",input:2,output:8,cap:1};
const prepared=plan(rows,cfg);
assert.equal(prepared.jobs.length,1);
assert.equal(plan(Array(13).fill(rows[0]),cfg).jobs.length,2);
assert.doesNotMatch(prepared.jobs[0].request,/500\.00|10\.45|470\.00|evidence/);
for(const [key,model] of Object.entries(FP.models)) {
  const body=JSON.parse(plan(rows,{...model,kind:key,model:key}).jobs[0].request);
  if(key==="gpt-6-luna") assert.equal(body.store,false);
  else assert.equal(body.thinking.type,"disabled");
}
(async()=>{
  const run=c=>infer(prepared,c,key,()=>{},new AbortController().signal);
  await assert.rejects(run({...cfg,cap:0}));
  assert.equal(calls,0);
  await assert.rejects(infer(prepared,cfg,"",()=>{},new AbortController().signal));
  assert.equal(calls,0);
  const result=await run(cfg);
  assert.ok(!JSON.stringify(result).includes(key));
  assert.equal(result.codes.join(""),"DU");
  await assert.rejects(run(cfg));
  assert.equal(calls,2);
  console.log("Web engine and recorded demo checks passed.");
})().catch(e=>{console.error(e);process.exitCode=1;});

// Dependency-free DOM/canvas shim exercises runtime JS and filter interactions.
// This is not a visual browser test. CI can extend it with Playwright in a full browser.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const payload=html.match(/<script id="rail-data" type="application\/json">([\s\S]*?)<\/script>/)[1];
const script=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
class Fake {
  constructor(id){this.id=id;this.textContent="";this.innerHTML="";this.value="";this.dataset={};this.style={};this.events={};this.clientWidth=700;this.clientHeight=250;this.offsetWidth=700;this.hidden=false;this.classList={toggle(){}};this.parentElement=this;}
  add(x){if(!this.value)this.value=x.value}
  addEventListener(k,f){this.events[k]=f}
  setAttribute(){}removeAttribute(){}querySelectorAll(){return []}
  getBoundingClientRect(){return {left:0,width:700}}
  getContext(){return new Proxy({}, {get:(o,k)=>k==="createLinearGradient"?()=>({addColorStop(){}}):()=>{},set:()=>true})}
  click(){if(this.events.click)this.events.click()}
}
const elements={}; for(const m of html.matchAll(/id="([^"]+)"/g))elements[m[1]]=new Fake(m[1]);
elements['rail-data'].textContent=payload;
const nav=['overview','causes','quality'].map(x=>{let e=new Fake(x);e.dataset.page=x;return e});
const pages=['overview','causes','quality'].map(x=>elements[x]);
const doc={getElementById:i=>{assert.ok(elements[i],i);return elements[i]},querySelectorAll:s=>s==='.nav'?nav:s==='.page'?pages:[],createElement:i=>new Fake(i)};
vm.runInNewContext(script,{document:doc,Option:function(label,val){this.value=String(val);this.label=label},devicePixelRatio:1,requestAnimationFrame:f=>f(),addEventListener(){},print(){},Blob:global.Blob,URL:global.URL,setTimeout:f=>f(),console});
const data=JSON.parse(payload),format=n=>n.toLocaleString('en-IN'),sum=a=>a.reduce((s,r)=>s+r.accident_count,0),yrs=[...new Set(data.fact.map(x=>x.fy_start))].sort((a,b)=>a-b);
assert.equal(elements.total.textContent,format(sum(data.fact)));
const last=yrs.at(-1);elements.from.value=last;elements.from.events.change();
assert.equal(elements.total.textContent,format(sum(data.fact.filter(r=>r.fy_start===last))));
elements.cause.value='equipment';elements.cause.events.change();
assert.equal(elements.total.textContent,format(sum(data.fact.filter(r=>r.fy_start===last&&r.cause_key==='equipment'))));
nav[1].click();assert.equal(elements['page-title'].textContent,'Cause contribution analysis');
nav[2].click();assert.equal(elements['page-title'].textContent,'Data quality & reconciliation');
nav[0].click();elements.reset.click();assert.equal(elements.total.textContent,format(sum(data.fact)));
elements.download.click();
console.log('PASS: initial KPI; date and cause filters; 3 navigation pages; reset; download action. DOM shim only.');

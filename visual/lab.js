'use strict';
const L=window.PeerLedger,F=window.PeerFixtures;
const by=id=>document.getElementById(id);
const mk=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
const label=(x)=>x.replace(/_/g,' '), val=v=>v===null?'null':typeof v==='string'?v:Array.isArray(v)&&v.length===0?'None':JSON.stringify(v);
const COLORS={current:'#a9e7ad',conflict:'#ff9d99',blocked:'#ffd16f',stale:'#d3bcff',superseded:'#aab6bd'};
let example='installation',step=0,data=L.validate(F.examples.installation.ledger),selected='ab-common';
let analysis=L.evaluate(data);
const text={
 installation:[
 ['BEFORE','24 s recurrence · 2 feasible alignments','Light every 8 s, sound every 12 s. With the adjustable reveal cue, the plan contains 24 s / +6 and 48 s / +12 before the 60 s exclusive stop.','9 current records'],
 ['CONTRADICTION','Conclusion on HOLD','An incompatible 10 s light observation has arrived. Neither 8 nor 10 is preferred automatically. The 24 s recurrence and three downstream conclusions are blocked.','2 conflicting · 4 blocked'],
 ['CORRECTION','Four old conclusions are stale','The reviewer explicitly supersedes both earlier light observations with a corrected 10 s observation. Historical records remain visible. No new timing conclusion has been calculated yet.','2 superseded · 4 stale'],
 ['RECOMPUTED','60 s recurrence · no eligible positive alignment','The corrected 10 s light and 12 s sound periods first align at 60 s. Since the stop is exclusive, no positive light/sound/reveal alignment occurs before closure. The old plan remains stale.','7 current · 4 stale · 2 superseded']],
 inventory:[
 ['BEFORE','5 units available · allocate four','Inventory count 12 less 7 reserved gives five; four can be allocated.','4 current records'],
 ['CONTRADICTION','Allocation on HOLD','A conflicting 9-unit count arrives. The availability and downstream allocation are blocked pending explicit correction.','2 conflicting · 2 blocked'],
 ['CORRECTION','Two old conclusions are stale','The reviewer explicitly supersedes both counts by confirming nine. The old availability and allocation remain historical.','2 superseded · 2 stale'],
 ['RECOMPUTED','2 units available · cannot allocate four','Nine on hand minus seven reserved is two. The existing four-unit allocation is no longer supported.','4 current · 2 stale · 2 superseded']]
};
function setExample(name){example=name;step=0;data=L.validate(F.examples[name].ledger);selected=name==='installation'?'ab-common':'available';by('custom-error').textContent='';render();}
function next(n){try{if(example==='custom'||step!==n-1)throw Error('Choose the next step');data=F.step(example,data,n);step=n;selected=n===1?F.examples[example].conflict.id:n===2?F.examples[example].correction.id:example==='installation'?'ab-plan-revised':'allocation-revised';render();}catch(e){by('custom-error').textContent=e.message}}
function select(id){if(data.events.some(e=>e.id===id)){selected=id;renderGraph();renderInspector();}}
function btn(s,fn){const b=mk('button',s,'linkbtn');b.onclick=fn;return b}
function svg(tag,attrs){let n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,v);return n}
function drawEdges(){
 const graph=by('graph'),s=by('edges'),left=graph.getBoundingClientRect(),nodes=new Map([...graph.querySelectorAll('.node')].map(n=>[n.dataset.id,n.getBoundingClientRect()]));
 const w=graph.clientWidth,h=graph.clientHeight;if(!w||!h)return;
 s.replaceChildren();s.setAttribute('viewBox','0 0 '+w+' '+h);
 const defs=svg('defs',{});const m=svg('marker',{id:'linearrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:5,markerHeight:5,orient:'auto-start-reverse'});m.append(svg('path',{d:'M0 0 L10 5 L0 10 z',fill:'#83a49f'}));defs.append(m);s.append(defs);
 for(const e of data.events)for(const [refs,correction] of [[e.parents,false],[e.supersedes,true]])for(const p of refs){
  const a=nodes.get(p),b=nodes.get(e.id);if(!a||!b)continue;
  const x=a.x-left.x+a.width/2,y=a.bottom-left.y,xx=b.x-left.x+b.width/2,yy=b.top-left.y;
  const active=e.id===selected||p===selected;
  const d='M'+x+' '+y+' C'+x+' '+(y+(yy-y)/2)+','+xx+' '+(y+(yy-y)/2)+','+xx+' '+yy;
  s.append(svg('path',{d,fill:'none',stroke:correction?'#e5be71':'#83a49f','stroke-width':active?2.5:1.15,'stroke-opacity':active?.95:.4,...(correction?{'stroke-dasharray':'5 4'}:{}),'marker-end':'url(#linearrow)'}));
 }
}
function renderGraph(){
 const depths=new Map(),levels=new Map(),states=new Map(analysis.states.map(s=>[s.id,s]));
 for(const e of data.events){const ps=[...e.parents,...e.supersedes];const d=ps.length?1+Math.max(...ps.map(p=>depths.get(p))):0;depths.set(e.id,d);if(!levels.has(d))levels.set(d,[]);levels.get(d).push(e)}
 const container=by('layers');container.replaceChildren();
 for(const [depth,list]of [...levels].sort((a,b)=>a[0]-b[0])){
  const row=mk('div',undefined,'layer'),title=mk('div',depth===0?'Independent observations':'Relationship depth '+depth,'layerlabel');row.append(title);
  for(const e of list){const s=states.get(e.id),b=mk('button',undefined,'node '+s.status);b.dataset.id=e.id;b.setAttribute('aria-pressed',String(e.id===selected));b.setAttribute('aria-label',e.id+'; '+s.status+'; '+label(e.metric)+': '+val(e.value));b.append(mk('span',e.id+' · '+s.status,'sub'),mk('span',label(e.metric),'metric'),mk('span',val(e.value),'value'));b.onclick=()=>select(e.id);row.append(b)}
  container.append(row);
 }
 requestAnimationFrame(drawEdges);
}
function renderInspector(){
 const e=data.events.find(e=>e.id===selected)||data.events.at(-1);selected=e.id;const s=analysis.states.find(x=>x.id===e.id),box=by('inspector');box.replaceChildren();
 box.append(mk('div',e.kind+' · '+e.author,'meta'),mk('h3',label(e.metric)),mk('div',val(e.value),'value'),mk('div',s.status.toUpperCase(),'status '+s.status),mk('p',e.id+' · '+e.context+' · '+e.scope,'meta'));
 const why={current:'No blocking lineage condition found. This is not proof of factual correctness.',conflict:'Another active observation asserts a different value in the same context and metric. Resolve explicitly.',blocked:'An upstream observation is in unresolved conflict. Do not treat this result as current.',stale:'One or more inherited parents have been superseded. Recompute using current evidence.',superseded:'This historical record is explicitly superseded. It remains visible for audit.'};
 box.append(mk('p',why[s.status],'reason '+s.status));
 for(const [title,ids] of [['Depends on',e.parents],['Explicitly supersedes',e.supersedes],['Superseded by',s.supersededBy],['Conflicts with',s.conflictsWith],['Stale upstream',s.staleFrom],['Blocked upstream',s.blockedBy],['Informs',data.events.filter(d=>d.parents.includes(e.id)).map(d=>d.id)]]){
  if(ids.length){box.append(mk('h3',title));const row=mk('div',undefined,'rows');ids.forEach(id=>row.append(btn(id,()=>select(id))));box.append(row)}
 }
 const details=mk('details');details.append(mk('summary','Inspect exact draft event'),mk('pre',JSON.stringify(e,null,2)));box.append(details);
}
function render(){
 analysis=L.evaluate(data);
 by('installation').setAttribute('aria-pressed',String(example==='installation'));by('inventory').setAttribute('aria-pressed',String(example==='inventory'));
 for(const [n,id]of [[0,'conflict'],[1,'correct'],[2,'recompute']]){const b=by(id);b.disabled=example==='custom'||step!==n;b.classList.toggle('primary',!b.disabled);}
 by('reset').textContent=example==='custom'?'Reset to installation':'Reset';
 by('case-description').textContent=example==='installation'?'A 24-second shared recurrence was inherited in the recorded installation fixture. Introduce a new observation, correct the old claim, then recompute.':example==='inventory'?'Same engine, different domain: how many units are truly available for a new allocation?':'Custom ledger: append explicit events or corrections using the editor. No domain-specific calculation is inferred.';
 const res=by('result');res.dataset.phase=step===1?'conflict':step===2?'correction':'current';
 const t=example==='custom'?['CUSTOM LEDGER','Review the current lineage state','The checker only evaluates structure, conflicts and dependency status. Add a derivation yourself or use domain-specific code.',Object.entries(analysis.counts).map(([k,v])=>v+' '+k).join(' · ')]:text[example][step];
 by('result-label').textContent=t[0];by('result-title').textContent=t[1];by('result-desc').textContent=t[2];by('result-side').replaceChildren(mk('div',t[3],'meta'));
 by('legend').replaceChildren(...Object.entries(analysis.counts).map(([k,v])=>mk('span',v+' '+k,k)));
 if(!data.events.some(e=>e.id===selected))selected=data.events.at(-1).id;
 renderGraph();renderInspector();
}
by('installation').onclick=()=>setExample('installation');by('inventory').onclick=()=>setExample('inventory');
by('reset').onclick=()=>setExample(example==='custom'?'installation':example);
by('conflict').onclick=()=>next(1);by('correct').onclick=()=>next(2);by('recompute').onclick=()=>next(3);
function editError(fn){try{fn();by('custom-error').textContent=''}catch(e){by('custom-error').textContent=e.message}}
function parse(id){const v=by(id).value;if(v.length>100000)throw Error('Input exceeds 100 KB');return JSON.parse(v)}
by('append').onclick=()=>editError(()=>{const e=parse('event-input');data=L.append(data,[e]);example='custom';step=0;selected=e.id;by('ledger-input').value=JSON.stringify(data,null,2);render()});
by('load').onclick=()=>editError(()=>{data=L.validate(parse('ledger-input'));example='custom';step=0;selected=data.events.at(-1).id;render()});
by('copy-current').onclick=()=>{by('ledger-input').value=JSON.stringify(data,null,2);};
by('show-json').onclick=()=>{by('custom').open=true;by('ledger-input').value=JSON.stringify(data,null,2);by('custom').scrollIntoView({block:'start'});};
by('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'})),a=mk('a');a.href=url;a.download='peer-field-ledger.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)};
by('event-input').value=JSON.stringify({id:'new-observation',author:'Reviewer',context:'installation-F17',metric:'light_period_s',kind:'observation',value:10,scope:'shared',parents:[],supersedes:[]},null,2);
by('ledger-input').value=JSON.stringify(data,null,2);
by('baseline-receipt').textContent=JSON.stringify(window.FIELD.receipts['ab-common'],null,2);
new ResizeObserver(drawEdges).observe(by('graph'));render();

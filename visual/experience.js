'use strict';
(() => {
const L=window.PeerLedger,F=window.PeerFixtures,R=window.FIELD;
const $=id=>document.getElementById(id);
const example=F.examples.installation;
let data=L.validate(example.ledger), phase=0, depth='experience', selected='ab-common', activeKey='h';
let analysis=L.evaluate(data),generation=0,timers=[],frames=[];
const motionReduced=matchMedia('(prefers-reduced-motion: reduce)');
const stages=[
 {mode:'Recorded exchange · illustrated',head:'Knowledge moves.',sub:'Two observations form an insight. A third peer inherits it.',label:'Share & inherit',status:'Recorded transfer',title:'A shared rhythm emerges.',desc:"C receives the 24-second result, not A and B’s original observations.",button:'Introduce contradiction'},
 {mode:'Interactive correction · unsigned',head:'A contradiction arrives.',sub:'One new observation changes what the network can rely on.',label:'Contradict',status:'Conflict · conclusions blocked',title:'The old insight is now on hold.',desc:'8 s and 10 s disagree. Neither wins automatically.',button:'Apply explicit correction'},
 {mode:'Interactive correction · unsigned',head:'A correction propagates.',sub:'The old observations are preserved, not erased.',label:'Correct',status:'Correction · old results stale',title:'The earlier conclusions are stale.',desc:'The reviewer explicitly replaces both light observations with 10 s.',button:'Recompute'},
 {mode:'Interactive correction · unsigned',head:'The field reorganizes.',sub:'A new insight is derived; the original remains traceable.',label:'Recompute',status:'New derivation · unsigned',title:'A new recurrence emerges.',desc:'No positive alignment occurs before the exclusive stop at 60 s.',button:'Start again'}
];
function event(id){return data.events.find(e=>e.id===id)}
function state(id){return analysis.states.find(s=>s.id===id)}
const show=(e)=>Array.isArray(e.value)?(e.value.length?JSON.stringify(e.value):'None'):String(e.value)+(e.metric.endsWith('_s')?' s':'');
const friendly={'a-light':'Light observation','a-light-alt':'Conflicting light observation','a-light-confirmed':'Corrected light observation','b-sound':'Sound observation','ab-common':'Original recurrence','ab-common-revised':'Recomputed recurrence','c-reveal':'C’s reveal period','c-triple':'C’s triple recurrence','a-limit':'Exclusive stop','b-phase':'Phase range','ab-plan':'Original alignment plan','c-next':'C’s next shifted triple','ab-plan-revised':'Recomputed alignment plan'};
function mk(tag,t,cls){const e=document.createElement(tag);if(t!==undefined)e.textContent=t;if(cls)e.className=cls;return e}
function text(id,t){$(id).textContent=t}
function setDepth(next){depth=next;render();if(innerWidth<760)requestAnimationFrame(()=>(next==='experience'?$('field'):$('detail')).scrollIntoView({block:'start',behavior:'auto'}))}
function choose(key){activeKey=key;selected=key==='a'?(phase===0?'a-light':phase===1?'a-light-alt':'a-light-confirmed'):key==='b'?'b-sound':key==='h'?(phase===3?'ab-common-revised':'ab-common'):key==='old'?'ab-common':'c-triple';setDepth('understand')}
function chooseEvent(id){if(!event(id))return;selected=id;activeKey=id.startsWith('a-light')?'a':id==='b-sound'?'b':id.startsWith('c-')?'c':id==='ab-common'&&phase===3?'old':'h';render()}
function row(container,a,b,fn,href){const x=mk(href?'a':'button',undefined,'row');if(href)x.href=href;else x.onclick=fn;x.append(mk('span',a),mk('span',b));container.append(x)}
function detailJSON(container,title,value){const d=mk('details');d.append(mk('summary',title),mk('pre',JSON.stringify(value,null,2)));container.append(d)}
function download(){const blob=new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}),u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download='peer-field-ledger.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function inspect(){
 const box=$('detail-content');box.replaceChildren();$('detail').scrollTop=0;
 if(depth==='experience')return;
 const e=event(selected)||event('ab-common'),s=state(e.id),name=friendly[e.id]||e.id;
 if(depth==='understand'){
   text('detail-title',activeKey==='c'?'Perspective C':activeKey==='a'?'Perspective A':activeKey==='b'?'Perspective B':'Shared insight');
   if(activeKey==='c'){box.append(mk('p','Recorded C received the 24 s recurrence without either raw source observation. C’s own reveal period was 18 s. Its later derivations remain historical after a simulated correction.','small-note'));row(box,'Explore C’s actual holdings','Recorded replay',null,'recorded.html')}
   else if(activeKey==='a'&&phase===1)box.append(mk('p','The 8 s and 10 s observations conflict. The reviewer must resolve them explicitly.'));
   box.append(mk('h3',name),mk('div',show(e),'big'),mk('span',s.status.toUpperCase(),'status '+(s.status==='current'?'':'warning')));
   const why={current:'No blocking lineage condition found. Current is not proof of truth.',conflict:'Incompatible active observations; no automatic winner.',blocked:'This result depends on an unresolved conflict.',stale:'This historical result depends on superseded evidence.',superseded:'Explicitly replaced, preserved for audit.'};
   box.append(mk('p',why[s.status]));
   for(const [label,ids] of [['Depends on',e.parents],['Conflicts with',s.conflictsWith],['Supersedes',e.supersedes],['Superseded by',s.supersededBy],['Blocked by',s.blockedBy],['Stale from',s.staleFrom],['Informs',data.events.filter(x=>x.parents.includes(e.id)).map(x=>x.id)]])if(ids&&ids.length){box.append(mk('h3',label));for(const id of ids){const b=mk('button',friendly[id]||id,'pill');b.onclick=()=>chooseEvent(id);box.append(b)}}
   const pick=mk('select');pick.setAttribute('aria-label','Explore all records');for(const rec of data.events){const o=mk('option',friendly[rec.id]||rec.id);o.value=rec.id;pick.append(o)}pick.value=e.id;pick.onchange=()=>chooseEvent(pick.value);box.append(mk('h3','Explore all records'),pick);row(box,'Verify this record','Evidence',()=>setDepth('verify'));
 }else{
   text('detail-title','Evidence & tools');
   box.append(mk('div',show(e),'big'),mk('p',name));
   const receipt=R.receipts[e.id],original=R.events.find(x=>x.id===e.id);
   if(receipt&&original){
     const card=mk('div',undefined,'proof-card');card.append(mk('strong','Receipt integrity verified'),mk('p','Archived evidence was retrieved and verified locally. This does not certify factual truth or a new draft.'));box.append(card);
     if(phase>0&&s.status!=='current')box.append(mk('p','The archived proof is unchanged even though the simulation marks this result '+s.status+'.','after'));
     detailJSON(box,'Receipt verification and citation',receipt);
     detailJSON(box,'Exact archived record',original);
   }else{
     const card=mk('div',undefined,'proof-card');card.append(mk('strong','Unsigned interactive draft'),mk('p','No new Knolo receipt or AI inference is claimed. The original archived exchange remains independently verifiable.'));box.append(card);
   }
   detailJSON(box,'Exact normalized draft record',e);
   row(box,'Recorded model perspectives','Open replay',null,'recorded.html');
   row(box,'Full correction lab','All features',null,'index.html');
   row(box,'Inventory & custom JSON','Developer workspace',null,'index.html#custom');
   row(box,'Download current JSON','Unsigned',download);
   detailJSON(box,'Current ledger JSON',data);
   row(box,'Original archived recurrence','24 s receipt',()=>chooseEvent('ab-common'));
   box.append(mk('p','For local Knolo CLI commands, custom JSON-to-Knolo verification and reproducibility, use README.md in the candidate ZIP.','small-note'));
 }
}
function render(){
 analysis=L.evaluate(data);const t=stages[phase],hub=event(phase===3?'ab-common-revised':'ab-common');
 for(const [id,content] of [['mode',t.mode],['headline',t.head],['subtitle',t.sub],['phase-label',t.label],['phase-count',(phase+1)+' / 4'],['graph-status',t.status],['story-title',t.title],['story-text',t.desc],['next',t.button]])text(id,content);
 if(phase===1)text('story-text',analysis.counts.blocked+' inherited conclusions are blocked until the conflict is explicitly resolved.');
 if(phase===2)text('story-text',analysis.counts.stale+' earlier conclusions remain visible but stale. Nothing has been recomputed yet.');
 if(phase===3){text('story-title','New recurrence: '+show(hub)+'.');text('story-text',event('ab-plan-revised').value.length===0?'No eligible positive alignment before the exclusive 60 s stop. Original C derivations remain stale.':'The recomputed plan is shown in Understand.')}
 text('disclaimer',phase===0?'Illustration of recorded exchange. Time compressed; no live AI.':'Deterministic simulation. New observations and derivations are unsigned.');
 $('field').dataset.phase=String(phase);text('a-value',phase===0?'8 s':phase===1?'8 / 10 s':'10 s');text('hub-value',show(hub));text('hub-label',phase===1?'blocked':phase===2?'stale':'insight');text('c-label',phase===0?'Inherits 24 s':phase===1?'Results blocked':'Earlier results stale');
 $('old-node').style.display=phase===3?'':'none';$('edge-c').setAttribute('d',phase===3?'M372 232 C346 267 267 269 220 294':'M220 193 C220 231 220 257 220 294');
 for(const key of ['a','b','h','c','old']){
   const n=$('node-'+(key==='old'?'h':key));if(key==='old')continue;
   n.classList.toggle('warning',(key==='a'&&phase===1)||(key==='h'&&(phase===1||phase===2)));
   n.classList.toggle('dim',key==='c'&&phase>0);
   n.classList.toggle('selected',depth!=='experience'&&activeKey===key);
 }
 $('old-node').classList.toggle('selected',depth!=='experience'&&activeKey==='old');
 for(const key of ['a','b','c']){
   const line=$('edge-'+key);line.classList.toggle('affected',key==='a'&&(phase===1||phase===2)||key==='c'&&phase===1);
   line.classList.toggle('inactive',key==='c'&&phase>=2||key==='b'&&(phase===1||phase===2));
 }
 $('node-a').setAttribute('aria-label','Peer A, light: '+$('a-value').textContent);
 $('node-b').setAttribute('aria-label','Peer B, sound: 12 seconds');
 $('node-h').setAttribute('aria-label','Shared recurrence '+show(hub)+', '+state(hub.id).status);
 $('node-c').setAttribute('aria-label','Peer C, '+$('c-label').textContent);
 $('old-node').setAttribute('aria-label','Earlier 24 second recurrence, stale');
 for(const name of ['experience','understand','verify']){const b=$(name+'-tab');if(depth===name)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')}
 $('detail').hidden=depth==='experience';document.querySelector('.work').classList.toggle('has-detail',depth!=='experience');inspect();
}
function cancelMotion(){generation++;timers.forEach(clearTimeout);frames.forEach(cancelAnimationFrame);timers=[];frames=[];$('particles').replaceChildren();document.querySelectorAll('.node').forEach(n=>n.classList.remove('pulse','arrival'))}
function after(ms,fn){const g=generation;timers.push(setTimeout(()=>{if(g===generation)fn()},ms))}
function pulse(key){const n=$('node-'+key);n.classList.remove('pulse');void n.getBoundingClientRect();n.classList.add('pulse')}
function arrive(key){const n=$('node-'+key);n.classList.remove('arrival');void n.getBoundingClientRect();n.classList.add('arrival')}
function travel(key,delay,duration=520,warn=false,finish){after(delay,()=>{const path=$('edge-'+key),c=document.createElementNS('http://www.w3.org/2000/svg','circle');c.setAttribute('r','4.5');c.setAttribute('class','particle'+(warn?' warn':''));$('particles').append(c);const len=path.getTotalLength(),start=performance.now(),g=generation;function tick(now){if(g!==generation)return;const progress=Math.min(1,(now-start)/duration),p=path.getPointAtLength(progress*len);c.setAttribute('cx',p.x);c.setAttribute('cy',p.y);if(progress<1)frames.push(requestAnimationFrame(tick));else{c.remove();if(finish)finish()}}frames.push(requestAnimationFrame(tick))})}
function animate(){
 cancelMotion();if(motionReduced.matches)return;
 if(phase===0){
   // Compressed relative rhythm: A every 0.8 s, B every 1.2 s. Their third/second pulses coincide at 2.4 s.
   $('node-h').style.opacity='.32';$('node-c').style.opacity='.52';
   for(const t of [0,800,1600])after(t,()=>pulse('a'));
   for(const t of [0,1200])after(t,()=>pulse('b'));
   after(2400,()=>{pulse('a');pulse('b')});travel('a',2400,420);travel('b',2400,420,false,()=>{$('node-h').style.opacity='';arrive('h');pulse('h')});
   travel('c',2880,500,false,()=>{$('node-c').style.opacity='';arrive('c');pulse('c')});
   after(3500,()=>{$('node-h').style.opacity='';$('node-c').style.opacity=''});
 }else if(phase===1||phase===2){
   pulse('a');travel('a',0,620,true,()=>{arrive('h');pulse('h')});
   travel('c',660,550,true,()=>{arrive('c');pulse('c')});
 }else{
   pulse('a');pulse('b');travel('a',0,660);travel('b',0,660,false,()=>{arrive('h');pulse('h')});
   // Recompute does not transfer a new result to C; archived C lineage stays stale.
 }
}
function cleanOpacity(){$('node-h').style.opacity='';$('node-c').style.opacity=''}
function reset(){cancelMotion();cleanOpacity();data=L.validate(example.ledger);phase=0;depth='experience';selected='ab-common';activeKey='h';render();animate()}
function next(){
 if(phase===3){reset();return}
 cancelMotion();cleanOpacity();
 data=F.step('installation',data,phase+1);phase++;
 selected=phase===1?'a-light-alt':phase===2?'a-light-confirmed':'ab-common-revised';activeKey=phase<3?'a':'h';
 render();animate();
}
for(const name of ['experience','understand','verify'])$(name+'-tab').onclick=()=>setDepth(name);
for(const n of document.querySelectorAll('.node')){n.onclick=()=>choose(n.dataset.key);n.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(n.dataset.key)}}}
$('next').onclick=next;$('reset').onclick=reset;$('motion').onclick=()=>{cleanOpacity();animate()};$('all-tools').onclick=()=>setDepth('verify');$('return-field').onclick=()=>setDepth('experience');
document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelMotion();cleanOpacity()}});
motionReduced.addEventListener?.('change',()=>{cancelMotion();cleanOpacity()});
render();animate();
})();

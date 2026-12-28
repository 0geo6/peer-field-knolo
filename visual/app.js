'use strict';
const F=window.FIELD,C=window.FieldCore,J=F.journal, frames=C.snapshots(J);
const E=Object.fromEntries(F.events.map(e=>[e.id,e]));
const LABEL={
 'a-light':['Light period','8 s'],'b-sound':['Sound period','12 s'],'ab-common':['Shared recurrence','24 s'],
 'c-reveal':['Reveal period','18 s'],'c-triple':['Unshifted triple','72 s'],'a-limit':['Exclusive stop','60 s'],
 'b-phase':['Adjustable phase','0–17 s'],'ab-plan':['Phase plan','24 / +6 s'],'c-next':['Next triple','96 s']};
const titles=['Separate observations','First integration','Recursive return','New constraints','Second return','Inheritance'];
const desc=[
 'A, B and C start with different synthetic measurements. None has the full problem.',
 'A and B derive a 24-second recurrence. C receives that result, but not the raw light or sound samples.',
 'C combines its observation with the received recurrence and derives 72 seconds. The insight returns to A and B.',
 'The venue closes before 60 seconds; reveal phase is adjustable. A and B derive two viable pairings and send the plan to C.',
 'C derives the next fixed-phase event at 96 seconds. A and B independently corroborate that only one positive event occurs before closing.',
 'D starts empty, receives nine records in one actual Knolo image, and solves a changed task. Follow the inherited parents and compare two controls.'
];
const ranges=[[],[1,4],[5,6],[7,10],[11,12],[13,13]];
const COLORS={A:'#a7e4a7',B:'#9acbff',C:'#ffc28d',D:'#d6bdff'};
const by=id=>document.getElementById(id);
function mk(tag,text,cls){const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x}
function btn(text,handler,cls){const b=mk('button',text,cls);b.onclick=handler;return b}
function pre(text){return mk('pre',text)}
function details(label,body){let el=mk('details');el.append(mk('summary',label),body);return el}
let i=0,lens='All',selected=null,trail=[];
function go(id,ids){if(!C.navigate(id,ids))return;if(selected&&selected!==id)trail.push(selected);selected=id;render()}
function selectStage(n){i=n;selected=null;trail=[];render()}
function svg(tag,attrs){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,v);return n}
function draw(ids){
 // Fixed semantic layers; compact two-column layout on phones to maintain readable node sizes.
 const small=matchMedia('(max-width:740px)').matches;
 const pos=small?{
 'a-light':[12,18],'b-sound':[188,18],'ab-common':[100,118],'c-reveal':[12,218],'c-triple':[188,318],
 'a-limit':[12,318],'b-phase':[12,418],'ab-plan':[188,518],'c-next':[188,618]
 }:{
 'a-light':[16,24],'b-sound':[184,24],'ab-common':[96,130],'c-reveal':[352,24],'c-triple':[352,130],
 'a-limit':[16,236],'b-phase':[184,236],'ab-plan':[352,236],'c-next':[352,342]};
 const W=small?360:520,H=small?706:428,nw=small?160:150,nh=69;
 const s=svg('svg',{viewBox:'0 0 '+W+' '+H,role:'group','aria-label':'Evidence dependency graph'});
 let defs=svg('defs',{}),marker=svg('marker',{id:'arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:6,markerHeight:6,orient:'auto-start-reverse'});
 marker.append(svg('path',{d:'M0 0 L10 5 L0 10z',fill:'#7baaa2'}));defs.append(marker);s.append(defs);
 for(const [p,c] of C.edges(F.events,ids)){
  const [x,y]=pos[p],[a,b]=pos[c],sx=x+nw/2,sy=y+nh,ex=a+nw/2,ey=b;
  let path;
  // Route long dependencies around intervening nodes rather than through them.
  const rightRoute=(lane)=>'M'+(x+nw)+' '+(y+nh/2)+' L'+lane+' '+(y+nh/2)+' L'+lane+' '+(b+nh/2)+' L'+(a+nw)+' '+(b+nh/2);
  if(!small&&p==='c-reveal'&&c==='ab-plan')path=rightRoute(W-8);
  else if(!small&&p==='c-reveal'&&c==='c-next')path=rightRoute(W-3);
  else if(!small&&p==='ab-common'&&c==='c-next')path='M'+x+' '+(y+nh/2)+' L7 '+(y+nh/2)+' L7 '+(b+nh/2)+' L'+a+' '+(b+nh/2);
  else if(!small&&p==='a-limit'&&c==='ab-plan')path='M'+sx+' '+sy+' L'+sx+' '+(sy+15)+' L'+ex+' '+(sy+15)+' L'+ex+' '+(b+nh);
  else if(small&&p==='c-reveal'&&c==='c-next')path='M'+x+' '+(y+nh/2)+' L4 '+(y+nh/2)+' L4 '+(b+nh/2)+' L'+a+' '+(b+nh/2);
  else if(small&&p==='ab-common'&&c==='c-next')path='M'+(x+nw)+' '+(y+nh/2)+' L'+(W-5)+' '+(y+nh/2)+' L'+(W-5)+' '+(b+nh/2)+' L'+(a+nw)+' '+(b+nh/2);
  else if(small&&p==='c-reveal'&&c==='ab-plan')path='M'+(x+nw)+' '+(y+nh/2)+' L180 '+(y+nh/2)+' L180 '+(b+nh/2)+' L'+a+' '+(b+nh/2);
  else if(ey-sy>12)path='M'+sx+' '+sy+' C'+sx+' '+(sy+(ey-sy)/2)+','+ex+' '+(sy+(ey-sy)/2)+','+ex+' '+ey;
  else {const right=a>x;path='M'+(right?x+nw:x)+' '+(y+nh/2)+' L'+(right?a:a+nw)+' '+(b+nh/2);}
  s.append(svg('path',{d:path,fill:'none',stroke:p===selected||c===selected?'#b9eac9':'#648b87','stroke-width':p===selected||c===selected?2.6:1.4,'marker-end':'url(#arrow)'}));
 }
 for(const id of ids){
  const e=E[id],[x,y]=pos[id],g=svg('g',{transform:'translate('+x+' '+y+')',tabindex:0,role:'button','aria-label':LABEL[id].join(' '),'aria-pressed':String(selected===id),'data-event':id,style:'cursor:pointer'});
  g.append(svg('rect',{width:nw,height:nh,rx:10,fill:selected===id?'#29483d':'#17292d',stroke:COLORS[e.author],'stroke-width':selected===id?2.7:1.2}));
  for(const [v,yy,size,fill] of [[e.author+' · '+e.kind,16,10,COLORS[e.author]],[LABEL[id][0],35,12,'#dcebe5'],[LABEL[id][1],56,17,'#f5f8ef']]){
   const z=svg('text',{x:9,y:yy,'font-size':size,fill,'font-family':'system-ui,sans-serif','font-weight':yy===56?700:500});z.textContent=v;g.append(z)
  }
  g.onclick=()=>go(id,ids);g.onkeydown=ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();go(id,ids)}};s.append(g)
 }
 by('net').replaceChildren(ids.length?s:mk('p','No received events at this checkpoint.'));
}
function render(){
 const k=frames[i].knowledge,ids=C.visible(frames[i],lens),all=C.visible(frames[i],'All');
 if(!ids.includes(selected)){selected=ids.at(-1)||null;trail=[]}
 by('stepLabel').textContent=(i+1)+' / 6';
 by('prev').disabled=i===0;by('next').textContent=i===5?'Restart':'Next →';
 by('stages').replaceChildren(...titles.map((t,n)=>{const b=btn((n+1)+' · '+t,()=>selectStage(n),'step');if(i===n)b.setAttribute('aria-current','step');return b}));
 by('stageTitle').textContent=titles[i];by('stageDesc').textContent=desc[i];
 by('lenses').replaceChildren(...['All','A','B','C','D'].map(l=>{const b=btn(l==='All'?'Whole field · '+all.length:'Peer '+l+' · '+k[l].length,()=>{lens=l;selected=null;trail=[];render()});b.setAttribute('aria-pressed',String(l===lens));return b}));
 by('count').textContent=ids.length+' / '+all.length+' shared events visible';
 draw(ids);
 const ins=by('inspector');ins.replaceChildren();
 if(selected){
  const id=selected,e=E[id],record=J.find(x=>x.command.events?.some(v=>v.id===id)),q=F.receipts[id];
  const back=btn('← Previous node',()=>{selected=trail.pop();render()});back.disabled=!trail.length;ins.append(back,mk('div',id,'meta'),mk('h3',LABEL[id][0]),mk('div',LABEL[id][1],'result'),mk('p',e.kind+' · Peer '+e.author));
  if(e.samples)ins.append(mk('p','Synthetic samples: '+e.samples.join(', ')+' s'));
  if(id==='ab-plan')ins.append(mk('p','Also feasible: 48 s / +12 s. This applies to the original 18 s reveal period and 60 s window.'));
  if(e.parents){ins.append(mk('h3','Derived from'));const r=mk('div',undefined,'rows');for(const p of C.parents(e,ids)){r.append(p.available?btn(LABEL[p.id].join(': '),()=>go(p.id,ids),'parent'):mk('span',p.id+' · unavailable','locked'))}ins.append(r)}
  const children=C.edges(F.events,ids).filter(x=>x[0]===id).map(x=>x[1]);
  if(children.length){ins.append(mk('h3','Informs'));const r=mk('div',undefined,'rows');for(const ch of children)r.append(btn(LABEL[ch].join(': '),()=>go(ch,ids),'parent'));ins.append(r)}
  // A peer lens must not leak other peers' prose, even if the event is available.
  if(record?.command.reply&&(lens==='All'||lens===e.author)){ins.append(mk('div','Recorded model response (author view)','meta'),mk('blockquote',record.command.reply,'quote'));}
  if(lens==='All'||lens===e.author)ins.append(mk('p','Recorded origin: '+(record?.command.origin||'synthetic fixture'),'meta'));
  if(q)ins.append(details('Portable query receipt · locally verified',pre(JSON.stringify({verify:q.verify,cite:q.cite},null,2))));
  ins.append(details('Exact event record',pre(JSON.stringify(e,null,2))));
 }else ins.append(mk('p','Change the checkpoint or select a different perspective to inspect a record.'));
 const tr=by('transfers');tr.replaceChildren();
 const r=ranges[i];
 if(!r.length)tr.append(mk('p','No transfers yet.'));
 else for(const x of F.transfers.slice(r[0]-1,r[1])){
   if(lens!=='All'&&x.from!==lens&&x.to!==lens)continue;
   let body=mk('div');const buttons=mk('div',undefined,'rows');for(const id of x.event_ids){buttons.append(ids.includes(id)?btn(id,()=>go(id,ids),'parent'):mk('span',id+' · unavailable','locked'));}body.append(buttons,pre(x.inspection+'\nReceipt ID: '+x.receipt_id));tr.append(details(x.from+' → '+x.to+' · '+x.event_ids.length+' records',body));
 }
 if(r.length&&!tr.children.length)tr.append(mk('p','No transfers involving this peer at this checkpoint.'));
 const show=i===5&&(lens==='All'||lens==='D');by('inheritance').classList.toggle('hidden',!show);
 if(show){let con=by('controls');con.replaceChildren();for(const [name,val,s,txt,src] of [
 ['D · Inherited image','24 s / +10 s','168 s unshifted',F.D.reply,F.D.answer.sources],
 ['Fresh · no knowledge','Insufficient','Did not invent inputs',F.control.reply,[]],
 ['Fresh · plain summary','24 s / +10 s','No source IDs',F.flat.reply,[]]]){const card=mk('article',undefined,'card');card.append(mk('h3',name),mk('strong',val),mk('p',s),mk('p',txt));const row=mk('div',undefined,'rows');for(const id of src)row.append(btn(id,()=>{go(id,ids);by('inspector').scrollIntoView({block:'nearest'})},'parent'));card.append(row);con.append(card)}}
}
by('prev').onclick=()=>selectStage(Math.max(0,i-1));by('next').onclick=()=>selectStage((i+1)%6);
by('scriptTest').append(mk('p','21 deterministic assertions. Scripted calculation, real transport.','meta'));
let m=F.foundation2.responses;by('modelTest').append(mk('blockquote',m['B-after-A'].reply,'quote'),mk('blockquote',m['A-after-B'].reply,'quote'),mk('p','12 checks; both interventions remain proposals.','meta'));
by('pin').textContent='SHA-256: '+F.proof.pin+'\nstateRoot: '+F.proof.stateRoot;
matchMedia('(max-width:740px)').addEventListener('change',render);render();

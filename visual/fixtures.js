(function(root){
 'use strict';
 const L=typeof module!=='undefined'&&module.exports?require('./ledger.js'):root.PeerLedger;
 const make=(context,id,author,metric,kind,value,parents=[],supersedes=[])=>({id,author,context,metric,kind,value,scope:'shared',parents,supersedes});
 const F=(id,a,m,k,v,p=[],s=[])=>make('installation-F17',id,a,m,k,v,p,s);
 const I=(id,a,m,k,v,p=[],s=[])=>make('stock-warehouse',id,a,m,k,v,p,s);
 // Normalized projection of the recorded shared events, deliberately not the signed bytes.
 const installation={format:L.FORMAT,events:[
   F('a-light','A','light_period_s','observation',8),F('b-sound','B','sound_period_s','observation',12),
   F('ab-common','A','common_period_s','derived',24,['a-light','b-sound']),
   F('c-reveal','C','reveal_period_s','observation',18),
   F('c-triple','C','triple_period_s','derived',72,['ab-common','c-reveal']),
   F('a-limit','A','exclusive_stop_s','observation',60),F('b-phase','B','phase_range_s','observation',[0,17]),
   F('ab-plan','A','eligible_pairs','derived',[[24,6],[48,12]],['ab-common','c-reveal','a-limit','b-phase']),
   F('c-next','C','next_triple_s','derived',96,['ab-plan','ab-common','c-reveal'])
 ]};
 const inventory={format:L.FORMAT,events:[
   I('count','Clerk','on_hand','observation',12),I('reserved','Sales','reserved','observation',7),
   I('available','Planner','available','derived',5,['count','reserved']),
   I('allocation','Planner','can_allocate_4','derived',true,['available'])
 ]};
 function gcd(a,b){while(b)[a,b]=[b,a%b];return a;}
 function lcm(a,b){return a/gcd(a,b)*b;}
 const examples={
  installation:{ledger:installation,conflict:F('a-light-alt','Reviewer','light_period_s','observation',10),
    correction:F('a-light-confirmed','Reviewer','light_period_s','observation',10,[],['a-light','a-light-alt']),
    recompute(input){
      const r=L.evaluate(input),by=new Map(r.ledger.events.map(e=>[e.id,e])),st=new Map(r.states.map(s=>[s.id,s.status]));
      for(const id of ['a-light-confirmed','b-sound','a-limit','c-reveal','b-phase'])if(st.get(id)!=='current')throw Error('Required current observation unavailable: '+id);
      const read=id=>by.get(id).value,common=lcm(read('a-light-confirmed'),read('b-sound')),stop=read('a-limit'),period=read('c-reveal'),range=read('b-phase'),pairs=[];
      for(let t=common;t<stop;t+=common)for(let phase=range[0];phase<=range[1];phase++)if(t>=phase&&(t-phase)%period===0)pairs.push([t,phase]);
      return [F('ab-common-revised','Checker','common_period_s','derived',common,['a-light-confirmed','b-sound']),
        F('ab-plan-revised','Checker','eligible_pairs','derived',pairs,['ab-common-revised','c-reveal','a-limit','b-phase'])];
    }},
  inventory:{ledger:inventory,conflict:I('count-alt','Reviewer','on_hand','observation',9),
    correction:I('count-confirmed','Reviewer','on_hand','observation',9,[],['count','count-alt']),
    recompute(input){
     const r=L.evaluate(input),by=new Map(r.ledger.events.map(e=>[e.id,e])),st=new Map(r.states.map(s=>[s.id,s.status]));
     if(st.get('count-confirmed')!=='current'||st.get('reserved')!=='current')throw Error('Required current observation unavailable');
     const n=by.get('count-confirmed').value-by.get('reserved').value;
     return [I('available-revised','Checker','available','derived',n,['count-confirmed','reserved']),
       I('allocation-revised','Checker','can_allocate_4','derived',n>=4,['available-revised'])];
    }}
 };
 function step(example,input,stage){const f=examples[example];if(!f)throw Error('Built-in example only');
  // Never feed arbitrary custom/imported values into domain formulas from the built-in examples.
  const initial=L.validate(f.ledger),one=L.append(initial,[f.conflict]),two=L.append(one,[f.correction]);
  const expected=stage===1?initial:stage===2?one:stage===3?two:null;
  if(!expected||JSON.stringify(L.validate(input))!==JSON.stringify(expected))throw Error('Use the exact built-in scenario, or reset');
  return stage===1?one:stage===2?two:L.append(two,f.recompute(two));
 }
 const api={examples,step};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PeerFixtures=api;
})(globalThis);

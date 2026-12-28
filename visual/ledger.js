/* Peer Field reusable, deterministic event-ledger analysis. Browser + Node.
 * Scope filtering is NOT access control; callers must not expose local data.
 * Current means lineage is not blocked/stale, never that the claim is true.
 */
(function(root){
  'use strict';
  const FORMAT='peer-field-ledger-v1', MAX=64;
  const ID=/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$/;
  const FIELDS=['id','author','context','metric','kind','value','scope','parents','supersedes'];
  const own=(v,k)=>Object.prototype.hasOwnProperty.call(v,k);
  const fail=m=>{throw new Error(m)};
  const plain=v=>v!==null&&typeof v==='object'&&!Array.isArray(v)&&
    (Object.getPrototypeOf(v)===Object.prototype||Object.getPrototypeOf(v)===null);
  const ident=(value,name)=>{if(typeof value!=='string'||!ID.test(value))fail('Invalid '+name);return value};
  function canonical(v,depth=0){
    if(depth>5)fail('JSON value nesting exceeds five levels');
    if(v===null||typeof v==='boolean')return JSON.stringify(v);
    if(typeof v==='number'){if(!Number.isFinite(v)||(Number.isInteger(v)&&!Number.isSafeInteger(v)))fail('Value must be finite and integral values must be safely representable');return JSON.stringify(v);}
    if(typeof v==='string'){if(v.length>160||/[\u0000-\u001f]/.test(v))fail('String too long or contains a control character');return JSON.stringify(v);}
    if(Array.isArray(v)){if(v.length>20)fail('Value array too large');return '['+v.map(x=>canonical(x,depth+1)).join(',')+']';}
    if(plain(v)){const ks=Object.keys(v).sort();if(ks.length>20||ks.some(k=>!ID.test(k)))fail('Invalid object value keys');return '{'+ks.map(k=>JSON.stringify(k)+':'+canonical(v[k],depth+1)).join(',')+'}';}
    fail('Value must be JSON');
  }
  function refs(arr,n){
    if(!Array.isArray(arr)||arr.length>16)fail(n+' must be a list of at most 16 IDs');
    const out=arr.map(x=>ident(x,n+' reference'));
    if(new Set(out).size!==out.length)fail('Duplicate '+n+' reference');return out;
  }
  function validate(input){
    if(!plain(input)||Object.keys(input).some(k=>!['format','events'].includes(k))||input.format!==FORMAT||!Array.isArray(input.events)||input.events.length>MAX||input.events.length===0)fail('Expected '+FORMAT+' with 1–'+MAX+' events');
    const events=[],map=new Map(),position=new Map();
    for(const raw of input.events){
      if(!plain(raw)||Object.keys(raw).some(k=>!FIELDS.includes(k)))fail('Unknown event field or non-object event');
      for(const k of FIELDS)if(!own(raw,k))fail('Missing field: '+k);
      const e={id:ident(raw.id,'id'),author:ident(raw.author,'author'),context:ident(raw.context,'context'),metric:ident(raw.metric,'metric'),
        kind:raw.kind,value:JSON.parse(canonical(raw.value)),scope:raw.scope,parents:refs(raw.parents,'parents'),supersedes:refs(raw.supersedes,'supersedes')};
      if(map.has(e.id))fail('Duplicate event ID: '+e.id);
      if(!['observation','derived'].includes(e.kind)||!['shared','local'].includes(e.scope))fail('Unknown kind or scope: '+e.id);
      if(e.kind==='observation'&&e.parents.length)fail('Observation may not have derived parents: '+e.id);
      if(e.kind==='derived'&&!e.parents.length)fail('Derivation needs at least one parent: '+e.id);
      if(new TextEncoder().encode(JSON.stringify(e)).length>420)fail('Event exceeds 420 UTF-8 bytes: '+e.id);
      position.set(e.id,events.length);events.push(e);map.set(e.id,e);
    }
    const visiting=new Set(),done=new Set(),slot=e=>JSON.stringify([e.context,e.metric,e.kind]);
    function visit(id){if(visiting.has(id))fail('Cycle in lineage/correction: '+id);if(done.has(id))return;
      visiting.add(id);const e=map.get(id);
      for(const p of [...e.parents,...e.supersedes]){if(!map.has(p))fail('Missing reference '+p+' for '+id);visit(p);}
      visiting.delete(id);done.add(id);}
    for(const e of events)visit(e.id);
    // Append-only order is part of the contract, so corrections cannot target a future record.
    for(const e of events){
      for(const p of [...e.parents,...e.supersedes])if(position.get(p)>=position.get(e.id))fail('Reference must precede its dependent: '+e.id);
      for(const p of e.supersedes)if(slot(e)!==slot(map.get(p)))fail('Correction must match context, metric, and kind: '+e.id);
      if(e.scope==='shared'&&[...e.parents,...e.supersedes].some(p=>map.get(p).scope==='local'))fail('Shared event refers to local-only material: '+e.id);
    }
    return {format:FORMAT,events};
  }
  function evaluate(input){
    const ledger=validate(input),events=ledger.events,by=new Map(events.map(e=>[e.id,e]));
    const supersededBy=new Map(),groups=new Map(),conflict=new Map();
    for(const e of events)for(const p of e.supersedes){if(!supersededBy.has(p))supersededBy.set(p,[]);supersededBy.get(p).push(e.id)}
    // Only contradictory current observations trigger this generic conflict rule.
    // Derived claims need a domain validator; equality is exact canonical JSON.
    for(const e of events)if(e.kind==='observation'&&!supersededBy.has(e.id)){
      const key=JSON.stringify([e.context,e.metric]);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(e);
    }
    for(const members of groups.values())if(new Set(members.map(e=>canonical(e.value))).size>1)
      for(const e of members)conflict.set(e.id,members.filter(x=>x.id!==e.id&&canonical(x.value)!==canonical(e.value)).map(x=>x.id));
    const states=new Map(),unique=a=>[...new Set(a)].sort();
    for(const e of events){
      const staleFrom=[],blockedBy=[];
      for(const p of e.parents){
        const s=states.get(p);
        if(s.status==='superseded')staleFrom.push(p);
        staleFrom.push(...s.staleFrom);
        if(s.status==='conflict')blockedBy.push(p);
        blockedBy.push(...s.blockedBy);
      }
      const old=supersededBy.get(e.id)||[],disagree=conflict.get(e.id)||[];
      let status=old.length?'superseded':disagree.length?'conflict':staleFrom.length?'stale':blockedBy.length?'blocked':'current';
      states.set(e.id,{id:e.id,status,supersededBy:unique(old),conflictsWith:unique(disagree),staleFrom:unique(staleFrom),blockedBy:unique(blockedBy)});
    }
    return {ledger,states:events.map(e=>states.get(e.id)),counts:Object.fromEntries(['current','conflict','blocked','stale','superseded'].map(x=>[x,[...states.values()].filter(s=>s.status===x).length]))};
  }
  function append(input,events){return validate({format:FORMAT,events:[...input.events,...events]});}
  function shareable(input){
    const x=validate(input);
    if(x.events.some(e=>e.scope!=='shared'))fail('Pack export refuses local-only events; use an explicitly shared ledger');
    return x;
  }
  const api={FORMAT,validate,evaluate,append,shareable,canonical};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PeerLedger=api;
})(globalThis);

(function(root){
  function snapshots(j){
    const tx=id=>j.find(x=>x.result.transfer===id);
    return [j.find(x=>x.command.peer==='C'&&x.result.added?.includes('c-reveal')),tx('04-A-C'),tx('06-C-B'),tx('10-A-C'),tx('12-C-B'),tx('13-A-D')];
  }
  function visible(frame,lens){
    if(lens==='All')return [...new Set(Object.values(frame.knowledge).flat())];
    return [...(frame.knowledge[lens]||[])];
  }
  function parents(event,ids){
    return (event.parents||[]).map(id=>({id,available:ids.includes(id)}));
  }
  function navigate(id,ids){return ids.includes(id)?id:null}
  function edges(events,ids){
    return events.filter(e=>ids.includes(e.id)).flatMap(e=>parents(e,ids).filter(p=>p.available).map(p=>[p.id,e.id]));
  }
  const api={snapshots,visible,parents,navigate,edges};
  if(typeof module!=='undefined')module.exports=api;else root.FieldCore=api;
})(globalThis);

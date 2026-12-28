#!/usr/bin/env node
// Same deterministic validator used by the browser. No model inference.
const fs=require('node:fs'),L=require('./visual/ledger');
try{
 const [action,path,...extra]=process.argv.slice(2);
 if(!['check','normalize','shareable'].includes(action)||!path||extra.length)throw Error('Usage: node ledger-cli.js check|normalize|shareable <ledger.json>');
 if(fs.statSync(path).size>100000)throw Error('Ledger input exceeds 100 KB');
 const data=JSON.parse(fs.readFileSync(path,'utf8'));
 const out=action==='normalize'?L.validate(data):action==='shareable'?L.shareable(data):L.evaluate(data);
 console.log(JSON.stringify(out,null,2));
}catch(e){console.error(e.message);process.exitCode=1}

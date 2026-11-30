import assert from 'node:assert/strict';
import fs from 'node:fs';
import {screen} from './review.mjs';
const summary=JSON.parse(fs.readFileSync(new URL('../website/data.json',import.meta.url))).summary;
assert.equal(screen(summary,{floor:0,loss:100,exposure:100}).filter(r=>r.meets).length,6);
assert.equal(screen(summary,{floor:100,loss:100,exposure:100}).filter(r=>r.meets).length,0);
assert.equal(screen(summary,{floor:25,loss:1,exposure:100}).filter(r=>r.meets).length,3);
for(const value of [NaN,Infinity,-1,101])for(const key of ['floor','loss','exposure'])assert.throws(()=>screen(summary,{floor:25,loss:1,exposure:100,[key]:value}));
for(const floor of [0,20,25,26,30,100])for(const loss of [0,1,10])for(const exposure of [0,50,100]){
 for(const row of screen(summary,{floor,loss,exposure})){
  const p=summary.policies[row.key];
  assert.equal(row.weakest,100*Math.min(...p.group_win_rates));
  assert.equal(row.exposure,100*Math.max(...p.group_maximum_missing_pair_exposure));
  assert.equal(row.checks.weakest,row.weakest>=floor);
  assert.equal(row.checks.pooled,row.loss<=loss);
  assert.equal(row.checks.exposure,row.exposure<=exposure);
  assert.equal(row.meets,row.checks.weakest&&row.checks.pooled&&row.checks.exposure);
 }
}
const paper=screen(summary,{floor:25,loss:1,exposure:100})[0];
assert.equal(screen(summary,{floor:paper.weakest,loss:paper.loss,exposure:paper.exposure})[0].meets,true);
assert.equal(screen(summary,{floor:paper.weakest+1e-8,loss:paper.loss,exposure:paper.exposure})[0].meets,false);
console.log('324 six-policy criterion combinations, exact boundary and 12 invalid limits passed.');

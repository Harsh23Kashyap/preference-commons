import {makeGame} from './game.mjs';
const colors=['#c5cfda','#b7c6df','#add9c1','#dcc7a3','#dbc0cb','#c9d8aa','#b9d8db','#e5c0a1','#c5c1df','#d4d4b0','#dac094','#b5cdcf','#e1bcb1'];
const aliases=['Gemini 2.0 Flash','Gemini 2.5 Flash','Gemini 2.5 Pro','Pro · no search','GPT-4o mini Search','GPT-4o Search','GPT-4o Search High','Search High · local','Sonar','Sonar Pro','Sonar Pro High','Sonar Reasoning','Reasoning Pro High'];
const names={paper:'Paper TV lottery',extension:'Count-aware lottery',ordinary:'Ordinary lottery',bt:'Bradley–Terry top',elo:'Elo top'};
const $=id=>document.getElementById(id);
const percent=(v,d=2)=>(100*v).toFixed(d)+'%';
const signed=(v,d=2)=>(v>=0?'+':'−')+Math.abs(v).toFixed(d);
const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let data, routing=false, routeAnimation, routeTimer;
function current(){
 const policy=document.querySelector('[name=policy]:checked').value;
 const rho=Number($('radius').value)/10;
 const gamma=policy==='extension'?Number(document.querySelector('[name=gamma]:checked').value):0;
 if(['ordinary','bt','elo'].includes(policy)) return {policy,rho,gamma,...data.summary.policies[policy]};
 const candidate=data.summary.curves.find(c=>c.rho===rho&&c.gamma===gamma);
 return {policy,rho,gamma,...candidate.test,probability:candidate.probability};
}
function updateStudy(){
 if(!data)return;
 const selected=current(),group=Number($('intent').value),p=selected.probability;
 const isTV=['paper','extension'].includes(selected.policy);
 $('radius-control').hidden=!isTV;$('gamma-control').hidden=selected.policy!=='extension';
 $('radius-label').textContent='ρ = '+selected.rho.toFixed(1);
 $('allocation-title').textContent=names[selected.policy];
 $('frozen-chip').textContent=(selected.rho===.9&&(!selected.gamma||selected.gamma===.25)&&isTV)?'Frozen primary setting':'Descriptive replay';
 $('mass-ribbon').innerHTML=p.map((v,i)=>v>1e-8?`<div class="mass-part" style="width:${v*100}%;background:${colors[i]}">${v>.12?`<span>${percent(v,1)}</span>`:''}</div>`:'').join('');
 $('mass-ribbon').setAttribute('aria-label',p.map((v,i)=>v>1e-8?`${aliases[i]} ${percent(v)}`:'').filter(Boolean).join(', '));
 $('allocation-list').innerHTML=p.map((v,i)=>v>1e-8?`<div class="model-line"><i class="swatch" style="background:${colors[i]}"></i><span class="name">${aliases[i]}</span><strong>${percent(v)}</strong></div>`:'').join('');
 $('group-score').textContent=percent(selected.group_win_rates[group]);$('group-name').textContent=data.summary.groups[group]+' · test';
 $('pool-score').textContent=percent(selected.pooled_win_rate);$('support').textContent=p.filter(v=>v>1e-8).length+' / 13';
 updatePair();updateModelTable();
}
function updatePair(){
 const group=Number($('intent').value),a=Number($('model-a').value),b=Number($('model-b').value);
 const wins=data.counts.splits.train.groups[group].wins,first=wins[a][b],second=wins[b][a],n=first+second;
 $('pair-margin').textContent=a===b?'0 · diagonal':n?signed((first-second)/(n+2),3):'Unobserved';
 $('pair-detail').textContent=a===b?'A model is tied with itself by definition. Self-comparisons do not estimate an off-diagonal margin.':n?`${first} wins, ${second} losses; ${n} decisive training votes in ${data.summary.groups[group]}.`:'No decisive training votes for this pair in this intent. Its estimated margin is zero, with a wide count allowance.';
}
function updateModelTable(){
 const query=$('model-search').value.trim().toLowerCase(),p=current().probability;
 const rows=data.summary.models.map((name,i)=>({name,i})).filter(x=>x.name.includes(query));
 $('model-table').innerHTML=rows.map(({name,i})=>`<tr><th scope="row">${escape(name)}</th><td class="numeric">${percent(p[i],4)}</td></tr>`).join('');
 $('model-empty').hidden=rows.length>0;
}
function charts(){
 const {paper,extension}=data.summary.policies,groups=data.summary.groups;
 let groupSVG='<title>Frozen count-aware minus paper test scores</title><desc>Factual Lookup −0.32 points; Info Synthesis +0.98; Recommendation −0.32; Analysis +0.76. These are separate intent scores, not uncertainty intervals.</desc>';
 const x=v=>290+v*130;
 for(const t of [-1,0,1,2])groupSVG+=`<line x1="${x(t)}" y1="28" x2="${x(t)}" y2="240" class="grid"/><text x="${x(t)}" y="269" text-anchor="middle" class="axis">${t>0?'+':''}${t} pp</text>`;
 groups.forEach((g,i)=>{const d=100*(extension.group_win_rates[i]-paper.group_win_rates[i]),y=51+i*51;groupSVG+=`<text x="4" y="${y+5}" class="plot-label">${g}</text><rect x="${Math.min(x(0),x(d))}" y="${y-10}" width="${Math.max(1,Math.abs(x(d)-x(0)))}" height="20" rx="2" fill="${d>=0?'#dac094':'#efb6ad'}"/><text x="${x(d)+(d>=0?9:-9)}" y="${y+5}" text-anchor="${d>=0?'start':'end'}" class="value">${signed(d)}</text>`;});
 $('group-chart').innerHTML=groupSVG;
 let curve='<title>Complete radius sensitivity for the paper and gamma 0.25 extension</title><desc>Both curves replay saved test values from radius zero to one. A dotted line marks the development-selected radius 0.9.</desc>';
 const sx=r=>65+r*480,sy=v=>244-v*400;
 for(const v of [0,.1,.2,.3,.4,.5])curve+=`<line x1="65" x2="545" y1="${sy(v)}" y2="${sy(v)}" class="grid"/><text x="52" y="${sy(v)+4}" text-anchor="end" class="axis">${100*v}%</text>`;
 for(const v of [0,.2,.4,.6,.8,1])curve+=`<text x="${sx(v)}" y="269" text-anchor="middle" class="axis">${v.toFixed(1)}</text>`;
 curve+=`<line x1="${sx(.9)}" x2="${sx(.9)}" y1="28" y2="244" stroke="#bac8d0" stroke-dasharray="3 5"/><text x="${sx(.9)-8}" y="22" text-anchor="end" class="axis">selected ρ = 0.9</text>`;
 [0,.25].forEach(gamma=>{const entries=data.summary.curves.filter(c=>c.gamma===gamma);curve+=`<polyline points="${entries.map(c=>`${sx(c.rho)},${sy(c.test.worst_eligible_group_win_rate)}`).join(' ')}" fill="none" stroke="${gamma?'#dac094':'#bac8d0'}" stroke-width="3"/>`;entries.forEach(c=>curve+=`<circle cx="${sx(c.rho)}" cy="${sy(c.test.worst_eligible_group_win_rate)}" r="3" fill="${gamma?'#dac094':'#bac8d0'}"/>`);});
 $('curve-chart').innerHTML=curve;
 $('curve-table').innerHTML=data.summary.curves.map(c=>`<tr><th scope="row">${c.rho.toFixed(1)}</th><td>${c.gamma}</td><td>${percent(c.test.worst_eligible_group_win_rate,4)}</td><td>${percent(c.test.pooled_win_rate,4)}</td></tr>`).join('');
 $('group-table').innerHTML=groups.map((g,i)=>`<tr><th scope="row">${g}</th><td>${percent(paper.group_win_rates[i])}</td><td>${percent(extension.group_win_rates[i])}</td><td>${signed(100*(extension.group_win_rates[i]-paper.group_win_rates[i]))}</td><td>${data.counts.splits.test.groups[i].off_diagonal_decisive_votes}</td></tr>`).join('');
 const stability=data.summary.training_stability_summary;
 $('stability-table').innerHTML=`<div class="tables" role="region" tabindex="0" aria-label="Training stability summaries"><table><caption>200 training-cluster resamples; fixed selected parameters</caption><thead><tr><th>Rule</th><th>Median L1 change</th><th>10th–90th percentile</th></tr></thead><tbody>${['paper','extension'].map(k=>{const s=stability[k+'_summary'];return `<tr><th scope="row">${names[k]}</th><td>${s.l1_median.toFixed(3)}</td><td>${s.l1_10th.toFixed(3)}–${s.l1_90th.toFixed(3)}</td></tr>`;}).join('')}</tbody></table></div>`;
 $('missing-note').innerHTML='Exposure sums allocated mass on missing off-diagonal pairs without renormalizing it. Both the score’s worst opponent and the maximum over all opponents are shown.';
 const exposure=document.createElement('div');exposure.className='tables';exposure.setAttribute('role','region');exposure.setAttribute('tabindex','0');exposure.setAttribute('aria-label','Missing-pair exposure by intent');
 exposure.innerHTML=`<table><caption>Missing-pair exposure, frozen policies</caption><thead><tr><th>Intent</th><th>Paper: at worst / max</th><th>Count-aware: at worst / max</th></tr></thead><tbody>${groups.map((g,i)=>`<tr><th scope="row">${g}</th><td>${percent(paper.group_missing_pair_exposure_at_worst_opponent[i])} / ${percent(paper.group_maximum_missing_pair_exposure[i])}</td><td>${percent(extension.group_missing_pair_exposure_at_worst_opponent[i])} / ${percent(extension.group_maximum_missing_pair_exposure[i])}</td></tr>`).join('')}</tbody></table>`;
 $('stability-table').append(exposure);
}
function updateGame(){
 const preset=document.querySelector('[name=game-preset]:checked').value,weight=Number($('game-weight').value)/10,radius=Number($('game-radius').value)/10,clone=$('game-clone').checked;
 const result=makeGame(preset,weight,radius,clone),p=result.probability,labels=clone?['Model A','Model B','Model C','A · exact clone']:['Model A','Model B','Model C'];
 $('game-weight-label').textContent=percent(weight,0);$('game-radius-label').textContent=radius.toFixed(1);$('game-interval').textContent=`Audience A can range from ${percent(result.endpoints[0],0)} to ${percent(result.endpoints[1],0)}.`;
 $('game-value').textContent=percent(.5+.5*result.value);
 const positions=clone?[[115,85],[515,85],[515,265],[115,265]]:[[135,85],[515,85],[325,260]];
 let svg='<title>Authored audience-shift allocation</title><desc>'+labels.map((l,i)=>`${l}: ${percent(p[i])}`).join('; ')+'. Arrows show positive nominal audience-mixture preference margins, not observed human votes.</desc>';
 for(let i=0;i<p.length;i++)for(let j=i+1;j<p.length;j++){
  const margin=weight*result.matrices[0][i][j]+(1-weight)*result.matrices[1][i][j];
  if(Math.abs(margin)<1e-9)continue;
  const start=margin>0?positions[i]:positions[j],end=margin>0?positions[j]:positions[i],dx=end[0]-start[0],dy=end[1]-start[1],len=Math.hypot(dx,dy),offset=46;
  const ax=start[0]+dx/len*offset,ay=start[1]+dy/len*offset,bx=end[0]-dx/len*offset,by=end[1]-dy/len*offset;
  const labelX=Math.abs(dx)<1?(ax+bx)/2+14:ax+(bx-ax)*.38+8;
  const labelY=Math.abs(dx)<1?(ay+by)/2+8:ay+(by-ay)*.38-9;
  svg+=`<path d="M${ax} ${ay}L${bx} ${by}" fill="none" stroke="#7b8e9f" stroke-width="2" marker-end="url(#game-arrow)"/><text x="${labelX}" y="${labelY}" fill="#bac8d0" font-size="14">${Math.abs(margin).toFixed(2)}</text>`;
 }
 svg+='<defs><marker id="game-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L8 4L0 8" fill="#bac8d0"/></marker></defs>';
 p.forEach((v,i)=>{const [cx,cy]=positions[i];svg+=`<circle cx="${cx}" cy="${cy}" r="${24+v*24}" fill="${colors[i+1]}"/><text x="${cx}" y="${cy+5}" fill="#1d2b3b" text-anchor="middle" font-size="14" font-weight="600">${percent(v,1)}</text><text x="${cx}" y="${cy+66}" fill="#eef1ed" text-anchor="middle" font-size="15">${labels[i]}</text>`;});
 $('game-chart').innerHTML=svg;
 $('game-table').innerHTML=labels.map((l,i)=>`<tr><th scope="row">${l}</th><td>${percent(p[i])}</td><td>${percent(result.ranges[i][0])}–${percent(result.ranges[i][1])}</td></tr>`).join('');
 $('game-matrices').innerHTML=result.matrices.map((m,k)=>`<div class="tables" role="region" tabindex="0" aria-label="Authored audience ${k?'B':'A'} matrix"><table><caption>Audience ${k?'B':'A'}</caption><thead><tr><th>Row / rival</th>${labels.map(l=>`<th>${l}</th>`).join('')}</tr></thead><tbody>${m.map((row,i)=>`<tr><th scope="row">${labels[i]}</th>${row.map(v=>`<td>${v.toFixed(1)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`).join('');
}
function stopRoute(){routing=false;clearTimeout(routeTimer);routeAnimation?.cancel();if($('route-marker'))$('route-marker').style.opacity='0';if($('route-play'))$('route-play').textContent='Replay routing';}
function replay(event){
 if(routing){stopRoute();return;}routing=true;$('route-play').textContent='Pause routing';
 const destinations=[-97,-97,100,-97,-97,100,-97,0,100];let step=0;
 function next(){
  if(!routing||step===destinations.length){stopRoute();return;}
  const y=destinations[step++];
  if(matchMedia('(prefers-reduced-motion:reduce)').matches||event.detail===0){$('route-marker').style.opacity='1';$('route-marker').style.transform=`translate(264px,${y}px)`;routeTimer=setTimeout(stopRoute,500);return;}
  routeAnimation=$('route-marker').animate([{transform:'translate(0,0)',opacity:0},{transform:'translate(94px,0)',opacity:1,offset:.3},{transform:`translate(180px,${y}px)`,opacity:1,offset:.78},{transform:`translate(264px,${y}px)`,opacity:0}],{duration:600,easing:'linear'});
  routeTimer=setTimeout(next,660);
 }next();
}
function bind(){
 if(!$('game-chart'))return;
 document.documentElement.classList.toggle('large-type',parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--font-scale'))>=1.5);
 $('route-play').disabled=false;$('route-play').onclick=replay;
 for(const id of ['game-weight','game-radius','game-clone'])$(id).oninput=updateGame;
 document.querySelectorAll('[name=game-preset]').forEach(el=>el.onchange=updateGame);
 $('game-reset').onclick=()=>{document.querySelector('[name=game-preset][value=cycle]').checked=true;$('game-weight').value=5;$('game-radius').value=2;$('game-clone').checked=false;updateGame();};
 updateGame();
 $('retry').onclick=load;
 if(!data)return;
 const options=data.summary.models.map((name,i)=>`<option value="${i}">${escape(name)}</option>`).join('');
 $('model-a').innerHTML=options;$('model-b').innerHTML=options;$('model-a').value='2';$('model-b').value='10';
 document.querySelectorAll('[name=policy],[name=gamma]').forEach(el=>el.onchange=updateStudy);
 for(const id of ['radius','intent'])$(id).oninput=updateStudy;
 for(const id of ['model-a','model-b'])$(id).onchange=updatePair;
 $('model-search').oninput=updateModelTable;
 $('reset-study').onclick=()=>{document.querySelector('[name=policy][value=paper]').checked=true;document.querySelector('[name=gamma][value="0.25"]').checked=true;$('radius').value=9;$('intent').value=0;$('model-search').value='';updateStudy();};
 charts();updateStudy();
}
async function load(){
 try{const response=await fetch('data.json');if(!response.ok)throw new Error(response.status);const parsed=await response.json();if(parsed.schema_version!==1||parsed.summary?.models?.length!==13)throw new Error('Unexpected evidence format');data=parsed;$('load-error').hidden=true;$('evidence').hidden=false;bind();}
 catch(error){$('load-error').hidden=false;$('evidence').hidden=true;console.error('Saved aggregate evidence unavailable',error);}
}
document.addEventListener('ui-content-restored',()=>{stopRoute();bind();});
document.addEventListener('ui-font-scale',()=>document.documentElement.classList.toggle('large-type',parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--font-scale'))>=1.5));
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopRoute();});
bind();load();

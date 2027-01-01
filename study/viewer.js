// SPDX-License-Identifier: AGPL-3.0-only
const $=id=>document.getElementById(id);
const names={white:'White',black:'Black'};
const checks={
 engine_like:['Engine-like moves','Stockfish’s first choice, with Maia giving it at most a 10% chance at these ratings.'],
 hard_finds:['Hard finds','A first choice with at most 5% Maia probability, at least one pawn ahead of the next engine line.'],
 slow:['Unusually slow replies','With at least ten seconds left, Maia gives the engine move at least 80%. The reply took longer than the 99th percentile of the time forecast.'],
 snap:['Snap decisions','An engine-like move at least half a pawn ahead of the next line, played faster than the 10th percentile with at least ten seconds left.'],
 variance:['Time variance','At least 12 decisions with ten seconds left or more, averaging at least one second. Times vary by at most a quarter of that mean, measured by standard deviation.'],
 scrambles:['Perfect scrambles','At least four consecutive decisions with under ten seconds left. Each loses at most 0.10 pawns and one involves a less obvious best move.']
};
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const pct=n=>(100*n).toFixed(1)+'%';
const seconds=n=>Number(n).toFixed(2)+' s';
const label=m=>Math.ceil(m.ply/2)+(m.ply%2?'. ':'… ')+m.san;
const cp=n=>n>=9000?'mate-scale gap':(n/100).toFixed(2)+' pawns';
let game=sample,side='white',current=0;
function board(m){
 let squares='',men='',k=0;
 const pos=s=>[s.charCodeAt(0)-97,8-Number(s[1])];
 const [x,y]=pos(m.uci.slice(0,2)), [a,b]=pos(m.uci.slice(2,4));
 for(const c of m.fen.split(' ')[0]){
  if(c==='/')continue;
  if(/[1-8]/.test(c)){k+=Number(c);continue}
  men+='<g transform="translate('+(k%8)*45+' '+Math.floor(k/8)*45+')">'+pieces[c]+'</g>'; k++;
 }
 for(let j=0;j<8;j++)for(let i=0;i<8;i++){
  const hot=(i===x&&j===y)||(i===a&&j===b);
  squares+='<rect x="'+45*i+'" y="'+45*j+'" width="45" height="45" fill="'+(hot?'#f1ca81':(i+j)%2?'#7ca294':'#e8eee2')+'"/>';
 }
 const angle=Math.atan2(b-y,a-x)*180/Math.PI, length=45*Math.hypot(b-y,a-x)-9;
 const arrow='<g transform="translate('+(x*45+22.5)+' '+(y*45+22.5)+') rotate('+angle+')" fill="#b84c1a" opacity=".88"><rect x="10" y="-3" width="'+(length-20)+'" height="6"/><path transform="translate('+length+' 0)" d="M0 0L-15 -10V10Z"/></g>';
 return '<svg viewBox="0 0 360 360" role="img" aria-label="Position before '+esc(label(m))+', arrow from '+esc(m.uci.slice(0,2))+' to '+esc(m.uci.slice(2,4))+'">'+squares+men+arrow+'</svg>';
}
function selectSide(color,index){
 side=color;
 const d=game[side];
 $('players').innerHTML='';
 for(const c of ['white','black']){
  const v=game[c],button=document.createElement('button');
  button.setAttribute('aria-pressed',c===side);
  button.innerHTML='<span>'+names[c]+' · '+Number(game.ratings[c==='white'?0:1])+'<br><small>'+v.decisions+' decisions · '+(v.score===null?'too short':v.timed===v.decisions?'with clocks':'limited clocks')+'</small></span><strong>'+(v.score===null?'—':v.score+'<small> /100</small>')+'</strong><div class="track"><div style="width:'+Number(v.score)+'%"></div></div>';
  button.onclick=()=>selectSide(c);$('players').append(button);
 }
 const ms=d.moves;
 const picks=$('picks');
 picks.replaceChildren();
 if(game.version==='v2'&&Array.isArray(d.review_plies)){
  const title=document.createElement('span');
  title.textContent='Three moves to replay';
  picks.append(title);
  for(const ply of d.review_plies.slice(0,3)){
   const i=ms.findIndex(m=>m.ply===ply);
   if(i<0)continue;
   const b=document.createElement('button');
   b.textContent=label(ms[i]);b.onclick=()=>show(i);picks.append(b);
  }
 }
 $('example').textContent=(game===sample?'Example · Lichess':'Local review')+' · '+(game.base?game.base/60+'+'+game.increment:'unknown clock')+' · '+(game.version==='v1'?'Original scale v1':'Scale v2')+(game.outside_study_control?' · outside 5+0 study':'');
 $('context').textContent=(d.score===null?'Fewer than eight decisions. This side stays unscored.':d.timed!==d.decisions?'Missing or incomplete clocks. Only move evidence affects the overall score.':'The headline score uses moves. Clocks add context. The earlier experimental clock model scored this side '+Number(d.clock_score)+'/100.')+' Higher means more typical. Neither score is a probability of honesty.';
 if(game.version==='v2'&&d.review_plies?.length)$('context').textContent+=' The replay list always shows three moves, even in an ordinary game.';
 if(game.version==='v1')$('context').textContent+=' This file retains its original v1 scores. The study below uses v2.';
 $('checktitle').textContent=names[side]+' · '+d.decisions+' reviewed decisions, '+d.timed+' with clocks.';
 $('list').innerHTML='';
 for(const [key,[title,desc]] of Object.entries(checks)){
  const div=document.createElement('div'),check=d.checks[key],n=check.events.length;
  div.className='check';
  div.innerHTML='<span class="number">0'+($('list').children.length+1)+'</span><div><h3>'+title+'</h3><p class="small">'+desc+'</p></div>';
  const button=document.createElement('button');
  button.textContent=check.state==='unavailable'?'—':key==='variance'?(n?'Even':'Varied'):(key==='scrambles'?n+(n===1?' run':' runs'):n+' of '+check.opportunities);
  button.disabled=!n;button.onclick=()=>showCheck(key);
  div.append(button);$('list').append(div);
 }
 showCheck(Object.keys(checks).find(k=>d.checks[k].events.length));
 $('timeline').textContent=names[side]+' · decisions';
 $('bars').innerHTML='';
 for(const [i,m] of ms.entries()){
  const b=document.createElement('button');
  b.title=label(m)+' · '+m.score+'/100';b.setAttribute('aria-label',b.title);
  b.innerHTML='<i style="height:'+Math.max(6,100-m.score)+'%"></i>';b.onclick=()=>show(i);$('bars').append(b);
 }
 $('first').textContent=ms.length?label(ms[0]):'';
 $('last').textContent=ms.length?label(ms.at(-1)):'';
 $('seek').max=Math.max(0,ms.length-1);
 for(const id of ['seek','previous','next'])$(id).disabled=ms.length<2;
 const unusual=ms.reduce((best,m,i)=>m.score<ms[best].score?i:best,0);
  const firstPick=ms.findIndex(m=>m.ply===d.review_plies?.[0]);
 show(index??(firstPick<0?unusual:firstPick));
}
function showCheck(key){
 const div=$('events');div.replaceChildren();
 if(!key){div.textContent='No check highlighted a passage. Unavailable checks carry no finding.';return}
 const events=game[side].checks[key].events;
 const heading=document.createElement('h3');heading.textContent=checks[key][0];div.append(heading);
 const links=document.createElement('div');links.className='links';
 for(const ply of new Set(events.flat())){
  const index=game[side].moves.findIndex(m=>m.ply===ply);
  const b=document.createElement('button');b.textContent=label(game[side].moves[index]);
  b.onclick=()=>{show(index);$('review').scrollIntoView();};links.append(b);
 }
 div.append(links);
 const note=document.createElement('div');note.className='small';
 note.textContent='These are context clues. A rare find can follow from a plan the player worked out on an earlier turn.';div.append(note);
}
function show(i){
 const ms=game[side].moves;
 if(!ms.length){$('board').replaceChildren();$('detail').textContent='No eligible decisions after move ten.';return}
 current=Math.max(0,Math.min(ms.length-1,i));
 $('seek').value=current;
 $('previous').disabled=current===0;$('next').disabled=current===ms.length-1;
 Array.from($('bars').children).forEach((el,j)=>el.setAttribute('aria-pressed',j===current));
 const m=ms[current], t=m.time;
 $('board').innerHTML=board(m);
 const row=(a,b)=>'<div class="row"><span>'+esc(a)+'</span><b>'+esc(b)+'</b></div>';
 let s='<div class="row"><h3>'+esc(label(m))+'</h3><b>Move '+m.score+'/100</b></div>';
 s+=row('Stockfish',m.hit?'First choice':'Preferred '+m.best)+row('Maia · played move',pct(m.prob))+row(m.hit?'Lead over '+m.runner:'Evaluation lost',cp(m.hit?m.gap:m.loss));
 if(t){
  const factor=95/Math.max(.1,t.p90,t.seconds);
  s+=row('Clock',seconds(t.seconds))+'<div class="range"><i style="left:'+t.p10*factor+'%;width:'+(t.p90-t.p10)*factor+'%"></i><b style="left:'+t.seconds*factor+'%"></b></div><small>Tempo’s middle 80% · '+seconds(t.p10)+' – '+seconds(t.p90)+'</small>';
 }else{s+=row('Clock','Unavailable')}
 s+='<p class="small">Maia’s top choices · '+Object.entries(m.alternatives).slice(0,3).map(([name,p])=>esc(name)+' '+pct(p)).join(' · ')+'</p>';
 if(m.score<=4)s+='<p class="small"><strong>Why so low?</strong> This move combined strength and rarity. A move can round to zero even when a human found it unaided.</p>';
 $('detail').innerHTML=s;
}
$('previous').onclick=()=>show(current-1);$('next').onclick=()=>show(current+1);
$('seek').oninput=e=>show(+e.target.value);
$('reset').onclick=()=>{game=sample;$('status').textContent='';selectSide('white')};
$('open').onchange=async e=>{
 const f=e.target.files[0];if(!f)return;
 try{
  if(f.size>8000000)throw Error();
  const d=JSON.parse(await f.text());
  if(!['v1','v2'].includes(d.version)||!Array.isArray(d.ratings))throw Error();
  for(const c of Object.keys(names)){
   const s=d[c];
   if(!Array.isArray(s.moves)||s.moves.length!==s.decisions||!Number.isInteger(s.timed)||!(s.score===null||Number.isInteger(s.score)))throw Error();
   for(const k in checks)if(!Number.isInteger(s.checks[k].opportunities)||!Array.isArray(s.checks[k].events))throw Error();
   for(const m of s.moves)if(!/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(m.uci)||!Number.isInteger(m.score)||typeof m.fen!=='string'||!m.alternatives)throw Error();
  }
  game=d;selectSide('white');$('status').textContent='';
 }catch{game=sample;selectSide('white');$('status').textContent='Choose a v1 or v2 review JSON file created by score.review.'}
 e.target.value='';
};
selectSide('white');

function compareScales(){
 const i=Number($('rank').value), [before,after]=scales[i];
 $('readout').innerHTML='<span>Evidence percentile · '+(i/10).toFixed(1)+'</span><span>Original · '+before+'</span><strong>Updated · '+after+'</strong>';
 $('rank').setAttribute('aria-valuetext',(i/10).toFixed(1)+' percentile');
}
$('rank').oninput=compareScales;
compareScales();

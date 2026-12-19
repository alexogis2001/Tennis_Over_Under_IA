const $=id=>document.getElementById(id);
// fila: [cuotaFav, cuotaRival, rankFav, rankRival, ronda, juegos, año]
const ids=['fo','do','fr','dr'];
$('meta').textContent=L.map((n,i)=>{const f=D.filter(r=>r[9]===i);return n+': '+f.length.toLocaleString('es')+' partidos ('+Math.min(...f.map(r=>r[6]))+'–'+Math.max(...f.map(r=>r[6]))+')'}).join(' · ');
L.forEach((n,i)=>{const l=document.createElement('label');l.innerHTML='<input type="checkbox" value="'+i+'"'+(i===0?' checked':'')+'> '+n;$('ligas').appendChild(l)});
R.forEach((n,i)=>{const l=document.createElement('label');l.innerHTML='<input type="checkbox" value="'+i+'" checked> '+n.t;$('rounds').appendChild(l)});
S.forEach((n,i)=>{const l=document.createElement('label');l.innerHTML='<input type="checkbox" value="'+i+'"'+(i===0?' checked':'')+'> '+n;$('surfs').appendChild(l)});
const num=id=>{const v=$(id).value;return v===''?null:+v};
function pass(r,skipRound,skipSurf){
  
  const y=num('y0');if(y!==null&&r[6]<y)return false;
  if(!lsel.has(r[9]))return false;if(!skipRound&&!sel.has(r[4]))return false;if(!skipSurf&&!ssel.has(r[7]))return false;return bsel.has(r[8])}
let sel=new Set(),ssel=new Set(),bsel=new Set(),lsel=new Set(),lineTouched=false;
function st(rows,L){const n=rows.length;if(!n)return{n:0};const t=rows.map(r=>r[5]).sort((a,b)=>a-b);
  const o=rows.filter(r=>r[5]>L).length,p=rows.filter(r=>r[5]===L).length;
  return{n,m:t.reduce((a,b)=>a+b,0)/n,med:t[n>>1],o:o/n*100,u:(n-o-p)/n*100,t}}
function readSets(){const q=s=>new Set([...document.querySelectorAll(s+' input:checked')].map(i=>+i.value));sel=q('#rounds');ssel=q('#surfs');bsel=q('#bos');lsel=q('#ligas')}
function autoLine(){const t=D.filter(r=>lsel.has(r[9])&&ssel.has(r[7])&&bsel.has(r[8])).map(r=>r[5]).sort((a,b)=>a-b);if(t.length)$('line').value=t[t.length>>1]+0.5}
function render(){
  readSets();
  const L=num('line')??22.5, rows=D.filter(r=>pass(r,false)), s=st(rows,L);
  window.__ultimo=s.n?{n:s.n,total:s.m,over:s.o/100,under:s.u/100,linea:L}:null;
  let h='<h2>Resultado con línea '+L+'</h2>';
  if(!s.n){h+='<p>No hay partidos con esos filtros. Amplía los rangos o marca más rondas.</p>'}
  else{
    let v='Sin ventaja clara',c='';
    if(s.n<100)v='Muestra pequeña: no concluyente';else if(s.o>=55){v='Tendencia a OVER';c='o'}else if(s.u>=55){v='Tendencia a UNDER';c='u'}
    h+='<p class="verdict '+c+'">'+v+'</p>';
    if(s.n<100)h+='<p class="warn">Solo '+s.n+' partidos. Con menos de 100 el resultado es poco confiable.</p>';
    h+='<div class="stats"><div class="stat"><b>'+s.n.toLocaleString('es')+'</b><span>partidos</span></div><div class="stat"><b style="color:var(--over)">'+s.o.toFixed(1)+'%</b><span>Over '+L+'</span></div><div class="stat"><b style="color:var(--under)">'+s.u.toFixed(1)+'%</b><span>Under '+L+'</span></div><div class="stat"><b>'+s.m.toFixed(1)+'</b><span>media de juegos</span></div><div class="stat"><b>'+s.med+'</b><span>mediana</span></div></div>';
    const cnt={};s.t.forEach(x=>cnt[x]=(cnt[x]||0)+1);const mx=Math.max(...Object.values(cnt));
    let bars='',ax='';for(let g=s.t[0];g<=s.t[s.n-1];g++){const k=cnt[g]||0;bars+='<div title="'+g+' juegos: '+k+' partidos" style="height:'+(k/mx*100)+'%;background:var(--'+(g>L?'over':'under')+')"></div>';ax+='<span>'+(g%(s.t[s.n-1]-s.t[0]>40?5:2)?'':g)+'</span>'}
    h+='<label>Distribución de juegos totales (naranja = over, azul = under)</label><div class="hist">'+bars+'</div><div class="axis">'+ax+'</div>';
    const top=Object.entries(cnt).sort((a,b)=>b[1]-a[1]).slice(0,3).map(e=>e[0]+' ('+(e[1]/s.n*100).toFixed(0)+'%)').join(', ');
    h+='<p class="note">Totales más repetidos: '+top+'.</p>'}
  $('res').innerHTML=h;
  let t='<table><tr><th>Ronda</th><th>Partidos</th><th>Media</th><th>Mediana</th><th>% Over '+L+'</th><th>% Under '+L+'</th></tr>';
  R.forEach((n,i)=>{const q=st(D.filter(r=>r[4]===i&&pass(r,true)),L);
    t+='<tr'+(sel.has(i)?' class="sel"':'')+'><td>'+n.t+'</td>'+(q.n?'<td>'+q.n+'</td><td>'+q.m.toFixed(1)+'</td><td>'+q.med+'</td><td>'+q.o.toFixed(1)+'%</td><td>'+q.u.toFixed(1)+'%</td>':'<td colspan="5" style="color:var(--mute)">sin datos</td>')+'</tr>'});
  $('byround').innerHTML=t+'</table>';
  let u='<table><tr><th>Superficie</th><th>Partidos</th><th>Media</th><th>Mediana</th><th>% Over '+L+'</th><th>% Under '+L+'</th></tr>';
  S.forEach((n,i)=>{const q=st(D.filter(r=>r[7]===i&&pass(r,false,true)),L);
    u+='<tr'+(ssel.has(i)?' class="sel"':'')+'><td>'+n+'</td>'+(q.n?'<td>'+q.n+'</td><td>'+q.m.toFixed(1)+'</td><td>'+q.med+'</td><td>'+q.o.toFixed(1)+'%</td><td>'+q.u.toFixed(1)+'%</td>':'<td colspan="5" style="color:var(--mute)">sin datos</td>')+'</tr>'});
  $('bysurf').innerHTML=u+'</table>'}
const P={};
function clear(){document.querySelectorAll('.grid input[id]').forEach(i=>{if(i.id!=='line'&&i.id!=='y0')i.value=''});$('y0').value=2000;document.querySelectorAll('#rounds input').forEach(i=>i.checked=true);document.querySelectorAll('#surfs input,#bos input,#ligas input').forEach(i=>i.checked=(i.value==='0'||i.value==='3'));lineTouched=false;readSets();autoLine()}
document.querySelectorAll('button[data-p]').forEach(b=>b.onclick=()=>{clear();const p=P[b.dataset.p]||{};for(const k in p)$(k).value=p[k];render()});
$('line').addEventListener('input',()=>{lineTouched=true});
['surfs','bos','ligas'].forEach(id=>$(id).addEventListener('input',()=>{readSets();if(!lineTouched)autoLine()},true));
document.querySelectorAll('input').forEach(i=>i.addEventListener('input',render));
render();

// ---- Recibe el partido capturado en la página "Partido" ----
function aplicarPartido(d){
  const marcar=(sel,vals)=>document.querySelectorAll(sel+' input').forEach(i=>i.checked=vals.has(+i.value));
  marcar('#ligas',new Set([d.liga==='WTA'?1:0]));
  const si=['Hard','Clay','Grass','Carpet','Greenset'].indexOf(d.sup);if(si>=0)marcar('#surfs',new Set([si]));
  if(d.bo)marcar('#bos',new Set([+d.bo]));
  const ri={'1R':0,'2R':1,'3R':2,'4R':3,'QF':4,'SF':5,'F':6,'RR':7}[d.ronda];
  document.querySelectorAll('#rounds input').forEach(i=>i.checked=(ri===undefined||+i.value===ri));
  if(d.desde)$('y0').value=d.desde;
  if(d.linea!==null&&d.linea!==undefined){$('line').value=d.linea;lineTouched=true}
  render();
}
window.addEventListener('message',e=>{const m=e.data;if(m&&m.tipo==='partido'&&m.datos)aplicarPartido(m.datos)});
// ---- Resumen para el registro de apuestas ----
window.addEventListener('message',e=>{const m=e.data;if(m&&m.tipo==='resumen')window.parent.postMessage({tipo:'resumen-respuesta',id:m.id,datos:window.__ultimo||null},'*')});
// ---- Informe PDF: entrega al sitio principal el desglose tal como se ve ----
function construirInforme(){
  readSets();
  const css=[...document.querySelectorAll('style')].map(s=>s.textContent).join('\n');
  const nom=(sel,lista)=>[...document.querySelectorAll(sel+' input:checked')].map(i=>lista?lista[+i.value]:i.parentNode.textContent.trim()).join(', ')||'ninguno';
  const todas=document.querySelectorAll('#rounds input:checked').length===R.length;
  const resumen='Circuito: '+nom('#ligas')+' · Superficie: '+nom('#surfs')+' · Mejor de: '+nom('#bos')+' · Rondas: '+(todas?'todas':nom('#rounds'))+' · Desde '+($('y0').value||'el inicio')+' · Línea '+$('line').value;
  const secciones=[...document.querySelectorAll('main > section.card')].slice(1);
  return {css,html:'<main><p class="note">'+resumen+'</p>'+secciones.map(s=>s.outerHTML).join('')+'</main>'};
}
window.addEventListener('message',e=>{const m=e.data;if(m&&m.tipo==='informe')window.parent.postMessage({tipo:'informe-respuesta',id:m.id,...construirInforme()},'*')});
if(window.parent!==window)window.parent.postMessage({tipo:'listo'},'*');

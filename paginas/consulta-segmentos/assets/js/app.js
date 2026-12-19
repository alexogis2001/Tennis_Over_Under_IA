
const CFG=window.TENIS_CONFIG;
const DB=window.TENIS_DATA,D=DB.rows,O=DB.opts;let SHOW=50;
const $=i=>document.getElementById(i);
// Opciones que dependen de la liga (superficies, rondas, mejor de, año mínimo)
$('s').innerHTML='<option value="">Todas</option>'+CFG.surfaces.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
$('r').innerHTML='<option value="">Todas</option>'+CFG.rounds.map((n,i)=>`<option value="${i}">${n}</option>`).join('');
$('b').innerHTML=CFG.bestOf.map(n=>`<option value="${n}">${n} sets</option>`).join('')+(CFG.bestOf.length>1?'<option value="">Ambos</option>':'');
$('y').min=CFG.minYear;$('y').value=Math.max(2015,CFG.minYear);
const FL=['Ranking J1 (favorito)','Ranking J2 (rival)','Dif. ranking','Puntos J1','Puntos J2','Dif. puntos','Cuota J1','Cuota J2','Dif. cuotas'];
const SEL=FL.map(()=>new Set());
$('seg').innerHTML=FL.map((n,i)=>[2,5,8].includes(i)?'':`<div><label>${n}</label><details class="ms" id="m${i}"><summary id="sm${i}">Todos</summary><div class="ml">${O[i].map((o,k)=>`<label><input type="checkbox" data-f="${i}" data-k="${k}">${o}</label>`).join('')}</div></details></div>`).join('');
document.querySelectorAll('.ml input').forEach(c=>c.addEventListener('change',()=>{const f=+c.dataset.f,k=+c.dataset.k;c.checked?SEL[f].add(k):SEL[f].delete(k);$('sm'+f).textContent=SEL[f].size?SEL[f].size+' seleccionados':'Todos';run()}));
document.addEventListener('click',e=>{document.querySelectorAll('details.ms[open]').forEach(d=>{if(!d.contains(e.target))d.open=false})});
$('meta').textContent=D.length.toLocaleString('es')+' partidos completados · '+CFG.range;
const ids=['s','b','r','y','l'];
const num=i=>{const v=$(i).value;return v===''?null:+v};
const inr=(x,a,b)=>{if(a===null&&b===null)return true;if(x===null)return false;return (a===null||x>=a)&&(b===null||x<=b)};
function run(){
 const s=$('s').value,b=$('b').value,r=$('r').value,y=num('y')||2000,L=num('l')??21.5;
 const act=SEL.map((x,i)=>x.size?i:-1).filter(i=>i>=0);
 const M=[],K=[];
 for(const d of D){
  if(s!==''&&d[0]!=+s)continue;if(b!==''&&d[1]!=+b)continue;if(r!==''&&d[2]!=+r)continue;
  if((d[4]>26?1900+d[4]:2000+d[4])<y)continue;
  let ok=true;for(const i of act){if(!SEL[i].has(d[5+i])){ok=false;break}}if(!ok)continue;
  M.push(d[3]);K.push(d);
 }
 const n=M.length;
 if(!n){window.__ultimo=null;$('res').innerHTML='<h2>Resultado</h2><p>Sin partidos con esos filtros.</p>';$('h').innerHTML='';$('t').innerHTML='';$('bd').innerHTML='';$('ml').innerHTML='';return}
 const o=M.filter(x=>x>L).length,u=M.filter(x=>x<L).length,p=M.filter(x=>x==L).length;
 const avg=M.reduce((a,x)=>a+x,0)/n,so=[...M].sort((a,c)=>a-c),med=so[n>>1];
 const po=o/(o+u)*100,pu=100-po;
 window.__ultimo={n,total:avg,over:po/100,under:pu/100,linea:L};
 const fo=v=>v>0?(100/v).toFixed(2):'–';
 $('res').innerHTML=`<h2>Resultado · línea ${L}</h2><div class="big"><div class="k ov"><span>OVER ${L}</span><b>${po.toFixed(1)}%</b><span>cuota justa ${fo(po)}</span></div><div class="k un"><span>UNDER ${L}</span><b>${pu.toFixed(1)}%</b><span>cuota justa ${fo(pu)}</span></div></div>
 <div class="stats"><div>Partidos: <strong>${n.toLocaleString('es')}</strong></div><div>Promedio: <strong>${avg.toFixed(1)}</strong></div><div>Mediana: <strong>${med}</strong></div><div>Mín/Máx: <strong>${so[0]} / ${so[n-1]}</strong></div>${p?`<div>Push (=línea): <strong>${p}</strong></div>`:''}</div>
 ${n<30?'<div class="warn">⚠ Muestra pequeña (&lt;30): tomar con cautela.</div>':''}`;
 const lo=Math.floor(so[Math.floor(n*.01)]),hi=Math.ceil(so[Math.floor(n*.99)]);
 const c={};for(const x of M)if(x>=lo&&x<=hi)c[x]=(c[x]||0)+1;
 const mx=Math.max(...Object.values(c));let h='';
 for(let g=lo;g<=hi;g++){const v=c[g]||0;h+=`<div class="${g>L?'o':g<L?'u':''}" style="height:${v/mx*100}%" title="${g} juegos: ${v}"></div>`}
 $('h').innerHTML=h;$('ax1').textContent=lo+' juegos';$('ax2').textContent=hi+' juegos (verde=over, azul=under)';
 const step=$('b').value==='5'?[...Array(14)].map((_,i)=>28.5+i*1):[...Array(13)].map((_,i)=>17.5+i*1);
 const lines=[...new Set([...step,L])].sort((a,c)=>a-c);
 let t='<tr><th>Línea</th><th>Over %</th><th>Under %</th><th>Over</th><th>Under</th></tr>';
 for(const l of lines){const ov=M.filter(x=>x>l).length,un=M.filter(x=>x<l).length,q=ov+un||1;
  t+=`<tr class="${l==L?'cur':''}"><td>${l}</td><td>${(ov/q*100).toFixed(1)}%</td><td>${(un/q*100).toFixed(1)}%</td><td>${ov}</td><td>${un}</td></tr>`}
 $('t').innerHTML=t;
 brk(K,L);lst(K,L);
}

const SN=CFG.surfaces,RN=CFG.rounds;
const yr=d=>Math.floor(d[17]/10000);
function grp(K,L,title,key,names){
 const m=new Map();for(const d of K){const k=key(d);if(!m.has(k))m.set(k,[]);m.get(k).push(d[3])}
 let h=`<h2 style="font-size:13px;margin:12px 0 4px">${title}</h2><div class="tw"><table><tr><th>${title}</th><th>Partidos</th><th>Promedio</th><th>Over %</th><th>Under %</th></tr>`;
 for(const k of [...m.keys()].sort((a,b)=>a-b)){const x=m.get(k),o=x.filter(v=>v>L).length,u=x.filter(v=>v<L).length,q=o+u||1;
  h+=`<tr><td>${names?names[k]:k}</td><td>${x.length}</td><td>${(x.reduce((a,v)=>a+v,0)/x.length).toFixed(1)}</td><td>${(o/q*100).toFixed(1)}%</td><td>${(u/q*100).toFixed(1)}%</td></tr>`}
 return h+'</table></div>';
}
function brk(K,L){$('bd').innerHTML=grp(K,L,'Superficie',d=>d[0],SN)+grp(K,L,'Ronda',d=>d[2],RN)+grp(K,L,'Año',yr)}
let CUR=[],CL=0;
function lst(K,L){CUR=[...K].sort((a,b)=>b[17]-a[17]);CL=L;SHOW=50;draw()}
function fd(n){const s=String(n);return s.slice(6)+'/'+s.slice(4,6)+'/'+s.slice(0,4)}
function draw(){
 const L=CL,e=v=>v==null?'–':v;
 let h='<tr><th>Fecha</th><th>Torneo</th><th>Sup.</th><th>Ronda</th><th>Ganador (rank · cuota)</th><th>Perdedor (rank · cuota)</th><th>Score</th><th>Juegos</th><th>vs '+L+'</th></tr>';
 for(const d of CUR.slice(0,SHOW)){const r=d[3]>L?'<b style="color:var(--ov)">Over</b>':d[3]<L?'<b style="color:var(--un)">Under</b>':'Push';
  h+=`<tr><td>${fd(d[17])}</td><td>${DB.tn[d[18]]}</td><td>${SN[d[0]]}</td><td>${RN[d[2]]}</td><td>${DB.pl[d[19]]} (${e(d[22])} · ${e(d[24])})</td><td>${DB.pl[d[20]]} (${e(d[23])} · ${e(d[25])})</td><td>${d[21]}</td><td>${d[3]}</td><td>${r}</td></tr>`}
 $('ml').innerHTML=h;$('cnt').textContent='· mostrando '+Math.min(SHOW,CUR.length).toLocaleString('es')+' de '+CUR.length.toLocaleString('es')+' (más recientes primero)';
 $('more').style.display=SHOW>=CUR.length?'none':'';
}
$('more').onclick=()=>{SHOW+=100;draw()};
ids.forEach(i=>$(i).addEventListener('input',run));
$('clr').onclick=()=>{SEL.forEach((x,i)=>{x.clear();const e=$('sm'+i);if(e)e.textContent='Todos'});document.querySelectorAll('.ml input').forEach(c=>c.checked=false);run()};
run();

// ---- Recibe el partido capturado en la página "Partido" ----
const RMAP={'1R':'1ª ronda','2R':'2ª ronda','3R':'3ª ronda','4R':'4ª ronda','RR':'Round Robin','QF':'Cuartos','SF':'Semifinal','F':'Final'};
function aplicarPartido(d){
 let av=$('avisoPartido');
 if(!av){av=document.createElement('div');av.id='avisoPartido';av.className='note';av.style.margin='0 0 12px';const m=document.querySelector('main');m.insertBefore(av,m.querySelector('.card'))}
 if(d.liga!==CFG.liga){av.textContent='El partido capturado es '+d.liga+'. Esta página es '+CFG.liga+': abre "Segmentos '+d.liga+'" para ver su desglose.';return}
 const si=CFG.surfaces.indexOf(d.sup);$('s').value=si>=0?String(si):'';
 if(CFG.bestOf.includes(+d.bo))$('b').value=String(d.bo);
 const ri=d.ronda?CFG.rounds.indexOf(RMAP[d.ronda]):-1;$('r').value=ri>=0?String(ri):'';
 if(d.desde)$('y').value=Math.max(CFG.minYear,d.desde);
 if(d.linea!==null&&d.linea!==undefined)$('l').value=d.linea;
 SEL.forEach((x,i)=>{x.clear();const e=$('sm'+i);if(e)e.textContent='Todos'});
 document.querySelectorAll('.ml input').forEach(c=>c.checked=false);
 const seg=d.seg||{};let n=0;
 for(const k in seg){const i=+k;if(!SEL[i])continue;
  for(const idx of seg[k]){SEL[i].add(idx);n++;const c=document.querySelector('.ml input[data-f="'+i+'"][data-k="'+idx+'"]');if(c)c.checked=true}
  const s=SEL[i];if(s.size)$('sm'+i).textContent=s.size===1?O[i][[...s][0]]:s.size+' seleccionados'}
 av.textContent='Partido recibido de "Partido": '+d.sup+' · '+d.bo+' sets'+(d.ronda?' · ronda '+RMAP[d.ronda]:'')+' · línea '+(d.linea??'–')+(n?' · '+n+' segmentos aplicados (J1 = favorito)':' · sin filtros de segmento')+'.';
 run();
}
window.addEventListener('message',e=>{const m=e.data;if(m&&m.tipo==='partido'&&m.datos)aplicarPartido(m.datos)});
// ---- Resumen para el registro de apuestas ----
window.addEventListener('message',e=>{const m=e.data;if(m&&m.tipo==='resumen')window.parent.postMessage({tipo:'resumen-respuesta',id:m.id,datos:window.__ultimo||null},'*')});
// ---- Informe PDF: entrega al sitio principal el desglose tal como se ve ----
function construirInforme(){
  const css=[...document.querySelectorAll('style')].map(s=>s.textContent).join('\n');
  const op=i=>$(i).selectedOptions[0].textContent;
  const segs=FL.map((n,i)=>SEL[i].size?n+': '+[...SEL[i]].map(k=>O[i][k]).join(', '):'').filter(Boolean);
  const resumen='Circuito: '+CFG.liga+' · Superficie: '+op('s')+' · Mejor de: '+op('b')+' · Ronda: '+op('r')+' · Desde '+$('y').value+' · Línea '+$('l').value+
    '<br>Segmentos (J1 = favorito): '+(segs.length?segs.join(' · '):'todos');
  const tarjetas=[...document.querySelectorAll('main > .card')].slice(2).map(c=>{const x=c.cloneNode(true);x.querySelectorAll('#more').forEach(b=>b.parentNode.remove());return x.outerHTML});
  return {css,html:'<main><p class="note">'+resumen+'</p>'+tarjetas.join('')+'</main>'};
}
window.addEventListener('message',e=>{const m=e.data;if(m&&m.tipo==='informe')window.parent.postMessage({tipo:'informe-respuesta',id:m.id,...construirInforme()},'*')});
if(window.parent!==window)window.parent.postMessage({tipo:'listo'},'*');

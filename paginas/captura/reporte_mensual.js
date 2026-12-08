// Seguimiento mensual y semanal del registro de apuestas (semanas de lunes a viernes).
// Sábado y domingo se suman a la semana que acaba de terminar (si el mes inicia en fin de semana, a la semana 1).
(function(){
  var KEY='tenis_capital', MESES=['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'];
  var $=function(i){return document.getElementById(i)};
  var datos=[], mesFiltro='', capital=1000;
  try{ var g=parseFloat(localStorage.getItem(KEY)); if(g>0) capital=g }catch(e){}

  function semanas(anio,mes){
    var fin=new Date(Date.UTC(anio,mes,0)).getUTCDate(), r=[], s=null;
    for(var d=1;d<=fin;d++){
      var w=new Date(Date.UTC(anio,mes-1,d)).getUTCDay();
      if(w===0||w===6) continue;
      if(!s||w===1){ s={ini:d,fin:d,filas:[]}; r.push(s) } else s.fin=d;
    }
    return r;
  }
  function indice(sem,d){ var i=0; sem.forEach(function(s,k){ if(d>=s.ini) i=k }); return i }
  function totales(lista,inicial){
    var t={g:0,p:0,pe:0,push:0,total:lista.length,monto:0,gan:0,per:0,ini:inicial};
    lista.forEach(function(x){
      var c=x.c, m=Number(x.a.monto)||0;
      t.monto+=m;
      if(c.res==='Ganada'){ t.g++; t.gan+=c.gp }
      else if(c.res==='Perdida'){ t.p++; t.per+=-c.gp }
      else if(c.res==='Push') t.push++;
      else t.pe++;
    });
    t.neto=t.gan-t.per; t.fin=inicial+t.neto;
    t.inv=inicial>0?t.monto/inicial*100:null;
    t.alc=inicial>0?t.fin/inicial*100:null;
    t.def=t.alc==null?null:Math.max(0,100-t.alc);
    return t;
  }
  function $$(v){ if(Math.abs(v)<0.005) v=0; return (v<0?'-':'')+'$'+Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}) }
  function neto(v){ return '<span class="'+(v>0.004?'pos':v<-0.004?'neg':'')+'">'+(v>0.004?'+':'')+$$(v)+'</span>' }
  function pc(v){ return v==null?'–':v.toFixed(2)+'%' }
  function tabla(cab,filas){
    return '<div class="tw"><table class="reg"><thead><tr>'+cab.map(function(c){return '<th>'+c+'</th>'}).join('')+'</tr></thead><tbody>'+
      filas.map(function(f){return '<tr>'+f.map(function(v){return '<td>'+v+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table></div>';
  }
  var CONTEO=[['Apuestas ganadas','g'],['Apuestas perdidas','p'],['Apuestas pendientes','pe'],['Push (devueltas)','push'],['Suma total','total']];
  var FINANZAS=[['Inversión inicial',function(t){return $$(t.ini)}],['Monto de apuesta',function(t){return $$(t.monto)}],
    ['Pérdidas',function(t){return $$(t.per)}],['Ganancias',function(t){return $$(t.gan)}],['Total Acumulado',function(t){return $$(t.fin)}],
    ['Capital Actual',function(t){return $$(t.fin)}],['Ganancia Total',function(t){return neto(t.neto)}],['% Invertido',function(t){return pc(t.inv)}],
    ['Alcance',function(t){return pc(t.alc)}],['Déficit',function(t){return pc(t.def)}]];

  function pintar(){
    var caja=$('repCuerpo'); if(!caja) return;
    var validas=datos.filter(function(x){return x.c.ym});
    if(!validas.length){ $('repTitulo').textContent='Seguimiento de apuestas'; caja.innerHTML='<p class="hint">Guarda una apuesta con fecha para ver el seguimiento.</p>'; return }
    var yms=validas.map(function(x){return x.c.ym}).sort(), ym=mesFiltro||yms[yms.length-1];
    var anio=+ym.slice(0,4), mes=+ym.slice(5), nombre=MESES[mes-1];
    // el capital de este mes es el inicial más el resultado de los meses anteriores
    var ini=validas.reduce(function(s,x){return x.c.ym<ym?s+x.c.gp:s},capital);
    var delMes=validas.filter(function(x){return x.c.ym===ym}), sem=semanas(anio,mes);
    delMes.forEach(function(x){ sem[indice(sem,x.c.dia)].filas.push(x) });
    var total=totales(delMes,ini), corre=ini;
    sem.forEach(function(s){ s.t=totales(s.filas,corre); corre=s.t.fin;
      s.periodo=(s.ini===s.fin?s.ini:s.ini+' al '+s.fin) });
    var cabSem=sem.map(function(s,i){return 'Semana '+(i+1)});
    var fila=function(titulo,fn){return [titulo].concat(sem.map(function(s){return fn(s.t,s)}))};
    $('repTitulo').textContent='Seguimiento de apuestas – '+nombre+' '+anio;
    var h=tabla(['Concepto','Histórico '+nombre].concat(cabSem),
      [['Periodo',nombre].concat(sem.map(function(s){return s.periodo}))].concat(CONTEO.map(function(c){
        return [c[0],total[c[1]]].concat(sem.map(function(s){return s.t[c[1]]})) })));
    h+='<h3>Resumen financiero</h3>'+tabla(['Concepto','Histórico '+nombre],FINANZAS.filter(function(f){return f[0]!=='Monto de apuesta'}).map(function(f){return [f[0],f[1](total)]}));
    h+='<h3>Desglose financiero semanal</h3>'+tabla(['Concepto'].concat(cabSem),[
      fila('Monto de apuesta',function(t){return $$(t.monto)}), fila('Ganancias',function(t){return $$(t.gan)}),
      fila('Pérdidas',function(t){return $$(t.per)}), fila('Resultado neto',function(t){return neto(t.neto)}),
      fila('Capital acumulado',function(t){return $$(t.fin)})]);
    h+='<h3>Detalle por semana</h3>'+sem.map(function(s,i){
      return '<details class="sem"'+(s.filas.length?' open':'')+'><summary>Semana '+(i+1)+': '+s.periodo+' de '+nombre.toLowerCase()+' ('+s.t.total+' apuestas)</summary><div class="vs">'+
        tabla(['Concepto','Resultado'],CONTEO.map(function(c){return [c[0],s.t[c[1]]]}))+
        tabla(['Concepto','Resultado'],FINANZAS.map(function(f){return [f[0],f[1](s.t)]}))+'</div></details>';
    }).join('');
    caja.innerHTML=h;
  }

  window.REPORTE=function(filas,calc,mes){ datos=filas.map(function(a){return {a:a,c:calc(a)}}); mesFiltro=mes; pintar() };
  var inp=$('repCapital');
  if(inp){ inp.value=capital; inp.addEventListener('input',function(){
    var v=parseFloat(inp.value); if(!(v>0)) return; capital=v;
    try{localStorage.setItem(KEY,String(v))}catch(e){} pintar();
  }) }
})();

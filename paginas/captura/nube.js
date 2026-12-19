// Sincroniza el registro de apuestas con Google Sheets (ver google/Code.gs).
(function(){
  // Conexión fija: llena estos dos datos y la página se conecta sola
  var URL_FIJA='https://script.google.com/macros/s/AKfycbzajlgzGuim9848nSaJubRKeabDv6u1KlZ4QYSX9cusE636bF1f0byo95tsXZ6qi-65/exec';     // URL de Apps Script (termina en /exec)
  var CLAVE_FIJA='AlexoGI18012001';   // la misma CLAVE que pusiste en Code.gs
  var CFG='tenis_nube', cfg={url:'',clave:'',borrados:[]}, foto={}, api=null, gen=0, ocupado=false, espera=null;
  try{ Object.assign(cfg,JSON.parse(localStorage.getItem(CFG)||'{}')) }catch(e){}
  if(URL_FIJA&&CLAVE_FIJA){
    cfg.url=URL_FIJA; cfg.clave=CLAVE_FIJA;
    ['nubeUrl','nubeClave','nubeConectar'].forEach(function(i){ document.getElementById(i).style.display='none' });
  }
  var $=function(i){return document.getElementById(i)};
  function guardarCfg(){ try{localStorage.setItem(CFG,JSON.stringify(cfg))}catch(e){} }
  function estado(t){ $('nubeEstado').textContent=t }
  function huella(a){ var c=Object.assign({},a); delete c.mod; delete c.id; delete c.n; return JSON.stringify(c) }
  function ponerIds(filas){
    filas.forEach(function(a){ if(!a.id) a.id='L'+a.n+'|'+(a.fecha||'')+'|'+(a.apuesta||'') });
  }
  function tomarFoto(filas){ foto={}; filas.forEach(function(a){ foto[a.id]={n:a.n,h:huella(a),mod:a.mod||0} }) }

  // se llama cada vez que guardas, editas, borras o cargas un respaldo
  function cambio(filas){
    var ahora=Date.now(), porN={}, vivos={};
    for(var id in foto) porN[foto[id].n]=id;
    filas.forEach(function(a){
      if(!a.id) a.id=porN[a.n]||(ahora.toString(36)+Math.random().toString(36).slice(2,8));
      var f=foto[a.id]; a.mod=(f&&f.h===huella(a))?f.mod:ahora; vivos[a.id]=true;
    });
    for(var k in foto) if(!vivos[k]) cfg.borrados.push({id:k,borrado:true,mod:ahora});
    guardarCfg(); tomarFoto(filas); gen++;
    clearTimeout(espera); espera=setTimeout(sincronizar,800);
  }

  function sincronizar(){
    if(!api||!cfg.url) return;
    if(ocupado){ clearTimeout(espera); espera=setTimeout(sincronizar,1500); return }
    ocupado=true; var g=gen; estado('Sincronizando...');
    fetch(cfg.url,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},
      body:JSON.stringify({clave:cfg.clave,filas:api.filas(),borrados:cfg.borrados,tabla:api.tabla()})})
    .then(function(r){return r.json()})
    .then(function(r){
      ocupado=false;
      if(r.error){ estado('Error: '+r.error); return }
      if(g!==gen){ sincronizar(); return }   // hubo cambios mientras tanto
      var antes=JSON.stringify(api.tabla());
      cfg.borrados=[]; guardarCfg(); tomarFoto(r.filas); api.poner(r.filas);
      if(JSON.stringify(api.tabla())!==antes){ gen++; sincronizar(); return }  // refresca la pestaña Registro
      estado('Sincronizado '+new Date().toLocaleTimeString()+' ('+r.filas.length+' apuestas)');
    })
    .catch(function(){ ocupado=false; estado('Sin conexión con la hoja: quedó guardado en este navegador.') });
  }

  window.NUBE={
    cambio:cambio,
    cargado:function(a){ api=a; var f=api.filas(); ponerIds(f); tomarFoto(f); sincronizar() }
  };
  $('nubeUrl').value=cfg.url; $('nubeClave').value=cfg.clave;
  if(!cfg.url) estado('Sin conectar.');
  $('nubeConectar').addEventListener('click',function(){
    cfg.url=$('nubeUrl').value.trim(); cfg.clave=$('nubeClave').value; guardarCfg();
    if(!/^https:\/\/script\.google\.com\/.+\/exec$/.test(cfg.url)){ estado('La URL debe empezar con https://script.google.com y terminar en /exec'); return }
    sincronizar();
  });
  window.addEventListener('focus',sincronizar);
})();

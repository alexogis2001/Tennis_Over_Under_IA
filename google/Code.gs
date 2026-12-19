// Registro de apuestas en Google Sheets. Pégalo en Extensiones > Apps Script.
const CLAVE = 'AlexoGI18012001';

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    const p = JSON.parse(e.postData.contents);
    if (p.clave !== CLAVE) return salida({error: 'Clave incorrecta'});
    lock.waitLock(20000);

    const datos = hoja('Datos');
    const todo = {};
    if (datos.getLastRow() > 0)
      datos.getRange(1, 1, datos.getLastRow(), 1).getValues().forEach(function (f) {
        if (f[0]) { const a = JSON.parse(f[0]); todo[a.id] = a; }
      });
    // gana el cambio más reciente; las borradas quedan marcadas
    (p.filas || []).concat(p.borrados || []).forEach(function (a) {
      if (!todo[a.id] || (a.mod || 0) > (todo[a.id].mod || 0)) todo[a.id] = a;
    });

    const lista = Object.keys(todo).map(function (k) { return todo[k]; });
    const vivas = lista.filter(function (a) { return !a.borrado; })
      .sort(function (a, b) { return a.n - b.n || (a.mod || 0) - (b.mod || 0); });
    // dos computadoras pudieron usar el mismo número: se renumera la segunda
    const usados = {};
    let max = vivas.reduce(function (m, a) { return Math.max(m, a.n); }, 0);
    vivas.forEach(function (a) { if (usados[a.n]) a.n = ++max; usados[a.n] = true; });

    datos.clearContents();
    if (lista.length)
      datos.getRange(1, 1, lista.length, 1).setValues(lista.map(function (a) { return [JSON.stringify(a)]; }));
    if (p.tabla && p.tabla.length) escribirTabla(p.tabla);
    return salida({filas: vivas});
  } catch (err) {
    return salida({error: String(err)});
  } finally {
    lock.releaseLock();
  }
}

// Escribe la tabla legible (las 30 columnas) que arma la página
function escribirTabla(tabla) {
  const h = hoja('Registro');
  h.clearContents();
  const limpia = tabla.map(function (f) {
    return f.map(function (v) { return /^[=+@-]/.test(v) ? "'" + v : v; });
  });
  h.getRange(1, 1, limpia.length, limpia[0].length).setValues(limpia);
  h.setFrozenRows(1);
}

function hoja(nombre) {
  const libro = SpreadsheetApp.getActiveSpreadsheet();
  return libro.getSheetByName(nombre) || libro.insertSheet(nombre);
}

function salida(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
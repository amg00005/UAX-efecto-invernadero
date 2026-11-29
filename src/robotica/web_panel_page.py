"""Página única del panel web de H3: HTML, CSS y JS embebidos, sin dependencias.

Los datos del robot se escriben siempre con ``textContent`` (nunca con HTML
interpretado) para evitar XSS. El token llega por ``?clave=...``, se guarda solo
en memoria y se envía en la cabecera ``X-Panel-Token``.
"""

PAGE_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Panel PiCar-X</title>
<style>
*{box-sizing:border-box}
body{margin:0;padding:8px;background:#000;color:#fff;font-family:system-ui,sans-serif;font-size:18px}
h1{font-size:20px;margin:4px 0 8px}
.caja{border:2px solid #888;border-radius:8px;padding:8px;margin:8px 0;background:#111}
.caja h2{font-size:14px;margin:0 0 4px;color:#ccc;text-transform:uppercase}
.valor{font-size:22px;font-weight:bold;word-break:break-word}
.peq{font-size:15px;color:#ddd;word-break:break-word}
.ok{border-color:#0f0}.aviso{border-color:#fc0}.mal{border-color:#f33;background:#300}
#enlace{display:none;border:4px solid #f33;background:#a00;color:#fff;padding:12px;font-size:26px;font-weight:bold;text-align:center;border-radius:8px}
#parada{display:block;width:100%;min-height:120px;font-size:40px;font-weight:bold;background:#d00;color:#fff;border:4px solid #fff;border-radius:12px;margin:8px 0}
#inicio{display:block;width:100%;min-height:60px;font-size:24px;background:#064;color:#fff;border:2px solid #0f0;border-radius:8px}
#parada:active{background:#800}
#foto{display:block;max-width:100%;height:auto;border-radius:4px}
#lista_inc{margin:0;padding-left:20px}
#oculta{display:none;border:4px solid #fc0;background:#850;color:#fff;padding:12px;font-size:28px;font-weight:bold;text-align:center;border-radius:8px;margin:8px 0}
#inicio:disabled{background:#333;border-color:#666;color:#aaa}
#inicio_motivo{min-height:1.4em;font-size:16px;color:#fc0}
#msg{min-height:1.4em;font-size:16px;color:#ff0}
</style>
</head>
<body>
<h1>Panel PiCar-X (H3)</h1>
<div id="enlace" role="alert">ENLACE PERDIDO &mdash; la parada autom&aacute;tica est&aacute; prevista pero no confirmada. Use el interruptor de la HAT.<div class="peq" id="ultimo"></div></div>
<div id="oculta" role="alert"></div>
<button id="parada" type="button">PARADA</button>
<div id="msg" aria-live="polite"></div>
<div class="caja" id="c_parada"><h2>Estado de parada</h2><div class="valor" id="parada_estado">-</div><div class="peq" id="parada_det"></div></div>
<div class="caja"><h2>Misi&oacute;n</h2><div class="valor" id="fase">-</div><div class="peq" id="motivo"></div><div class="peq" id="mov"></div><div class="peq" id="hora"></div></div>
<div class="caja" id="c_dist"><h2>Distancia</h2><div class="valor" id="dist">-</div><div class="peq" id="dist_det"></div></div>
<div class="caja"><h2>Decisi&oacute;n local</h2><div class="valor" id="dec">-</div><div class="peq" id="dec_det"></div></div>
<div class="caja" id="c_api"><h2>API externa</h2><div class="valor" id="api">-</div><div class="peq" id="api_det"></div></div>
<div class="caja"><h2>Conexi&oacute;n robot</h2><div class="valor" id="con">-</div><div class="peq" id="evento"></div></div>
<div class="caja"><h2>&Uacute;ltima inspecci&oacute;n</h2><img id="foto" alt="Foto de la &uacute;ltima inspecci&oacute;n" hidden><div class="peq" id="foto_txt">Sin foto</div></div>
<div class="caja"><h2>Incidencias</h2><ol id="lista_inc"></ol><div class="peq" id="inc_txt">Sin incidencias</div></div>
<button id="inicio" type="button" disabled>INICIO</button>
<div id="inicio_motivo" aria-live="polite">Esperando enlace con el robot...</div>
<script>
"use strict";
var HEARTBEAT_MS = 250, POLL_MS = 500, LOST_MS = 1000, TIMEOUT_MS = 800, HIDDEN_NOTE_MS = 5000;
var token = new URLSearchParams(location.search).get("clave") || "";
if (token && window.history && history.replaceState) { history.replaceState(null, "", location.pathname); }
var lastOk = Date.now(), lastDataTime = "sin datos", lost = false;
var beatOkAt = 0, stateOkAt = 0, instanceId = null, noteTimer = null;

function $(id) { return document.getElementById(id); }
function put(id, text) { $(id).textContent = (text === undefined || text === null || text === "") ? "-" : String(text); }
function mark(id, cls) { $(id).className = "caja " + cls; }

function call(method, path, body) {
  var ctl = new AbortController();
  var timer = setTimeout(function () { ctl.abort(); }, TIMEOUT_MS);
  var opts = { method: method, headers: { "X-Panel-Token": token }, signal: ctl.signal, cache: "no-store" };
  if (body !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
  return fetch(path, opts).then(function (r) {
    clearTimeout(timer);
    return r.json().then(function (j) { return { status: r.status, data: j }; });
  }, function (e) { clearTimeout(timer); throw e; });
}

function randomId() {
  if (window.crypto && crypto.randomUUID) { return crypto.randomUUID().replace(/[^A-Za-z0-9_-]/g, ""); }
  var abc = "abcdefghijklmnopqrstuvwxyz0123456789", s = "i";
  for (var i = 0; i < 24; i++) { s += abc.charAt(Math.floor(Math.random() * abc.length)); }
  return s;
}

function renderStop(s) {
  var on = s.stop_latched === true;
  put("parada_estado", on ? "PARADA ENCLAVADA" : "Sin parada");
  put("parada_det", on ? "Fuente: " + (s.stop_source || "-") + " | Motivo: " + (s.stop_reason || "-") : "");
  mark("c_parada", on ? "mal" : "ok");
}

function renderDistance(s) {
  var st = s.distance_state || "-";
  var cm = (typeof s.distance_cm === "number") ? s.distance_cm.toFixed(1) + " cm" : "sin valor";
  put("dist", cm + " (" + st + ")");
  put("dist_det", "Medida: " + (s.distance_observed_at || "-"));
  mark("c_dist", st === "FRESH" ? "ok" : (st === "-" ? "aviso" : "mal"));
}

function renderApi(s) {
  var down = s.api_state === "UNAVAILABLE" || s.api_state === "API_NO_DISPONIBLE";
  var r = (s.api_report && typeof s.api_report === "object") ? s.api_report : null, txt = "";
  var ms = (r && typeof r.latency_ms === "number") ? " | " + r.latency_ms.toFixed(0) + " ms" : "";
  put("api", down ? "API_NO_DISPONIBLE (" + ((r && r.reason) || "-") + ")" : s.api_state);
  if (down) {
    txt = "Motivo: " + ((r && r.reason) || "-") + ms;
  } else if (r) {
    txt = "Riesgo: " + (r.riesgo || "-") + " | Observaci\\u00f3n: " + (r.observacion || "-") + " | Recomendaci\\u00f3n: " + (r.recomendacion || "-") + " | Motivo: " + (r.reason || "-") + ms;
  }
  put("api_det", txt);
  mark("c_api", down ? "mal" : (s.api_state === "AVAILABLE" ? "ok" : "aviso"));
}

function render(s) {
  put("fase", s.mission_phase);
  put("motivo", s.mission_reason);
  put("mov", "Movimiento: " + (s.motion_state || "-") + (typeof s.elapsed_s === "number" ? " | " + s.elapsed_s.toFixed(1) + " s" : ""));
  put("hora", "Hora robot: " + (s.recorded_at || s.server_time || "-"));
  put("dec", s.local_decision);
  var conf = (typeof s.local_confidence === "number") ? s.local_confidence.toFixed(2) : "-";
  var lat = (typeof s.local_latency_ms === "number") ? s.local_latency_ms.toFixed(0) + " ms" : "-";
  var cat = s.local_category ? "Clase: " + s.local_category + " | " : "";
  var why = s.local_reason ? " | Motivo: " + s.local_reason : "";
  put("dec_det", cat + "Confianza: " + conf + " | Latencia: " + lat + why);
  put("con", s.link_connected === false ? "Enlace del robot: DESCONECTADO" : (s.link_connected === true ? "Enlace del robot: CONECTADO" : "-"));
  put("evento", s.waiting_round_confirmation === true ? "Coloca el robot en la salida y pulsa R en la terminal" : (s.last_event ? "Evento: " + s.last_event : ""));
  renderStop(s); renderDistance(s); renderApi(s);
}

var photoKey = null, photoUrl = null, photoBusy = false, photoRetryAt = 0, PHOTO_RETRY_MS = 10000, INC_MS = 5000, PHOTO_TIMEOUT_MS = 4000;

function photoKeyOf(s) {
  return JSON.stringify([s.local_photos, s.local_decision, s.local_category, s.local_confidence]);
}

function showPhoto(url) {
  var img = $("foto");
  if (photoUrl) { URL.revokeObjectURL(photoUrl); }
  photoUrl = url;
  if (url) { img.src = url; img.hidden = false; put("foto_txt", ""); }
  else { img.hidden = true; img.removeAttribute("src"); put("foto_txt", "Sin foto"); }
}

function loadPhoto(key) {
  if (photoBusy) { return; }
  photoBusy = true;
  var ctl = new AbortController();
  var timer = setTimeout(function () { ctl.abort(); }, PHOTO_TIMEOUT_MS);
  fetch("/api/foto", { headers: { "X-Panel-Token": token }, cache: "no-store", signal: ctl.signal }).then(function (r) {
    if (r.status === 200) { return r.blob().then(function (b) { photoKey = key; showPhoto(URL.createObjectURL(b)); }); }
    if (r.status === 404) { photoKey = key; showPhoto(null); return; }
    photoRetryAt = Date.now() + PHOTO_RETRY_MS;
  }).catch(function () { photoRetryAt = Date.now() + PHOTO_RETRY_MS; }).then(function () { clearTimeout(timer); photoBusy = false; });
}

function maybePhoto(s) {
  var key = photoKeyOf(s);
  if (key !== photoKey && Date.now() >= photoRetryAt) { loadPhoto(key); }
}

function renderIncidents(list) {
  var ol = $("lista_inc");
  while (ol.firstChild) { ol.removeChild(ol.firstChild); }
  for (var i = 0; i < list.length; i++) {
    var it = list[i], li = document.createElement("li");
    var conf = (typeof it.confianza === "number") ? it.confianza.toFixed(2) : "-";
    li.className = "peq";
    li.textContent = (it.hora || "-") + " | " + (it.estacion || "-") + " | " + (it.categoria || "-") + " | conf " + conf + " | " + (it.estado || "-") + " | " + (it.id || "-");
    ol.appendChild(li);
  }
  put("inc_txt", list.length ? "" : "Sin incidencias");
}

function pollIncidents() {
  if (document.hidden) { return; }
  fetch("/api/incidencias", { headers: { "X-Panel-Token": token }, cache: "no-store" }).then(function (r) {
    return r.json().then(function (j) {
      if (r.status === 200 && j && Array.isArray(j.incidencias)) {
        renderIncidents(j.incidencias);
        if (j.error) { put("inc_txt", "Incidencias no disponibles"); }
      }
    });
  }).catch(function () {});
}

function resetView() {
  render({}); renderIncidents([]); photoKey = null; showPhoto(null);
}

function onInstance(id) {
  if (typeof id !== "string" || id === "") { return; }
  if (instanceId !== null && id !== instanceId) {
    resetView();
    put("msg", "Nueva misi\\u00f3n conectada");
  }
  instanceId = id;
}

function startBlockReason() {
  var now = Date.now();
  if (document.hidden) { return "Pesta\\u00f1a en segundo plano: vuelva a esta pesta\\u00f1a."; }
  if (now - beatOkAt >= LOST_MS) { return "Sin latidos aceptados por el robot en el \\u00faltimo segundo."; }
  if (now - stateOkAt >= LOST_MS) { return "Sin estado reciente del robot (m\\u00e1s de 1 s)."; }
  return "";
}

function updateStart() {
  var why = startBlockReason();
  $("inicio").disabled = why !== "";
  $("inicio_motivo").textContent = why;
}

var REJECT_HELP = {
  LINK_NOT_ALIVE: "El robot no ve latidos recientes de esta pesta\\u00f1a. Mantenga esta pesta\\u00f1a visible, espere a que el enlace est\\u00e9 vivo y pulse INICIO otra vez.",
  STOP_LATCHED: "Hay una parada enclavada. Rev\\u00edsela y rearme antes de iniciar."
};

function rejectText(reason) {
  var help = REJECT_HELP[reason] || "El robot no ha aceptado el inicio. Compruebe el estado y reint\\u00e9ntelo.";
  return "INICIO RECHAZADO (" + reason + "): " + help;
}

function onVisibility() {
  var note = $("oculta");
  if (document.hidden) { return; }
  note.textContent = "PESTA\\u00d1A EN SEGUNDO PLANO: el robot se parar\\u00e1";
  note.style.display = "block";
  if (noteTimer) { clearTimeout(noteTimer); }
  noteTimer = setTimeout(function () { note.style.display = "none"; }, HIDDEN_NOTE_MS);
  beat(); poll(); updateStart();
}

function checkLink() {
  var gap = Date.now() - lastOk;
  lost = gap > LOST_MS;
  $("enlace").style.display = lost ? "block" : "none";
  updateStart();
  put("ultimo", "\\u00daltimo dato: " + lastDataTime);
}

function poll() {
  if (document.hidden) { return; }
  call("GET", "/api/estado").then(function (r) {
    if (r.status === 200) {
      if (lost) { put("msg", "Contacto recuperado: latidos y sondeo reanudados."); }
      onInstance(r.data.instance_id);
      lastOk = stateOkAt = Date.now(); lastDataTime = r.data.server_time || new Date().toISOString(); render(r.data); maybePhoto(r.data); updateStart(); }
    else { put("msg", "Acceso denegado (token) o error " + r.status); }
  }, function () {});
}

function beat() {
  call("POST", "/api/latido", {}).then(function (r) { if (r.status === 200) { lastOk = Date.now(); if (r.data && r.data.accepted === true) { beatOkAt = lastOk; } } }, function () {});
}

$("parada").addEventListener("click", function () {
  put("msg", "Enviando PARADA...");
  call("POST", "/api/parada", { id: randomId() }).then(function (r) {
    put("msg", "PARADA: " + (r.data.reason || r.status));
  }, function () { put("msg", "No se pudo contactar con el robot: deber\\u00eda detenerse por p\\u00e9rdida de enlace, pero no est\\u00e1 confirmado. Use el interruptor de la HAT."); });
});

$("inicio").addEventListener("click", function () {
  if (!window.confirm("\\u00bfZona despejada y persona junto al robot?")) { return; }
  call("POST", "/api/inicio", { id: randomId() }).then(function (r) {
    var ok = r.data && r.data.accepted === true, reason = (r.data && r.data.reason) || r.status;
    put("msg", ok ? "INICIO: " + reason : rejectText(reason));
  }, function () { put("msg", "No se pudo enviar INICIO."); });
});

document.addEventListener("visibilitychange", onVisibility);
setInterval(beat, HEARTBEAT_MS);
setInterval(poll, POLL_MS);
setInterval(checkLink, 250);
setInterval(pollIncidents, INC_MS);
beat(); poll(); pollIncidents();
</script>
</body>
</html>
"""

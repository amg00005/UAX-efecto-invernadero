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
#cab{border:4px solid #36f;background:#124;border-radius:8px;padding:8px;margin:8px 0;text-align:center}
#cab.f_ok{border-color:#0f0;background:#052}#cab.f_mal{border-color:#f33;background:#500}#cab.f_aviso{border-color:#fc0;background:#540}
#fase_g{font-size:34px;font-weight:bold;word-break:break-word}
#revisada_caja{display:none;border:4px solid #f33;background:#500;border-radius:8px;padding:10px;margin:8px 0;font-size:22px;font-weight:bold}
#revisada{display:block;width:100%;min-height:64px;margin-top:8px;font-size:20px;font-weight:bold;background:#a00;color:#fff;border:3px solid #fff;border-radius:8px}
#lista_ev{margin:0;padding-left:20px}
#frec.ok{color:#0f0}#frec.mal{color:#f66}
#bateria_baja,#avisos{color:#fc0;font-weight:bold}
#sim{border:4px dashed #fc0;background:#850;color:#fff;padding:8px;font-size:22px;font-weight:bold;text-align:center;border-radius:8px;margin:8px 0}
#msg{min-height:1.4em;font-size:16px;color:#ff0}
</style>
</head>
<body>
<h1>Panel PiCar-X (H3)</h1>
<div id="sim" role="status" hidden>SIMULACI&Oacute;N &mdash; no hay robot</div>
<div id="enlace" role="alert">ENLACE PERDIDO &mdash; la parada autom&aacute;tica est&aacute; prevista pero no confirmada. Use el interruptor de la HAT.<div class="peq" id="ultimo"></div></div>
<div id="oculta" role="alert"></div>
<button id="parada" type="button">PARADA</button>
<div id="msg" aria-live="polite"></div>
<div id="cab" role="status"><div id="fase_g">-</div><div class="valor" id="ronda"></div></div>
<div id="revisada_caja" role="alert"><span id="revisada_titulo">INCIDENCIA ABIERTA: revisad la bah&iacute;a</span><div class="peq" id="revisada_hora"></div><button id="revisada" type="button">Incidencia revisada (no mueve el robot)</button><div class="peq" id="revisada_res" aria-live="polite"></div></div>
<div class="caja" id="c_stopinfo" hidden><h2>Parada aplicada</h2><div class="valor" id="stop_ms"></div><div class="peq" id="stop_enlace"></div></div>
<div class="caja" id="c_parada"><h2>Estado de parada</h2><div class="valor" id="parada_estado">-</div><div class="peq" id="parada_det"></div></div>
<div class="caja"><h2>Misi&oacute;n</h2><div class="valor" id="fase">-</div><div class="peq" id="motivo"></div><div class="peq" id="mov"></div><div class="peq" id="hora"></div></div>
<div class="caja" id="c_dist"><h2>Distancia</h2><div class="valor" id="dist">-</div><div class="peq" id="dist_det"></div></div>
<div class="caja"><h2>Decisi&oacute;n local</h2><div class="valor" id="dec">-</div><div class="peq" id="dec_det"></div></div>
<div class="caja" id="c_api"><h2>API externa</h2><div class="valor" id="api">-</div><div class="peq" id="api_det"></div></div>
<div class="caja"><h2>Conexi&oacute;n robot</h2><div class="valor" id="con">-</div><div class="peq" id="evento"></div><div class="peq" id="bateria"></div><div class="peq" id="bateria_baja"></div><div class="peq" id="avisos"></div><div class="peq" id="frec">Frecuencia: esperando datos...</div></div>
<div class="caja"><h2>Historial de eventos</h2><ol id="lista_ev"></ol><div class="peq" id="ev_txt">Sin eventos</div></div>
<div class="caja"><h2>&Uacute;ltima inspecci&oacute;n</h2><img id="foto" alt="Foto de la &uacute;ltima inspecci&oacute;n" hidden><div class="peq" id="foto_txt">Sin foto</div><div class="peq" id="foto_hora"></div></div>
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

var PHASE_CLASS = { "BAH\\u00cdA LIMPIA": "f_ok", "INCIDENCIA REVISADA": "f_ok", "INCIDENCIA ABIERTA": "f_mal", "PARADA": "f_mal", "OBST\\u00c1CULO": "f_aviso", "ESPERA": "f_aviso" };
var WINDOW_MS = 60000, arrivals = [];

function hhmmss(iso) {
  if (typeof iso !== "string" || iso === "") { return "-"; }
  var d = new Date(iso);
  if (isNaN(d.getTime())) { return iso.slice(0, 19); }
  function p(n) { return (n < 10 ? "0" : "") + n; }
  return p(d.getHours()) + ":" + p(d.getMinutes()) + ":" + p(d.getSeconds());
}

function show(id, on) { $(id).hidden = !on; }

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
  var at = r && (r.at || r.observed_at || r.reported_at);
  var hora = at ? " | Hora: " + hhmmss(at) : "";
  if (s.api_state === "RETRYING") {
    put("api", "API_NO_DISPONIBLE \\u00b7 reintentando (intento " + (s.api_attempts === undefined ? "-" : s.api_attempts) + ", pr\\u00f3ximo en " + (typeof s.api_next_retry_s === "number" ? s.api_next_retry_s.toFixed(1) : "-") + " s) \\u00b7 se conserva la decisi\\u00f3n local");
    put("api_det", "");
    mark("c_api", "aviso");
    return;
  }
  put("api", down ? "API_NO_DISPONIBLE (" + ((r && r.reason) || "-") + ")" : s.api_state);
  if (down) {
    txt = "Motivo: " + ((r && r.reason) || "-") + ms;
  } else if (r) {
    txt = "Riesgo: " + (r.riesgo || "-") + " | Observaci\\u00f3n: " + (r.observacion || "-") + " | Recomendaci\\u00f3n: " + (r.recomendacion || "-") + " | Motivo: " + (r.reason || "-") + ms;
  }
  put("api_det", txt ? txt + hora : "");
  mark("c_api", down ? "mal" : (s.api_state === "AVAILABLE" ? "ok" : "aviso"));
}

function renderHeader(s) {
  var label = (typeof s.phase_label === "string" && s.phase_label) ? s.phase_label : (s.mission_phase || "-");
  var hasRound = typeof s.ronda === "number" && typeof s.rondas === "number";
  put("fase_g", label);
  $("cab").className = PHASE_CLASS[label] || "";
  put("ronda", hasRound ? "Ronda " + s.ronda + "/" + s.rondas : "");
  $("ronda").style.display = hasRound ? "block" : "none";
}

function renderEvents(s) {
  var ol = $("lista_ev"), list = Array.isArray(s.events) ? s.events : [];
  while (ol.firstChild) { ol.removeChild(ol.firstChild); }
  for (var i = list.length - 1; i >= 0; i--) {
    var e = list[i] || {}, li = document.createElement("li");
    li.className = "peq";
    li.textContent = hhmmss(e.t) + " " + (e.event === undefined ? "-" : e.event);
    ol.appendChild(li);
  }
  put("ev_txt", list.length ? "" : "Sin eventos");
}

function renderAck(s) {
  var on = s.waiting_incident_ack === true;
  var reviewed = s.final_state === "INCIDENCIA_REVISADA" && !!s.incident_ack_at;
  $("revisada_caja").style.display = on || reviewed ? "block" : "none";
  $("revisada").style.display = on ? "block" : "none";
  put("revisada_titulo", reviewed && !on ? "INCIDENCIA REVISADA" : "INCIDENCIA ABIERTA: revisad la bah\u00eda");
  put("revisada_hora", reviewed ? "Revisada a las " + hhmmss(s.incident_ack_at) : "");
}

function renderStopInfo(s) {
  var ms = (typeof s.stop_applied_ms === "number") ? s.stop_applied_ms : null;
  var age = (typeof s.link_lost_age_s === "number") ? s.link_lost_age_s : null;
  show("c_stopinfo", ms !== null || age !== null);
  put("stop_ms", ms !== null ? "Parada aplicada en " + ms.toFixed(0) + " ms (software)" + (s.stop_requested_at ? " \\u00b7 pedida a las " + hhmmss(s.stop_requested_at) : "") : "");
  put("stop_enlace", age !== null ? "latido perdido a los " + age.toFixed(1) + " s" : "");
}

function renderBattery(s) {
  var v = (typeof s.battery_v === "number") ? s.battery_v : null;
  put("bateria", v !== null ? "Bater\\u00eda " + v.toFixed(2).replace(".", ",") + " V" : "");
  put("bateria_baja", v !== null && s.battery_low === true ? "BATER\\u00cdA BAJA" : "");
  var avisos = [];
  if (typeof s.sensor_warning === "string" && s.sensor_warning) { avisos.push(s.sensor_warning); }
  if (s.telemetry_ok === false) { avisos.push("AVISO: la telemetr\\u00eda ha dejado de guardarse; la misi\\u00f3n sigue"); }
  put("avisos", avisos.join(" | "));
}

function renderFreq() {
  var now = Date.now(), el = $("frec");
  while (arrivals.length && now - arrivals[0] > WINDOW_MS) { arrivals.shift(); }
  if (!arrivals.length) { el.textContent = "Frecuencia: esperando datos..."; el.className = "peq"; return; }
  var sum = 0, max = 0;
  for (var i = 1; i < arrivals.length; i++) { var d = arrivals[i] - arrivals[i - 1]; sum += d; if (d > max) { max = d; } }
  var age = now - arrivals[arrivals.length - 1];
  if (age > max) { max = age; }
  var mean = arrivals.length > 1 ? Math.round(sum / (arrivals.length - 1)) : 0;
  el.textContent = "Actualizado hace " + age + " ms \\u00b7 intervalo medio " + mean + " ms \\u00b7 m\\u00e1ximo " + max + " ms (\\u00faltimos 60 s)";
  el.className = "peq " + (max <= 1000 ? "ok" : "mal");
}

function render(s) {
  show("sim", s.simulated === true);
  renderHeader(s); renderEvents(s); renderAck(s); renderStopInfo(s); renderBattery(s);
  put("fase", s.mission_phase);
  put("motivo", s.mission_reason);
  put("mov", "Movimiento: " + (s.motion_state || "-") + (typeof s.elapsed_s === "number" ? " | " + s.elapsed_s.toFixed(1) + " s" : ""));
  put("hora", "Hora robot: " + (s.recorded_at || s.server_time || "-"));
  put("dec", s.local_decision);
  var conf = (typeof s.local_confidence === "number") ? s.local_confidence.toFixed(2) : "-";
  var lat = (typeof s.local_latency_ms === "number") ? s.local_latency_ms.toFixed(0) + " ms" : "-";
  var cat = s.local_category ? "Clase: " + s.local_category + " | " : "";
  var why = s.local_reason ? " | Motivo: " + s.local_reason : "";
  var decAt = s.local_decision_at || s.local_observed_at;
  put("dec_det", cat + "Confianza: " + conf + " | Latencia: " + lat + why + (decAt ? " | Hora: " + hhmmss(decAt) : ""));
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
  if (url) { img.src = url; img.hidden = false; put("foto_txt", ""); put("foto_hora", "Foto recibida a las " + hhmmss(new Date().toISOString())); }
  else { img.hidden = true; img.removeAttribute("src"); put("foto_txt", "Sin foto"); put("foto_hora", ""); }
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
  renderFreq();
}

function poll() {
  if (document.hidden) { return; }
  call("GET", "/api/estado").then(function (r) {
    if (r.status === 200) {
      if (lost) { put("msg", "Contacto recuperado: latidos y sondeo reanudados."); }
      onInstance(r.data.instance_id);
      lastOk = stateOkAt = Date.now(); arrivals.push(lastOk); lastDataTime = r.data.server_time || new Date().toISOString(); render(r.data); maybePhoto(r.data); updateStart(); }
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

$("revisada").addEventListener("click", function () {
  if (!window.confirm("\\u00bfConfirma que la bah\\u00eda ha sido revisada? Esto no mueve el robot.")) { return; }
  put("revisada_res", "Enviando...");
  call("POST", "/api/revisada", {}).then(function (r) {
    var d = r.data || {};
    put("revisada_res", (d.accepted === true ? "Revisada: " : "No aceptada: ") + (d.reason || r.status));
  }, function () { put("revisada_res", "No se pudo enviar la confirmaci\\u00f3n."); });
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

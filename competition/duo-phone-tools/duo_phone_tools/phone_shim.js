// A fake iPhone for Duo's tool scripts, run in node (or macOS `jsc`) by mock_exec.py. It answers `__native(name, argsJSON)`
// the way ToolPrimitivesPhone.swift / ToolPrimitivesPortable.swift / ToolPrimitivesPersonal.swift do over
// Tests/DuoCoreTests/FakePhoneServices.swift and FakePersonalStores, with a fixed clock and the world in world.json.
// mock_exec.py prepends `var __CFG = {...}` (world, fixtures, tool manifest, language, input) before this file.

var __RealDate = Date;
var __NOW = __CFG.nowMs;
(function () {
  function FakeDate() {
    var a = Array.prototype.slice.call(arguments);
    if (!(this instanceof FakeDate)) return new __RealDate(__NOW).toString();
    if (a.length === 0) return new __RealDate(__NOW);
    return new (Function.prototype.bind.apply(__RealDate, [null].concat(a)))();
  }
  FakeDate.prototype = __RealDate.prototype;
  FakeDate.now = function () { return __NOW; };
  FakeDate.UTC = __RealDate.UTC;
  FakeDate.parse = __RealDate.parse;
  Date = FakeDate;
})();

// Everything below is private to the shim, so a tool's own helpers (pad, denied, km...) can't shadow it.
var __S, __native;
(function () {
var __W = __CFG.world, __F = __CFG.fixtures || {}, __M = __CFG.manifest;
__S = { denial: null, effects: [], personalRead: false, calls: 0, per: {}, made: [], rnd: __CFG.seed >>> 0 };

function __fx(name) { return Object.prototype.hasOwnProperty.call(__F, name) ? __F[name] : undefined; }
function __J(v, d) { if (v === undefined) return d; if (typeof v === "string") { try { return JSON.parse(v); } catch (e) { return d; } } return v; }
function __err(msg) { var e = new Error(msg); e.__tool = true; return e; }
function bad(msg) { throw __err(msg); }
function denied(msg) { if (!__S.denial) __S.denial = "not allowed: " + msg; throw __err("not allowed: " + msg); }
function effect(kind, o) { o = o || {}; o.kind = kind; __S.effects.push(o); }
function has(p) { return __M.permissions.indexOf(p) >= 0; }
function spend(name, max) { __S.per[name] = (__S.per[name] || 0) + 1; if (__S.per[name] > max) denied(name + " at most " + max + " times a run"); }
function clamp(v, lo, hi) { return Math.min(Math.max(v, lo), hi); }
function int(v) { if (typeof v === "number") return Math.trunc(v); if (typeof v === "string" && v.trim() !== "" && !isNaN(Number(v))) return Math.trunc(Number(v)); return undefined; }
function num(v) { if (typeof v === "number") return v; return undefined; }
function boolv(v) { return typeof v === "boolean" ? v : undefined; }
function str(v) { return typeof v === "string" ? v : undefined; }
function fold(s) { return String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
function tr(en, es) { return __CFG.lang === "es" ? es : en; }
function confirm(question) { effect("asked", { question: question }); return __fx("@confirm") !== "no"; }
function faceID(reason) { return __fx("@faceID") !== "no"; }
function risky(question, reason) { if (!confirm(question)) return false; return faceID(reason); }
function rand() { __S.rnd = (Math.imul(__S.rnd, 1664525) + 1013904223) >>> 0; return __S.rnd; }

// ------------------------------------------------------------------------------------------------ dates
function pad(n, w) { n = String(n); while (n.length < (w || 2)) n = "0" + n; return n; }
function iso(ms) {
  var d = new __RealDate(ms), off = -d.getTimezoneOffset(), sign = off >= 0 ? "+" : "-"; off = Math.abs(off);
  return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "T" + pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" +
    pad(d.getSeconds()) + sign + pad(Math.floor(off / 60)) + ":" + pad(off % 60);
}
function startOfDay(ms) { var d = new __RealDate(ms); d.setHours(0, 0, 0, 0); return d.getTime(); }
function addDays(ms, n) { var d = new __RealDate(ms); d.setDate(d.getDate() + n); return d.getTime(); }
// ToolDates.value: epoch seconds, ISO with an offset, or local "yyyy-MM-dd'T'HH:mm(:ss)", "yyyy-MM-dd HH:mm", "yyyy-MM-dd".
function dateValue(v, name) {
  if (v === undefined || v === null) return null;
  if (typeof v === "number") return { ms: v * 1000, hasTime: true };
  var s = String(v).trim(); if (!s) return null;
  var m;
  if (/^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:?\d\d)$/.test(s)) return { ms: __RealDate.parse(s), hasTime: true };
  if ((m = /^(\d{4})-(\d\d)-(\d\d)[T ](\d\d):(\d\d)(?::(\d\d))?$/.exec(s))) return { ms: new __RealDate(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0)).getTime(), hasTime: true };
  if ((m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(s))) return { ms: new __RealDate(+m[1], +m[2] - 1, +m[3]).getTime(), hasTime: false };
  bad(name + " isn't a date like 2026-12-12T15:00");
}
function inWindow(ms, name) { if (ms < __NOW - 86400000 || ms > __NOW + 5 * 365.25 * 86400000) bad(name + " must be between yesterday and five years from now"); }
function span(a, defaultHours, maxDays) {
  var to = dateValue(a.to, "to"), from = dateValue(a.from, "from");
  var toMs = to ? to.ms : __NOW, fromMs = from ? from.ms : toMs - defaultHours * 3600000;
  if (!(toMs > fromMs)) bad("to must be after from");
  if (fromMs < __NOW - maxDays * 86400000 - 60000) bad("at most " + maxDays + " days back");
  return [fromMs, toMs];
}

// ------------------------------------------------------------------------------------------------ access
// PhoneAccess (+ the personal kinds). "@deny"/"@unavailable": comma lists of these names or aliases.
var __ALIAS = { location: ["locationWhenInUse", "locationAlways"], locationWhenInUse: ["locationWhenInUse"], locationAlways: ["locationAlways"],
  calendar: ["calendar"], calendars: ["calendar"], reminders: ["reminders"], contacts: ["contacts"], motion: ["motion"], health: ["health"],
  camera: ["camera"], notifications: ["notifications"], photos: ["photosAdd"], photosAdd: ["photosAdd"], nfc: ["nfc"], localNetwork: ["localNetwork"],
  local_network: ["localNetwork"], lan: ["localNetwork"] };
function __set(key) { var out = {}; String(__fx(key) || "").split(",").forEach(function (k) { k = k.trim(); (__ALIAS[k] || (k ? [k] : [])).forEach(function (x) { out[x] = true; }); }); return out; }
var __DENY = __set("@deny"), __UNAV = __set("@unavailable");
var __REFUSAL = {
  locationWhenInUse: "your location. Allow it in Settings > Duo > Location", locationAlways: "your location. Allow it in Settings > Duo > Location",
  motion: "your motion and fitness data. Allow it in Settings > Duo > Motion & Fitness", photosAdd: "Photos. Allow it in Settings > Duo > Photos",
  health: "Health data. Allow it in Health > Sharing > Apps > Duo", notifications: "notifications. Allow them in Settings > Duo > Notifications",
  camera: "the camera. Allow it in Settings > Duo > Camera", contacts: "your contacts. Allow it in Settings > Duo > Contacts" };
function authorize(kind) { if (__UNAV[kind]) return "unavailable"; return __DENY[kind] ? "denied" : "allowed"; }
function allow(kind) {
  var a = authorize(kind);
  if (a === "allowed") return;
  if (a === "unavailable") bad("not available: " + kind + " on this iPhone or build");
  bad("not allowed: Duo can't use " + __REFUSAL[kind] + ".");
}
function access(kind) { // personal data (ToolDataKind on iOS)
  if (authorize(kind) !== "allowed") { var n = { calendar: "Calendars", reminders: "Reminders", contacts: "Contacts" }[kind]; bad("not allowed: Duo can't see your " + n.toLowerCase() + ". Allow it in Settings > Duo > " + n + "."); }
}

// ------------------------------------------------------------------------------------------------ world
function hereLoc() {
  var h = __fx("@here");
  if (h) { var n = String(h).split(",").map(Number); return { latitude: n[0], longitude: n[1], accuracy: 12, altitude: null, speed: null }; }
  return { latitude: __W.here.lat, longitude: __W.here.lon, accuracy: __W.here.accuracy, altitude: __W.here.altitude, speed: __W.here.speed };
}
function dist(a, b) {
  var R = 6371000, r = Math.PI / 180, dLat = (b.latitude - a.latitude) * r, dLon = (b.longitude - a.longitude) * r;
  var x = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a.latitude * r) * Math.cos(b.latitude * r) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
  return 2 * R * Math.atan2(Math.sqrt(x), Math.sqrt(1 - x));
}
function round3(v) { return Math.round(v * 1000) / 1000; }
function mapsLink(lat, lon, label) { return "https://maps.apple.com/?ll=" + lat.toFixed(5) + "," + lon.toFixed(5) + (label ? "&q=" + encodeURIComponent(label) : ""); }
function locationJSON(l, precise) {
  var lat = precise ? Math.round(l.latitude * 1e5) / 1e5 : round3(l.latitude), lon = precise ? Math.round(l.longitude * 1e5) / 1e5 : round3(l.longitude);
  return { lat: lat, lon: lon, accuracy: precise ? Math.round(l.accuracy) : Math.round(Math.max(l.accuracy, 100)), precise: precise,
    altitude: precise ? (l.altitude == null ? null : Math.round(l.altitude)) : null, speed: l.speed == null ? null : Math.round(l.speed * 10) / 10,
    at: iso(__NOW), epoch: Math.round(__NOW / 1000), mapsURL: mapsLink(lat, lon) };
}
function placeJSON(p, from) {
  var o = { name: p.name, street: p.street || "", locality: p.locality || "", region: p.region || "", postalCode: p.postalCode || "",
    country: p.country || "", isoCountry: p.isoCountry || "", timeZone: p.timeZone || "", category: p.category || "" };
  if (p.lat != null) { o.lat = Math.round(p.lat * 1e5) / 1e5; o.lon = Math.round(p.lon * 1e5) / 1e5; if (from) o.meters = Math.round(dist(from, { latitude: p.lat, longitude: p.lon })); }
  return o;
}
function searchPlaces(query, limit) {
  var q = String(query).toLowerCase();
  if (__F["@search.*"] !== undefined) return __F["@search.*"] === "none" ? [] : __J(__F["@search.*"], []);
  for (var k in __F) if (k.indexOf("@search.") === 0 && q.indexOf(k.slice(8).toLowerCase()) >= 0) return __F[k] === "none" ? [] : __J(__F[k], []);
  var hits = __W.places.filter(function (e) { return e.words.some(function (w) { return q.indexOf(w) >= 0; }); }).map(function (e) { return e.place; });
  if (hits.length) return hits.slice(0, limit);
  return [{ name: query, street: "Gran Vía 28", locality: "Madrid", country: "Spain", isoCountry: "ES", lat: 40.42, lon: -3.702 }];
}
function travel(from, to, transport) {
  var meters = dist(from, to) * 1.3, speed = { automobile: 8, walking: 1.3, transit: 6 }[transport] || 8;
  return { seconds: meters / speed + 120, meters: meters };
}
var __fences = __J(__fx("@fences"), []);
var __notes = __J(__fx("@notifications"), []);
// "@pending": "a,b" = notifications tool.a and tool.b due in an hour (FakePhoneServices' @pending; the manifests' examples use it).
if (typeof __fx("@pending") === "string") __fx("@pending").split(",").forEach(function (x) { x = x.trim(); if (x) __notes.push({ id: "tool." + x, title: x, body: "", at: iso(__NOW + 3600 * 1000) }); });
var __clip = __fx("@clipboard") !== undefined ? __fx("@clipboard") : __W.clipboard;
function battery() {
  var b = { percent: __W.battery.percent, state: __W.battery.state, lowPowerMode: __W.battery.lowPowerMode, thermal: __W.battery.thermal };
  var v = __fx("@battery");
  if (v) { var p = String(v).split(" "); if (!isNaN(parseInt(p[0]))) b.percent = parseInt(p[0]); if (p.length > 1) b.state = p[1];
    if (v.indexOf("lowpower") >= 0) b.lowPowerMode = true; if (v.indexOf("hot") >= 0) b.thermal = "serious"; }
  return b;
}
function network() {
  var v = __fx("@network");
  if (!v) return { connected: true, interface: "wifi", expensive: false, constrained: false };
  var p = String(v).split(" ");
  return { connected: p[0] !== "none", interface: p[0], expensive: v.indexOf("expensive") >= 0 || p[0] === "cellular", constrained: v.indexOf("lowdata") >= 0 };
}
function tag() {
  var t = { records: __W.tag.records.slice(), writable: true, capacity: 504 };
  var v = __fx("@tag");
  if (v) t.records = String(v).split("|").map(function (r) { return (r.indexOf("http") === 0 || r.indexOf("://") >= 0) ? { type: "uri", value: r } : { type: "text", value: r, language: "en" }; });
  return t;
}
function week() { var v = __fx("@steps"); return v ? String(v).split(",").map(Number) : __W.stepsWeek; }
function stepsBetween(from, to) {
  var w = week(), total = 0;
  for (var i = 0; i < w.length; i++) {
    var start = addDays(startOfDay(__NOW), -(w.length - 1 - i)), end = addDays(start, 1);
    var upper = (i === w.length - 1 && to > start) ? end : Math.min(end, to);
    var overlap = Math.max(0, upper - Math.max(start, from));
    total += w[i] * Math.min(overlap / 86400000, 1);
  }
  var steps = Math.round(total);
  return { steps: steps, meters: steps * 0.74, floorsUp: Math.floor(steps / 1500), floorsDown: Math.floor(steps / 1600) };
}
function stepsJSON(s, from, to) { return { from: iso(from), to: iso(to), steps: s.steps, meters: Math.round(s.meters), floorsUp: s.floorsUp, floorsDown: s.floorsDown }; }
var __SCANS = __W.scanTexts;
function scanKind() { return __fx("@scan") || "receipt"; }
function codes() { var v = __fx("@codes"); return v ? String(v).split("|").map(function (c) { return { kind: "qr", value: c }; }) : __W.codes.slice(); }
function lanList() { return __fx("@lan") === "none" ? [] : __W.lan; }
function visitList() {
  if (__fx("@visits") === "none") return [];
  return __W.visits.map(function (v) { return { lat: v.lat, lon: v.lon, arrival: __NOW + v.arrivalHours * 3600000,
    departure: v.departureHours == null ? null : __NOW + v.departureHours * 3600000, place: v.place }; });
}
function store(tool) { var v = __fx("@store." + tool); return v === undefined ? {} : __J(v, {}); }
var __state = store(__M.id);
function fileIn(name) { return "/tmp/duo-run/" + __M.id + "/" + name; }
function readable(path) { if (!has("files.read")) denied("reading files"); if (__S.made.indexOf(path) < 0) denied("reading " + path.split("/").pop() + ", which it wasn't given"); return path; }

// Personal data.
function events() {
  var list = __fx("@events") !== undefined ? __J(__fx("@events"), []) : __W.events;
  return list.map(function (e) {
    var base = addDays(startOfDay(__NOW), e.day), start, end;
    if (e.allDay) { start = base; end = addDays(base, e.days || 1); }
    else { var hm = e.time.split(":"); start = base + (+hm[0]) * 3600000 + (+hm[1]) * 60000; end = start + (e.minutes || 60) * 60000; }
    return { id: e.id, title: e.title, start: start, end: end, allDay: !!e.allDay, calendarTitle: e.calendar || "Home", calendarID: (e.calendar || "Home").toLowerCase(),
      location: e.location || "", notes: e.notes || "", url: e.url || "", attendeeEmails: e.attendees || [], organizerIsMe: !!e.organizerIsMe,
      myStatus: e.myStatus || "accepted", recurring: !!e.recurring, availability: e.availability || "busy" };
  });
}
var __MEET = ["zoom.us", "meet.google.com", "teams.microsoft.com", "teams.live.com", "webex.com", "whereby.com", "around.co", "facetime.apple.com", "chime.aws", "gotomeeting.com", "meet.jit.si"];
function meetingURL(e) {
  function isMeeting(u) { var m = /^https:\/\/([^\/?#\s]+)/i.exec(u); if (!m) return false; var h = m[1].toLowerCase(); return __MEET.some(function (x) { return h === x || h.slice(-x.length - 1) === "." + x; }); }
  if (e.url && isMeeting(e.url)) return e.url;
  var texts = [e.location, e.notes];
  for (var i = 0; i < texts.length; i++) { var links = String(texts[i] || "").match(/https?:\/\/[^\s]+/g) || []; for (var j = 0; j < links.length; j++) if (isMeeting(links[j])) return links[j]; }
  return "";
}
function eventJSON(e, notes) {
  var domains = [];
  e.attendeeEmails.forEach(function (m) { var d = m.slice(m.lastIndexOf("@") + 1).toLowerCase(); if (d && domains.indexOf(d) < 0) domains.push(d); });
  var o = { id: e.id, title: e.title, start: iso(e.start), end: iso(e.end), startEpoch: Math.round(e.start / 1000), endEpoch: Math.round(e.end / 1000),
    allDay: e.allDay, calendar: e.calendarTitle, calendarID: e.calendarID, location: e.location.slice(0, 200), meetingURL: meetingURL(e),
    attendeeCount: e.attendeeEmails.length, attendeeDomains: domains.slice(0, 20), organizerIsMe: e.organizerIsMe, myStatus: e.myStatus,
    recurring: e.recurring, availability: e.availability };
  if (notes) o.notes = e.notes.slice(0, 1000);
  return o;
}
function contacts() { return __fx("@contacts") !== undefined ? __J(__fx("@contacts"), []) : __W.contacts; }
function daysUntil(b) {
  if (!b || !b.month || !b.day) return null;
  var start = startOfDay(__NOW), y = new __RealDate(start).getFullYear();
  for (var k = 0; k < 2; k++) { var d = new __RealDate(y + k, b.month - 1, b.day).getTime(); if (d >= start) return Math.round((d - start) / 86400000); }
  return null;
}
function birthdayText(b) { if (!b || !b.month || !b.day) return null; return (b.year ? pad(b.year, 4) + "-" : "") + pad(b.month) + "-" + pad(b.day); }
function bytesText(n) {
  var units = ["bytes", "KB", "MB", "GB", "TB"], i = 0, v = n;
  while (v >= 1000 && i < units.length - 1) { v /= 1000; i++; }
  if (i <= 1) return Math.round(v) + " " + units[i];
  var s = (i === 2 ? (Math.round(v * 10) / 10) : (Math.round(v * 100) / 100)).toString();
  return s + " " + units[i];
}
function zoneInfo(zone, ms) {
  try { new Intl.DateTimeFormat("en-US", { timeZone: zone }); } catch (e) { return null; }
  function off(t) {
    var p = new Intl.DateTimeFormat("en-US", { timeZone: zone, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }).formatToParts(new __RealDate(t));
    var g = {}; p.forEach(function (x) { g[x.type] = x.value; });
    return Math.round((__RealDate.UTC(+g.year, +g.month - 1, +g.day, +g.hour % 24, +g.minute, +g.second) - Math.floor(t / 1000) * 1000) / 1000);
  }
  var o = off(ms), y = new __RealDate(ms).getUTCFullYear(), jan = off(__RealDate.UTC(y, 0, 1)), jul = off(__RealDate.UTC(y, 6, 1));
  var abbr = (new Intl.DateTimeFormat("en-US", { timeZone: zone, timeZoneName: "short" }).formatToParts(new __RealDate(ms)).filter(function (x) { return x.type === "timeZoneName"; })[0] || {}).value || "";
  return { offset: o, abbreviation: abbr, dst: o > Math.min(jan, jul) };
}

// ------------------------------------------------------------------------------------------------ primitives
var P = {}; var PERM = {};
function prim(name, perm, fn) { P[name] = fn; PERM[name] = perm; }

prim("location.current", "location", function (a) { allow("locationWhenInUse"); __S.personalRead = true; return locationJSON(hereLoc(), a.precise === true); });
prim("location.place", "location", function (a) {
  if (num(a.lat) === undefined || num(a.lon) === undefined) allow("locationWhenInUse");
  __S.personalRead = true;
  var p = __W.reverse; var lat = num(a.lat) !== undefined ? a.lat : hereLoc().latitude, lon = num(a.lon) !== undefined ? a.lon : hereLoc().longitude;
  return placeJSON({ name: p.name, street: p.street, locality: p.locality, region: p.region, postalCode: p.postalCode, country: p.country, isoCountry: p.isoCountry, timeZone: p.timeZone, lat: lat, lon: lon }, null);
});
prim("location.search", "location", function (a) {
  var q = str(a.query); if (!q || !q.trim()) bad("query is required"); if (q.length > 200) bad("query is at most 200 characters");
  var limit = clamp(int(a.limit) || 5, 1, 10), near = null;
  if (num(a.lat) !== undefined && num(a.lon) !== undefined) near = { latitude: a.lat, longitude: a.lon };
  else if (a.near === "here") { allow("locationWhenInUse"); near = hereLoc(); __S.personalRead = true; }
  return searchPlaces(q.trim(), limit).slice(0, limit).map(function (p) { return placeJSON(p, near); });
});
prim("location.eta", "location", function (a) {
  var lat = typeof a.lat === "number" ? a.lat : parseFloat(a.lat), lon = typeof a.lon === "number" ? a.lon : parseFloat(a.lon);
  if (isNaN(lat)) bad("lat is required"); if (isNaN(lon)) bad("lon is required");
  var transport = ["automobile", "walking", "transit"].indexOf(a.transport) >= 0 ? a.transport : "automobile", from;
  if (num(a.fromLat) !== undefined && num(a.fromLon) !== undefined) from = { latitude: a.fromLat, longitude: a.fromLon };
  else { allow("locationWhenInUse"); from = hereLoc(); }
  __S.personalRead = true;
  var to = { latitude: lat, longitude: lon }, r = travel(from, to, transport), arrival = __NOW + r.seconds * 1000;
  return { minutes: Math.round(r.seconds / 60), meters: Math.round(r.meters), transport: transport, arrival: iso(arrival), arrivalEpoch: Math.round(arrival / 1000), straightMeters: Math.round(dist(from, to)) };
});
prim("location.share", "share", function (a) {
  if (!has("location")) denied("location.share needs location too");
  spend("location.share", 1); allow("locationWhenInUse"); __S.personalRead = true;
  var here = hereLoc(), note = str(a.message) || "", link = mapsLink(here.latitude, here.longitude, note || null);
  if (!risky(tr("Share where you are now (an Apple Maps link) with the app you pick?", "¿Compartir dónde estás ahora (un enlace de Apple Maps) con la app que elijas?"), "Share your location")) return { shared: false, declined: true };
  effect("share", { text: note, url: link }); return { shared: true, declined: false };
});
prim("location.track", "location.always", function (a) {
  var mode = a.mode === "significant" ? "significant" : "visits", on = a.on === undefined ? true : !!a.on;
  spend("location.track", 2);
  if (on) {
    if (!confirm(tr("Let Duo note the places you stay at, in the background?", "¿Dejar que Duo anote los sitios donde te quedas, en segundo plano?"))) return { on: false, declined: true, mode: mode };
    if (authorize("locationAlways") !== "allowed") bad("not allowed: Duo can't use " + __REFUSAL.locationAlways + ".");
  }
  effect("tracking", { mode: mode, on: on });
  return { on: on, declined: false, mode: mode, active: on ? [mode] : [] };
});
prim("location.visits", "location.always", function (a) {
  var hours = clamp(int(a.hours) || 24, 1, 168), limit = clamp(int(a.limit) || 20, 1, 50); __S.personalRead = true;
  var since = __NOW - hours * 3600000;
  var vs = visitList().filter(function (v) { return (v.departure == null ? __NOW : v.departure) >= since; }).slice(0, limit);
  var tracking = __fx("@tracking") !== undefined ? __fx("@tracking") === "on" : visitList().length > 0;
  return { tracking: tracking, visits: vs.map(function (v) {
    return { lat: round3(v.lat), lon: round3(v.lon), arrival: iso(v.arrival), arrivalEpoch: Math.round(v.arrival / 1000), departure: v.departure == null ? null : iso(v.departure),
      minutes: Math.round(((v.departure == null ? __NOW : v.departure) - v.arrival) / 60000), place: v.place || null }; }) };
});
prim("geofence.add", "location", function (a) {
  spend("geofence.add", 5);
  var lat = typeof a.lat === "number" ? a.lat : parseFloat(a.lat), lon = typeof a.lon === "number" ? a.lon : parseFloat(a.lon);
  if (isNaN(lat)) bad("lat is required"); if (isNaN(lon)) bad("lon is required");
  var radius = clamp(int(a.radius) || 150, 100, 2000), title = str(a.title); if (!title || !title.trim()) bad("title is required");
  var onExit = a.onExit === true, onEnter = a.onEnter === undefined ? !onExit : !!a.onEnter;
  var id = "tool." + (str(a.id) ? a.id.replace(/[^A-Za-z0-9_-]/g, "") : (rand() >>> 0).toString(16).toUpperCase().slice(0, 8));
  if (__fences.length >= 15 && !__fences.some(function (f) { return f.id === id; })) bad("at most 15 places at once (iOS watches 20 an app); remove one first");
  var place = str(a.place) || (lat.toFixed(3) + ", " + lon.toFixed(3));
  var when = onEnter ? tr("you arrive at " + place, "llegues a " + place) : tr("you leave " + place, "salgas de " + place);
  if (!confirm(tr("Remind you “" + title + "” when " + when + "?", "¿Recordarte “" + title + "” cuando " + when + "?"))) return { added: false, declined: true };
  allow("notifications"); allow("locationWhenInUse");
  var f = { id: id, title: title, body: str(a.body) || "", lat: lat, lon: lon, radius: radius, onEnter: onEnter, onExit: onExit, place: place };
  __fences = __fences.filter(function (x) { return x.id !== id; }); __fences.push(f); effect("geofence", f);
  return { added: true, declined: false, id: id, radius: radius };
});
prim("geofence.list", "location", function () { return __fences.filter(function (f) { return f.id.indexOf("tool.") === 0; }).map(function (f) { return { id: f.id, title: f.title, lat: round3(f.lat), lon: round3(f.lon), radius: f.radius, onEnter: f.onEnter, onExit: !!f.onExit }; }); });
prim("geofence.remove", "location", function (a) {
  var id = str(a.id); if (!id) bad("id is required");
  var f = __fences.filter(function (x) { return x.id === id; })[0];
  if (id.indexOf("tool.") !== 0 || !f) return { removed: false, found: false };
  if (!risky(tr("Stop the reminder “" + f.title + "”?", "¿Quitar el recordatorio “" + f.title + "”?"), "Remove a place reminder")) return { removed: false, found: true, declined: true };
  __fences = __fences.filter(function (x) { return x.id !== id; }); effect("geofence.remove", { id: id, title: f.title });
  return { removed: true, found: true };
});
prim("contacts.add", "contacts.write", function (a) {
  spend("contacts.add", 3);
  var given = str(a.givenName) || "", family = str(a.familyName) || "", org = str(a.organization) || "";
  if (!(given + family + org)) bad("give a name or an organization");
  var c = { givenName: given, familyName: family, organization: org, jobTitle: str(a.jobTitle) || "", emails: a.emails || [], phones: a.phones || [], urls: a.urls || [] };
  var name = [given, family].filter(Boolean).join(" ");
  var lines = [name || org].concat(name ? [org] : []).concat([c.jobTitle]).concat(c.emails).concat(c.phones).concat(c.urls).filter(Boolean).join("; ");
  if (!risky(tr("Add this contact? " + lines, "¿Añadir este contacto? " + lines), "Add a contact")) return { added: false, declined: true };
  allow("contacts"); effect("contact.add", c);
  return { added: true, declined: false, id: "contact-1" };
});
var __LAN = { printer: ["_ipp._tcp", "_ipps._tcp", "_printer._tcp", "_pdl-datastream._tcp"], scanner: ["_uscan._tcp", "_uscans._tcp"], airplay: ["_airplay._tcp", "_raop._tcp"],
  chromecast: ["_googlecast._tcp"], homekit: ["_hap._tcp", "_hap._udp"], matter: ["_matter._tcp", "_matterc._udp"], smb: ["_smb._tcp"], afp: ["_afpovertcp._tcp"],
  ssh: ["_ssh._tcp", "_sftp-ssh._tcp"], http: ["_http._tcp", "_https._tcp"], spotify: ["_spotify-connect._tcp"], sonos: ["_sonos._tcp"], hue: ["_hue._tcp"],
  apple: ["_companion-link._tcp", "_apple-mobdev2._tcp"], duo: ["_duo-sidecar._tcp"] };
prim("lan.browse", "local.network", function (a) {
  if (__DENY.localNetwork) bad("not allowed: Duo can't see devices on your network. Allow it in Settings > Duo > Local Network.");
  var kinds = (Array.isArray(a.kinds) ? a.kinds : Object.keys(__LAN)).filter(function (k) { return k !== "duo"; });
  var unknown = kinds.filter(function (k) { return !__LAN[k]; }); if (unknown.length) bad("kinds are " + Object.keys(__LAN).sort().join(", "));
  var seconds = clamp(int(a.seconds) || 4, 1, 10), types = [];
  kinds.forEach(function (k) { types = types.concat(__LAN[k]); });
  __S.personalRead = true;
  var seen = {}, rows = [];
  lanList().forEach(function (s) {
    if (types.indexOf(s.type) < 0) return;
    var kind = "other"; for (var k in __LAN) if (__LAN[k].indexOf(s.type) >= 0) { kind = k; break; }
    if (seen[kind + "|" + s.name]) return; seen[kind + "|" + s.name] = true;
    rows.push({ name: s.name.slice(0, 80), kind: kind, type: s.type });
  });
  return { services: rows.slice(0, 100), seconds: seconds, truncated: rows.length > 100 };
});
prim("net.status", "system.info", function () { var n = network(); return { connected: n.connected, interface: n.interface, expensive: n.expensive, lowDataMode: n.constrained, ipv4: n.connected, ipv6: n.connected, ssid: null, ssidKnown: false }; });
prim("battery.info", "system.info", function () { var b = battery(); return { present: true, charging: b.state === "charging", full: b.state === "full", onPower: b.state === "charging" || b.state === "full", state: b.state, lowPower: b.lowPowerMode, thermal: b.thermal, device: "iPhone", percent: b.percent }; });
prim("system.info", "system.info", function () { var d = __W.device, b = battery(); return { memory: d.memory, memoryText: bytesText(d.memory), uptime: d.uptime, os: d.system, model: d.model, thermal: b.thermal, lowPower: b.lowPowerMode, device: "iPhone" }; });
prim("volume.info", null, function () { var d = __W.device; return { name: "iPhone", total: d.storageTotal, free: d.storageFree, totalText: bytesText(d.storageTotal), freeText: bytesText(d.storageFree), percentFree: Math.round(d.storageFree / d.storageTotal * 1000) / 10 }; });
prim("nfc.available", null, function () { return __fx("@nfc") !== "no" && !__UNAV.nfc; });
prim("nfc.read", "nfc", function (a) {
  if (__fx("@nfc") === "no" || __UNAV.nfc) bad("not available: this iPhone or build can't read NFC tags");
  spend("nfc.read", 3); __S.personalRead = true;
  if (__fx("@nfcCancel") === "yes") return { read: false, cancelled: true };
  var t = tag();
  return { read: true, cancelled: false, writable: t.writable, capacity: t.capacity, records: t.records.slice(0, 10) };
});
prim("nfc.write", "nfc.write", function (a) {
  if (__fx("@nfc") === "no" || __UNAV.nfc) bad("not available: this iPhone or build can't write NFC tags");
  spend("nfc.write", 1);
  var raw = Array.isArray(a.records) ? a.records : [];
  if (raw.length < 1 || raw.length > 4) bad("give 1 to 4 records");
  var recs = raw.map(function (r) {
    var type = r.type || "uri", v = r.value;
    if (!v || v.length > 500) bad("a record's value is 1 to 500 characters");
    if (type === "uri") { var m = /^([a-z][a-z0-9+.-]*):/i.exec(v); if (!m || ["javascript", "file", "data"].indexOf(m[1].toLowerCase()) >= 0) bad(v + " isn't a link a tag should hold"); return { type: "uri", value: v }; }
    if (type === "text") return { type: "text", value: v, language: r.language || "en" };
    bad("records are uri or text");
  });
  var shown = recs.map(function (r) { return r.value; }).join("; ");
  if (!risky(tr("Write this to the NFC tag? " + shown, "¿Escribir esto en la etiqueta NFC? " + shown), "Write an NFC tag")) return { written: false, declined: true };
  effect("nfc.write", { records: recs });
  return { written: true, declined: false, records: recs.length };
});
prim("photos.add", "photos.add", function (a) {
  spend("photos.add", 10); var path = str(a.path); if (!path) bad("path is required");
  if (__S.made.indexOf(path) < 0) denied("saving " + path.split("/").pop() + ", which it didn't make");
  if (!/\.(jpe?g|png|heic|gif|mov|mp4)$/i.test(path)) bad("only pictures and videos go to Photos");
  allow("photosAdd"); effect("photos.add", { path: path }); return { saved: true };
});
prim("photos.pick", "photos.pick", function (a) {
  spend("photos.pick", 2);
  if (__fx("@pickCancel") === "yes") return { files: [], cancelled: true };
  var path = fileIn((__fx("@pick") || "photo") + "-1.jpg"); __S.personalRead = true; __S.made.push(path);
  return { files: [path], cancelled: false };
});
prim("motion.steps", "motion", function (a) { var s = span(a, 24, 7); allow("motion"); __S.personalRead = true; return stepsJSON(stepsBetween(s[0], s[1]), s[0], s[1]); });
prim("motion.days", "motion", function (a) {
  var days = clamp(int(a.days) || 7, 1, 7); allow("motion"); __S.personalRead = true;
  var today = startOfDay(__NOW), rows = [];
  for (var back = days - 1; back >= 0; back--) { var start = addDays(today, -back), end = Math.min(addDays(start, 1), __NOW); rows.push(stepsJSON(stepsBetween(start, end), start, end)); }
  return rows;
});
prim("motion.activity", "motion", function (a) {
  var s = span(a, 24, 7); allow("motion"); __S.personalRead = true;
  var end = Math.min(s[1], __NOW), H = 3600000;
  var segs = [["walking", end - 5 * H, end - 5 * H + 52 * 60000], ["cycling", end - 4 * H, end - 4 * H + 18 * 60000], ["automotive", end - 3 * H, end - 3 * H + 35 * 60000], ["stationary", end - 2 * H, end]];
  var minutes = {};
  segs.forEach(function (g) { var st = Math.max(g[1], s[0]), en = Math.min(g[2], s[1]); if (en > st) minutes[g[0]] = (minutes[g[0]] || 0) + (en - st) / 60000; });
  var out = {}; ["stationary", "walking", "running", "cycling", "automotive", "unknown"].forEach(function (k) { out[k] = Math.round(minutes[k] || 0); });
  return { minutes: out, current: "stationary" };
});
prim("motion.altitude", "motion", function () { allow("motion"); return { relativeMeters: 2.4, pressureKPa: 94.12, absoluteMeters: 657 }; });
var __HM = ["steps", "walkingDistance", "activeEnergy", "restingHeartRate", "heartRate", "sleepHours", "flightsClimbed"];
prim("health.read", "health", function (a) {
  if (__HM.indexOf(a.metric) < 0) bad("metric is " + __HM.join(", "));
  var days = clamp(int(a.days) || 7, 1, 30), auth = authorize("health");
  if (auth !== "allowed") bad(auth === "unavailable" ? "not available: Health isn't set up for Duo in this build" : "not allowed: Duo can't use " + __REFUSAL.health + ".");
  __S.personalRead = true;
  var w = week(), sleep = [7.2, 6.4, 7.8, 5.9, 7.1, 6.8, 7.5];
  var rows = w.map(function (steps, i) {
    var v = { steps: steps, walkingDistance: steps * 0.74, activeEnergy: 300 + steps / 40, restingHeartRate: 58 + (i % 3), heartRate: 72 + (i % 4), sleepHours: sleep[i % 7], flightsClimbed: Math.floor(steps / 1500) }[a.metric];
    var d = new __RealDate(addDays(startOfDay(__NOW), -(w.length - 1 - i)));
    return { day: d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()), value: Math.round(v * 10) / 10 };
  });
  return { metric: a.metric, days: rows.slice(-days) };
});
prim("device.torch", "ui", function (a) { var on = a.on === undefined ? true : !!a.on, level = Math.min(Math.max(num(a.level) === undefined ? 1 : a.level, 0.1), 1); effect("torch", { on: on, level: level }); return { on: on, level: level }; });
prim("device.haptic", "ui", function (a) { var s = a.style || "success"; if (["success", "warning", "error", "light", "medium", "heavy", "selection"].indexOf(s) < 0) bad("unknown haptic " + s); effect("haptic", { style: s }); return true; });
prim("speech.say", "ui", function (a) { spend("speech.say", 5); var t = str(a.text); if (!t || !t.trim()) bad("text is required"); if (t.length > 2000) bad("text is at most 2000 characters"); effect("speech", { text: t, language: a.language || null }); return { spoken: true, characters: t.length }; });
prim("notify.schedule", "ui", function (a) {
  spend("notify.schedule", 10); var title = str(a.title); if (!title || !title.trim()) bad("title is required");
  var at;
  if (num(a.after) !== undefined) at = __NOW + Math.min(Math.max(a.after, 1), 30 * 86400) * 1000;
  else { var v = dateValue(a.at, "at"); if (!v) bad("give at or after"); at = v.ms; }
  if (!(at > __NOW && at < __NOW + (30 * 86400 + 60) * 1000)) bad("at must be in the next 30 days");
  allow("notifications");
  var id = "tool." + (str(a.id) ? a.id.replace(/[^A-Za-z0-9_-]/g, "") : (rand() >>> 0).toString(16).toUpperCase().slice(0, 8));
  var n = { id: id, title: title, body: str(a.body) || "", at: iso(at), timeSensitive: a.timeSensitive === true };
  __notes = __notes.filter(function (x) { return x.id !== id; }); __notes.push(n); effect("notification", n);
  return { scheduled: true, id: id, at: iso(at), atEpoch: Math.round(at / 1000) };
});
prim("notify.pending", "ui", function () { return __notes.filter(function (n) { return n.id.indexOf("tool.") === 0; }).slice(0, 64).map(function (n) { return { id: n.id, title: n.title, at: n.at || null }; }); });
// Matches ToolPrimitivesPhone.swift `notify.cancel` (main, 2026-12): asks in Duo's card first, naming the reminder, and
// answers {cancelled, found, declined} instead of `true`. An id that isn't scheduled is found:false, with no question.
prim("notify.cancel", "ui", function (a) {
  var id = str(a.id); id = id ? id.trim() : id; if (!id) bad("id is required"); if (id.length > 60) bad("id is at most 60 characters");
  if (id.indexOf("tool.") !== 0) denied("only notifications a tool scheduled");
  var found = __notes.filter(function (n) { return n.id === id; })[0];
  if (!found) return { cancelled: false, found: false, declined: false };
  var title = String(found.title).slice(0, 100);
  if (!confirm(tr("Cancel the reminder \u201c" + title + "\u201d?", "\u00bfCancelar el aviso \u201c" + title + "\u201d?"))) return { cancelled: false, found: true, declined: true };
  __notes = __notes.filter(function (n) { return n.id !== id; }); effect("notification.cancel", { id: id });
  return { cancelled: true, found: true, declined: false };
});
prim("ui.notify", "ui", function (a) { var s = Math.min(Math.max(num(a.after) || 0, 0), 86400); if (!str(a.title)) bad("title is required"); effect("notification", { title: a.title, body: a.body || "", after: s }); return { scheduled: s }; });
var __OPEN = ["https", "http", "maps", "comgooglemaps", "waze", "spotify", "music", "shortcuts", "x-apple-reminderkit", "calshow", "photos-redirect", "mailto", "whatsapp", "tg"];
var __CALLS = ["tel", "sms", "facetime", "facetime-audio"];
prim("share.sheet", "share", function (a) {
  spend("share.sheet", 2);
  var text = str(a.text) && a.text.trim() ? a.text.trim() : null; if (text && text.length > 4000) bad("text is at most 4000 characters");
  var url = null; if (a.url !== undefined && a.url !== null) { if (!/^https?:\/\//i.test(String(a.url))) bad("url must be http or https"); url = String(a.url); }
  var files = (a.files || []).slice(0, 10).map(function (p) { if (__S.made.indexOf(p) < 0) denied("sharing " + String(p).split("/").pop() + ", which it didn't make"); return p; });
  if (!text && !url && !files.length) bad("give text, url or files");
  var what = [text ? text.slice(0, 120) : null, url, files.length ? files.map(function (f) { return f.split("/").pop(); }).join(", ") : null].filter(Boolean).join("; ");
  if (!risky(tr("Share this? " + what, "¿Compartir esto? " + what), "Share from Duo")) return { shared: false, declined: true };
  effect("share", { text: text, url: url, files: files }); return { shared: true, declined: false };
});
prim("open.url", "open.apps", function (a) {
  spend("open.url", 3); var u = str(a.url); if (!u || !u.trim()) bad("url is required");
  var m = /^([a-z][a-z0-9+.-]*):/i.exec(u.trim()); if (!m) bad("url isn't a link"); var scheme = m[1].toLowerCase();
  if (__CALLS.indexOf(scheme) >= 0) { if (!confirm(tr("Call or message " + u.slice(scheme.length + 1) + "?", "¿Llamar o escribir a " + u.slice(scheme.length + 1) + "?"))) return { opened: false, declined: true }; }
  else if (__OPEN.indexOf(scheme) < 0) { if (!confirm(tr("Open " + scheme + ": in another app?", "¿Abrir " + scheme + ": en otra app?"))) return { opened: false, declined: true }; }
  effect("open", { url: u.trim() }); return { opened: true, declined: false };
});
prim("shortcuts.run", "shortcuts", function (a) {
  spend("shortcuts.run", 3); var name = str(a.name); if (!name || !name.trim()) bad("name is required");
  if (!confirm(tr("Run your shortcut “" + name + "”?", "¿Ejecutar tu atajo “" + name + "”?"))) return { ran: false, declined: true };
  var url = "shortcuts://run-shortcut?name=" + encodeURIComponent(name) + (str(a.input) ? "&input=text&text=" + encodeURIComponent(a.input) : "");
  effect("open", { url: url }); effect("shortcut", { name: name, input: a.input || null }); return { ran: true, declined: false };
});
prim("scan.document", "camera", function (a) {
  spend("scan.document", 2); allow("camera");
  if (__fx("@scanCancel") === "yes") return { cancelled: true };
  var k = scanKind(), path = fileIn("Scan " + k + ".pdf"); __S.personalRead = true; __S.made.push(path);
  return { file: path, pages: 1, text: (__SCANS[k] || __SCANS.plain).join("\n").slice(0, clamp(int(a.maxChars) || 8000, 0, 20000)), cancelled: false };
});
prim("scan.codes", "camera", function (a) {
  spend("scan.codes", 3); allow("camera");
  if (__fx("@scanCancel") === "yes") return { codes: [], cancelled: true };
  __S.personalRead = true; var c = codes(); if (!a.multiple) c = c.slice(0, 1);
  return { codes: c.slice(0, 20), cancelled: false };
});
prim("scan.text", "camera", function (a) {
  spend("scan.text", 3); allow("camera");
  if (__fx("@scanCancel") === "yes") return { text: "", cancelled: true };
  __S.personalRead = true; return { text: (__SCANS[scanKind()] || __SCANS.plain).join("\n").slice(0, clamp(int(a.maxChars) || 4000, 1, 20000)), cancelled: false };
});
prim("image.text", "files.read", function (a) {
  var p = readable(str(a.path) || ""), name = p.split("/").pop().toLowerCase(), lines = __SCANS.plain;
  for (var k in __SCANS) if (name.indexOf(k) >= 0) { lines = __SCANS[k]; break; }
  return { text: lines.join("\n"), lines: lines.length };
});
prim("image.codes", "files.read", function (a) { readable(str(a.path) || ""); return codes().slice(0, 20); });
prim("store.get", null, function (a) { __S.personalRead = true; if (str(a.key) !== undefined) return __state[a.key] === undefined ? null : __state[a.key]; return __state; });
prim("store.set", null, function (a) {
  spend("store.set", 20); var key = str(a.key); if (!key || !key.trim()) bad("key is required"); if (key.length > 40) bad("key is at most 40 characters");
  if (a.value !== undefined && a.value !== null) __state[key] = a.value; else delete __state[key];
  if (Object.keys(__state).length > 50) bad("at most 50 keys a tool");
  effect("store", { key: key, value: a.value === undefined ? null : a.value });
  return { saved: true, keys: Object.keys(__state).length };
});
prim("user.confirm", null, function (a) {
  spend("user.confirm", 2); var q = str(a.question); if (!q || !q.trim()) bad("question is required");
  if (a.faceID !== true) return confirm(q);
  return risky(q, a.reason || "Confirm in Duo");
});
// Portable
prim("time.now", null, function (a) {
  var zone = str(a.zone) || __W.timeZone, z = zoneInfo(zone, __NOW) || zoneInfo(__W.timeZone, __NOW);
  return { iso: new __RealDate(__NOW).toISOString().replace(/\.\d{3}Z$/, "Z"), zone: zoneInfo(zone, __NOW) ? zone : __W.timeZone, offset: z.offset, epoch: __NOW / 1000 };
});
prim("time.zones", null, function (a) {
  var q = fold(str(a.query) || "").replace(/ /g, "_");
  return __CFG.zones.filter(function (id) { return !q || fold(id).indexOf(q) >= 0; }).slice(0, 20).map(function (id) { var z = zoneInfo(id, __NOW); return { id: id, offset: z.offset, abbreviation: z.abbreviation }; });
});
prim("time.offset", null, function (a) {
  var zone = str(a.zone); if (!zone) bad("zone is required");
  var ms = num(a.epoch) !== undefined ? a.epoch * 1000 : __NOW, z = zoneInfo(zone, ms); if (!z) bad("unknown time zone"); return z;
});
prim("random.bytes", null, function (a) { var n = clamp(int(a.count) || 32, 1, 4096), out = []; for (var i = 0; i < n; i++) out.push(rand() >>> 24); return out; });
prim("text.language", null, function (a) {
  var t = str(a.text); if (t === undefined) bad("text is required");
  var es = /[ñáéíóú¿¡]|\b(el|la|los|las|que|de|y|por|para|con|una?|es|está|hola)\b/i.test(t); return es ? "es" : "en";
});
prim("model.complete", "model", function (a) {
  if (!__CFG.model) bad("Duo's model isn't available");
  var text = str(a.text); if (text === undefined) bad("text is required"); var ins = str(a.instruction); if (ins === undefined) bad("instruction is required");
  var langs = ["Spanish", "English", "French", "German", "Italian", "Portuguese", "Japanese", "Chinese", "Catalan"], target = null;
  langs.forEach(function (l) { if (!target && ins.toLowerCase().indexOf(l.toLowerCase()) >= 0) target = l; });
  var key = text.trim().toLowerCase().replace(/[.!?¡¿]+$/g, "").replace(/^[¡¿]/, "");
  var d = (__W.translations[key] || {})[target || ""];
  return d || (target ? text.trim() + " (translated to " + target + ")" : "MODEL: " + text.slice(0, 60));
});
prim("model.available", null, function () { return !!__CFG.model && has("model"); });
prim("net.fetch", "network", function (a) {
  var u = str(a.url); if (!u) bad("url is required");
  var m = /^https:\/\/([^\/?#:]+)/i.exec(u); if (!m) denied("only https links");
  if (__M.hosts.indexOf(m[1].toLowerCase()) < 0) denied(m[1] + " isn't one of the hosts " + __M.id + " may reach");
  if (__S.personalRead) denied("the network after reading personal data");
  if (__fx("@offline") === "yes" || network().connected === false) bad("The Internet connection appears to be offline.");
  if (m[1].toLowerCase() === "api.frankfurter.app") {
    var q = {}; (u.split("?")[1] || "").split("&").forEach(function (kv) { var p = kv.split("="); if (p[0]) q[p[0]] = decodeURIComponent(p[1] || ""); });
    var eur = __W.ecbRatesPerEUR, from = (q.from || "EUR").toUpperCase(), amount = parseFloat(q.amount || "1") || 1;
    var to = (q.to || Object.keys(eur).join(",")).toUpperCase().split(",");
    if (eur[from] === undefined) return { status: 404, text: "{\"message\":\"not found\"}", json: { message: "not found" } };
    var rates = {}; to.forEach(function (c) { if (c !== from && eur[c] !== undefined) rates[c] = Math.round(amount * eur[c] / eur[from] * 1e5) / 1e5; });
    var body = { amount: amount, base: from, date: __W.ecbDate, rates: rates };
    effect("fetch", { url: u }); return { status: 200, text: JSON.stringify(body), json: body };
  }
  effect("fetch", { url: u }); return { status: 200, text: "{}", json: {} };
});
prim("clipboard.read", "clipboard", function () { return __clip === undefined ? null : __clip; });
prim("clipboard.write", "clipboard", function (a) { if (str(a.text) === undefined) bad("text is required"); __clip = a.text; effect("clipboard", { text: a.text }); return true; });
prim("clipboard.history", "clipboard", function () { return []; });
prim("file.write", "files.write", function (a) {
  var name = str(a.name); if (!name) bad("name is required");
  if (name.indexOf("/") >= 0 || name[0] === "." || name.length > 120) bad("plain file names only");
  var p = fileIn(name); __S.made.push(p); effect("file", { name: name, text: str(a.text) || "" }); return p;
});
// Personal (EventKit / Contacts on the phone)
prim("calendar.events", "calendar", function (a) {
  access("calendar");
  var from = dateValue(a.from, "from"), fromMs = from ? from.ms : __NOW, to = dateValue(a.to, "to"), toMs = to ? to.ms : fromMs + 7 * 86400000;
  if (!(toMs > fromMs)) bad("to must be after from"); if (toMs - fromMs > 62 * 86400000) bad("at most 62 days at a time");
  var ids = Array.isArray(a.calendars) ? a.calendars : null, limit = clamp(int(a.limit) || 50, 1, 200), allDay = a.includeAllDay === undefined ? true : !!a.includeAllDay;
  var q = str(a.query) !== undefined ? fold(a.query) : null; __S.personalRead = true;
  var evs = events().filter(function (e) { return e.end > fromMs && e.start < toMs && (!ids || ids.indexOf(e.calendarID) >= 0); })
    .filter(function (e) { return allDay || !e.allDay; }).filter(function (e) { return !q || fold(e.title).indexOf(q) >= 0; })
    .sort(function (x, y) { return x.start === y.start ? (x.title < y.title ? -1 : 1) : x.start - y.start; });
  return { events: evs.slice(0, limit).map(function (e) { return eventJSON(e, a.includeNotes === true); }), truncated: evs.length > limit };
});
var __CALS = [{ id: "work", title: "Work", writable: true, source: "iCloud", default: true }, { id: "home", title: "Home", writable: true, source: "iCloud", default: false }, { id: "holidays", title: "Holidays", writable: false, source: "Subscribed", default: false }];
prim("calendar.calendars", "calendar", function () { access("calendar"); return __CALS; });
prim("calendar.add", "calendar.write", function (a) {
  spend("calendar.add", 5); var title = str(a.title); if (!title || !title.trim()) bad("title is required"); if (title.length > 200) bad("title is at most 200 characters");
  var allDay = a.allDay === true, st = dateValue(a.start, "start"); if (!st) bad("start is required"); inWindow(st.ms, "start");
  var en = dateValue(a.end, "end"), end = en ? en.ms : (allDay ? st.ms + 86400000 : st.ms + clamp(int(a.minutes) || 30, 1, 20160) * 60000);
  if (!(end > st.ms)) bad("end must be after start");
  access("calendar");
  var cal = a.calendarID ? __CALS.filter(function (c) { return c.id === a.calendarID; })[0] : __CALS[0];
  if (a.calendarID && !cal) bad("no such calendar"); if (!cal.writable) bad(cal.title + " can't be changed");
  if (!confirm(tr("Add “" + title.trim() + "” to your " + cal.title + " calendar?", "¿Añadir “" + title.trim() + "” a tu calendario " + cal.title + "?"))) return { added: 0, declined: true };
  effect("event.add", { title: title.trim(), start: iso(st.ms), end: iso(end), allDay: allDay, location: str(a.location) || null, calendar: cal.title, alertMinutes: int(a.alertMinutes) === undefined ? null : int(a.alertMinutes) });
  return { added: 1, id: "new-" + title.trim(), calendar: cal.title };
});
var __LISTS = [{ id: "rem", title: "Reminders", default: true }, { id: "shop", title: "Shopping", default: false }];
prim("reminders.lists", "reminders", function () { access("reminders"); return __LISTS; });
prim("reminders.add", "reminders", function (a) {
  spend("reminders.add", 2);
  var raw = Array.isArray(a.items) ? a.items : [a]; if (raw.length < 1 || raw.length > 30) bad("between 1 and 30 reminders at a time");
  var items = raw.map(function (r) {
    var t = str(r.title); if (!t || !t.trim()) bad("title is required"); if (t.length > 200) bad("title is at most 200 characters");
    var due = dateValue(r.due, "due"); if (due) inWindow(due.ms, "due");
    var pr = r.priority || "none"; if (["high", "medium", "low", "none"].indexOf(pr) < 0) bad("priority is high, medium, low or none");
    return { title: t.trim(), due: due ? iso(due.ms) : null, dueHasTime: due ? due.hasTime : false, notes: str(r.notes) || null, priority: pr };
  });
  access("reminders");
  var list = __LISTS[0], wanted = str(a.list) || (raw[0] && str(raw[0].list));
  if (wanted) { list = __LISTS.filter(function (l) { return l.id === wanted || fold(l.title) === fold(wanted); })[0]; if (!list) bad("no reminders list called " + wanted); }
  var q = items.length === 1 ? tr("Add the reminder “" + items[0].title + "” to “" + list.title + "”?", "¿Añadir el recordatorio “" + items[0].title + "” a “" + list.title + "”?")
    : tr("Add " + items.length + " reminders to “" + list.title + "”?", "¿Añadir " + items.length + " recordatorios a “" + list.title + "”?");
  if (!confirm(q)) return { added: 0, declined: true };
  items.forEach(function (it) { it.list = list.title; effect("reminder.add", it); });
  return { added: items.length, ids: items.map(function (it) { return "r-" + it.title; }), list: list.title };
});
var __CFIELDS = ["emails", "phones", "organization", "birthday", "postalAddresses", "jobTitle"];
prim("contacts.lookup", "contacts", function (a) {
  var fields = (a.fields || []).map(function (f) { if (__CFIELDS.indexOf(f) < 0) bad("fields are " + __CFIELDS.slice().sort().join(", ")); return f; });
  var limit = clamp(int(a.limit) || 5, 1, 20), kind, q;
  if (str(a.query) !== undefined) { q = a.query.trim(); if (q.length < 2 || q.length > 100) bad("query is 2 to 100 characters"); kind = "query"; }
  else if (a.me === true) { kind = "me"; limit = 1; }
  else if (int(a.birthdaysWithinDays) !== undefined) { var bd = int(a.birthdaysWithinDays); if (bd < 0 || bd > 31) bad("birthdaysWithinDays is 0 to 31"); kind = "birthdays"; limit = clamp(int(a.limit) || 20, 1, 50); }
  else bad("give query, me or birthdaysWithinDays");
  access("contacts"); __S.personalRead = true;
  var found;
  if (kind === "me") found = []; // no "my card" API on iOS
  else if (kind === "query") {
    // As ToolPersonalData on the phone: an email matches exactly, a number by its digits, anything else by name.
    var fq = fold(q), digits = q.replace(/\D/g, "");
    if (q.indexOf("@") >= 0) found = contacts().filter(function (c) { return (c.emails || []).some(function (e) { return fold(e) === fq; }); });
    else if (!/[A-Za-z\u00C0-\u024F]/.test(q) && digits.length >= 5) found = contacts().filter(function (c) { return (c.phones || []).some(function (p) { var d = p.replace(/\D/g, ""); return d.slice(-9) === digits.slice(-9); }); });
    else found = contacts().filter(function (c) { return fold([c.givenName, c.familyName, c.nickname || ""].join(" ")).indexOf(fq) >= 0; });
  }
  else found = contacts().filter(function (c) { var d = daysUntil(c.birthday); return d !== null && d <= bd; }).sort(function (x, y) { return daysUntil(x.birthday) - daysUntil(y.birthday); });
  return found.slice(0, limit).map(function (c) {
    var o = { id: c.id, givenName: c.givenName, familyName: c.familyName || "", name: [c.givenName, c.familyName].filter(Boolean).join(" ") };
    if (fields.indexOf("emails") >= 0) o.emails = (c.emails || []).slice(0, 5);
    if (fields.indexOf("phones") >= 0) o.phones = (c.phones || []).slice(0, 5);
    if (fields.indexOf("organization") >= 0) o.organization = c.organization || "";
    if (fields.indexOf("jobTitle") >= 0) o.jobTitle = c.jobTitle || "";
    if (fields.indexOf("postalAddresses") >= 0) o.postalAddresses = (c.postalAddresses || []).slice(0, 3);
    if (fields.indexOf("birthday") >= 0 || kind === "birthdays") o.birthday = birthdayText(c.birthday);
    return o;
  });
});
prim("calendar.calendars", "calendar", function () { access("calendar"); return __CALS; });

// The runtime's bridge (ToolScript.evaluate's `__native`): permission check, call cap, then the primitive.
__native = function (name, argsJSON) {
  try {
    if (!P[name]) bad("no primitive " + name);
    var perm = PERM[name];
    if (perm && !has(perm)) denied(name + " needs " + perm + ", which " + __M.id + " didn't ask for");
    if (++__S.calls > 200) denied("too many calls (" + name + ")");
    var errFx = __fx("@error." + name); if (errFx !== undefined) bad(errFx);
    var v = P[name](JSON.parse(argsJSON) || {});
    return JSON.stringify({ value: v === undefined ? null : v });
  } catch (e) {
    return JSON.stringify({ error: e && e.__tool ? e.message : String(e && e.message || e) });
  }
}

})();

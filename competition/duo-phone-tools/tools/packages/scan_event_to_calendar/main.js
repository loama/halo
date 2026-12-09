var MONTHS = {jan:1,ene:1,feb:2,mar:3,apr:4,abr:4,may:5,jun:6,jul:7,aug:8,ago:8,sep:9,oct:10,nov:11,dec:12,dic:12};
function pad(n) { return ("0" + n).slice(-2); }
function findDate(t) {
  var m = t.match(/\b(20\d\d)-(\d\d)-(\d\d)\b/); if (m) return m[1] + "-" + m[2] + "-" + m[3];
  m = t.match(/\b(\d{1,2})[\/.](\d{1,2})[\/.](20\d\d|\d\d)\b/); if (m) return (m[3].length === 2 ? "20" + m[3] : m[3]) + "-" + pad(m[2]) + "-" + pad(m[1]);
  m = t.match(/\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:de\s+)?([a-záé]{3})[a-záé]*\.?\s+(?:de\s+)?(20\d\d)\b/i);
  if (m && MONTHS[m[2].toLowerCase()]) return m[3] + "-" + pad(MONTHS[m[2].toLowerCase()]) + "-" + pad(m[1]);
  return null;
}
function run(input) {
  var text = input.text;
  if (!text) { var s = duo.call("scan.text", {}); if (s.cancelled) return {text: {en: "Scan cancelled.", es: "Escaneo cancelado."}, data: {added: 0}}; text = s.text; }
  var day = findDate(text);
  if (!day) return {text: {en: "I couldn't find a date in it, so I didn't add anything.", es: "No encuentro una fecha, así que no he añadido nada."}, data: {added: 0}};
  var tm = text.match(/\b([01]?\d|2[0-3])[:.h]([0-5]\d)\b/);
  var lines = text.split("\n").map(function (l) { return l.trim(); }).filter(function (l) { return l && /[a-záéíóúñ]{3,}/i.test(l) && !findDate(l); });
  var title = (lines[0] || "Event").slice(0, 200), place = lines[1] ? lines[1].slice(0, 200) : undefined;
  var start = day + (tm ? "T" + pad(tm[1]) + ":" + tm[2] : "");
  var args = {title: title, start: start};
  if (tm) args.minutes = input.minutes; else args.allDay = true;
  if (place) args.location = place;
  var r = duo.call("calendar.add", args);
  if (!r.added) return {text: {en: "Didn't add " + title + " on " + start + ".", es: "No he añadido " + title + " el " + start + "."}, data: {added: 0, start: start}};
  return {text: {en: "Added " + title + " on " + start + (place ? " at " + place : "") + " to " + r.calendar + ".", es: "He añadido " + title + " el " + start + (place ? " en " + place : "") + " a " + r.calendar + "."}, data: {added: 1, start: start}};
}

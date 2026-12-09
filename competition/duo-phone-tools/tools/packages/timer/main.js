var UNITS = { h: 3600, hr: 3600, hrs: 3600, hour: 3600, hours: 3600, hora: 3600, horas: 3600,
  m: 60, min: 60, mins: 60, minute: 60, minutes: 60, minuto: 60, minutos: 60,
  s: 1, sec: 1, secs: 1, second: 1, seconds: 1, segundo: 1, segundos: 1 };
function parse(t) {
  t = String(t).trim().toLowerCase().replace(/,/g, ".");
  var mm = /^(\d+):(\d{2})(?::(\d{2}))?$/.exec(t);
  if (mm) return mm[3] ? +mm[1] * 3600 + +mm[2] * 60 + +mm[3] : +mm[1] * 60 + +mm[2];
  var re = /(\d+(?:\.\d+)?)\s*([a-záéíóú]*)/g, m, total = 0, last = 0, any = false;
  while ((m = re.exec(t))) {
    var u = m[2] ? UNITS[m[2]] : null;
    if (m[2] && !u) continue;
    if (!u) u = last === 3600 ? 60 : last === 60 ? 1 : 60;
    total += parseFloat(m[1]) * u; last = u; any = true;
  }
  if (!any) throw new Error("a duration like 10 min, 1h30 or 90s");
  return Math.round(total);
}
function say(s) { var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return [h ? h + " h" : "", m ? m + " min" : "", x ? x + " s" : ""].filter(Boolean).join(" "); }
function run(input) {
  var s = parse(input.duration);
  if (s < 1 || s > 86400) throw new Error("duration must be between 1 second and 24 hours");
  var label = input.label || (duo.language === "es" ? "Temporizador" : "Timer");
  duo.call("ui.notify", { after: s, title: label, body: duo.language === "es" ? "Terminó: " + say(s) : "Done: " + say(s) });
  return { text: { en: "Timer set for " + say(s) + (input.label ? " (" + input.label + ")" : "") + ".", es: "Temporizador de " + say(s) + (input.label ? " (" + input.label + ")" : "") + " en marcha." },
           data: { seconds: s, label: label } };
}

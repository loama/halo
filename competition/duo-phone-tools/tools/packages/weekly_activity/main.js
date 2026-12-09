function fmt(x, es) { var s = String(Math.round(x)); return s.replace(/\B(?=(\d{3})+(?!\d))/g, es ? "." : ","); }
var DEN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], DES = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
function run(input) {
  var d;
  try { d = duo.call("motion.days", { days: 7 }); }
  catch (e) { return { text: { en: "I can't read your steps: allow Motion & Fitness for Duo in Settings.", es: "No puedo leer tus pasos: permite Movimiento y forma física para Duo en Ajustes." }, data: { allowed: false } }; }
  var sum = 0, best = 0, en = [], es = [];
  for (var i = 0; i < d.length; i++) { sum += d[i].steps; if (d[i].steps > d[best].steps) best = i; var w = new Date(d[i].from).getDay(); en.push(DEN[w] + " " + fmt(d[i].steps)); es.push(DES[w] + " " + fmt(d[i].steps, 1)); }
  var avg = sum / d.length, h = Math.floor(d.length / 2), a = 0, b = 0;
  for (var j = 0; j < h; j++) a += d[j].steps;
  for (var k = d.length - h; k < d.length; k++) b += d[k].steps;
  var trend = b > a * 1.1 ? "up" : b < a * 0.9 ? "down" : "flat";
  var tEn = trend === "up" ? "You're moving more than at the start of the week." : trend === "down" ? "You're moving less than at the start of the week." : "About the same all week.";
  var tEs = trend === "up" ? "Te mueves más que a principios de semana." : trend === "down" ? "Te mueves menos que a principios de semana." : "Más o menos igual toda la semana.";
  var bw = new Date(d[best].from).getDay();
  return { text: { en: en.join(", ") + ". Your best day was " + DEN[bw] + " with " + fmt(d[best].steps) + "; average " + fmt(avg) + " a day. " + tEn, es: es.join(", ") + ". Tu mejor día fue el " + DES[bw] + " con " + fmt(d[best].steps, 1) + "; media de " + fmt(avg, 1) + " al día. " + tEs }, data: { allowed: true, days: d.length, average: Math.round(avg), best: d[best].steps, trend: trend } };
}

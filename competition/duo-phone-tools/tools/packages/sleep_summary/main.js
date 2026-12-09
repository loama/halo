function run(input) {
  var r;
  try { r = duo.call("health.read", { metric: "sleepHours", days: input.days || 7 }); }
  catch (e) { var na = /not available/.test(String(e.message)); return { text: { en: na ? "Health isn't set up for Duo in this build yet, so I can't read it. Once it is, allow it in Health > Sharing > Apps > Duo." : "I can't read your sleep: allow it in Health > Sharing > Apps > Duo.", es: na ? "Salud aún no está configurado para Duo en esta versión, así que no puedo leerlo. Cuando lo esté, permítelo en Salud > Compartir > Apps > Duo." : "No puedo leer tu sueño: permítelo en Salud > Compartir > Apps > Duo." }, data: { available: false } }; }
  var d = r.days; if (!d.length) return { text: { en: "Health has no sleep recorded.", es: "Salud no tiene sueño registrado." }, data: { available: true, nights: 0 } };
  var sum = 0, lo = d[0];
  for (var i = 0; i < d.length; i++) { sum += d[i].value; if (d[i].value < lo.value) lo = d[i]; }
  var avg = Math.round(sum / d.length * 10) / 10, under = 0;
  for (var j = 0; j < d.length; j++) if (d[j].value < 7) under++;
  var a = avg.toFixed(1), l = lo.value.toFixed(1);
  return { text: { en: "Over " + d.length + " nights you slept " + a + " h on average; the shortest was " + l + " h on " + lo.day + ". " + under + " nights were under 7 h.", es: "En " + d.length + " noches dormiste " + a.replace(".", ",") + " h de media; la más corta fue de " + l.replace(".", ",") + " h el " + lo.day + ". " + under + " noches bajaron de 7 h." }, data: { available: true, nights: d.length, average: avg, shortest: lo.value, under7: under } };
}

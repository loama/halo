function run(input) {
  var r;
  try { r = duo.call("health.read", { metric: "restingHeartRate", days: Math.max(input.days || 7, 2) }); }
  catch (e) { var na = /not available/.test(String(e.message)); return { text: { en: na ? "Health isn't set up for Duo in this build yet, so I can't read it. Once it is, allow it in Health > Sharing > Apps > Duo." : "I can't read it: allow it in Health > Sharing > Apps > Duo.", es: na ? "Salud aún no está configurado para Duo en esta versión, así que no puedo leerlo. Cuando lo esté, permítelo en Salud > Compartir > Apps > Duo." : "No puedo leerlo: permítelo en Salud > Compartir > Apps > Duo." }, data: { available: false } }; }
  var d = r.days; if (d.length < 2) return { text: { en: "Health doesn't have enough resting heart rate readings yet.", es: "Salud aún no tiene suficientes medidas de pulso en reposo." }, data: { available: true, days: d.length } };
  var sum = 0, lo = 1e9, hi = 0, h = Math.floor(d.length / 2), a = 0, b = 0;
  for (var i = 0; i < d.length; i++) { var v = d[i].value; sum += v; lo = Math.min(lo, v); hi = Math.max(hi, v); if (i < h) a += v; if (i >= d.length - h) b += v; }
  var diff = (b - a) / h, avg = Math.round(sum / d.length);
  var tEn = diff > 2 ? "It's been going up, which can mean stress, illness or less sleep." : diff < -2 ? "It's been going down, often a sign of better fitness or rest." : "It's steady.";
  var tEs = diff > 2 ? "Ha ido subiendo, lo que puede indicar estrés, enfermedad o menos sueño." : diff < -2 ? "Ha ido bajando, a menudo señal de mejor forma o descanso." : "Se mantiene estable.";
  return { text: { en: "Your resting heart rate averaged " + avg + " bpm over " + d.length + " days (" + lo + " to " + hi + "). " + tEn, es: "Tu pulso en reposo fue de " + avg + " ppm de media en " + d.length + " días (de " + lo + " a " + hi + "). " + tEs }, data: { available: true, days: d.length, average: avg, low: lo, high: hi } };
}

function run(input) {
  var hours = Math.min(Math.max(input.hours || 24, 1), 168), r;
  try { r = duo.call("motion.activity", { from: Math.floor(Date.now() / 1000) - hours * 3600 }); }
  catch (e) { return { text: { en: "I can't read your activity: allow Motion & Fitness for Duo in Settings.", es: "No puedo leer tu actividad: permite Movimiento y forma física para Duo en Ajustes." }, data: { allowed: false } }; }
  var m = r.minutes, en = [], es = [];
  var K = [["walking", "walking", "andando"], ["running", "running", "corriendo"], ["cycling", "cycling", "en bici"], ["automotive", "in a vehicle", "en un vehículo"]];
  for (var i = 0; i < K.length; i++) if (m[K[i][0]] > 0) { en.push(m[K[i][0]] + " min " + K[i][1]); es.push(m[K[i][0]] + " min " + K[i][2]); }
  var active = m.walking + m.running + m.cycling;
  var head = "In the last " + hours + " h: ", headEs = "En las últimas " + hours + " h: ";
  if (!en.length) return { text: { en: head + "no movement recorded.", es: headEs + "no hay movimiento registrado." }, data: { allowed: true, active: 0 } };
  return { text: { en: head + en.join(", ") + ". That's " + active + " active minutes.", es: headEs + es.join(", ") + ". Son " + active + " minutos activos." }, data: { allowed: true, walking: m.walking, running: m.running, cycling: m.cycling, automotive: m.automotive, active: active, current: r.current } };
}

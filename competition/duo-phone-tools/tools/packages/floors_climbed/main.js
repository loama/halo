function midnight() { var d = new Date(); d.setHours(0, 0, 0, 0); return Math.floor(d.getTime() / 1000); }
function run(input) {
  var t;
  try { t = duo.call("motion.steps", { from: midnight() }); }
  catch (e) { return { text: { en: "I can't read your floors: allow Motion & Fitness for Duo in Settings.", es: "No puedo leer tus pisos: permite Movimiento y forma física para Duo en Ajustes." }, data: { allowed: false } }; }
  if (t.floorsUp === null) return { text: { en: "This iPhone doesn't count floors.", es: "Este iPhone no cuenta pisos." }, data: { allowed: true, up: null } };
  return { text: { en: "Today you've climbed " + t.floorsUp + " floors and gone down " + t.floorsDown + ", about " + (t.floorsUp * 3) + " m up.", es: "Hoy has subido " + t.floorsUp + " pisos y bajado " + t.floorsDown + ", unos " + (t.floorsUp * 3) + " m de subida." }, data: { allowed: true, up: t.floorsUp, down: t.floorsDown } };
}

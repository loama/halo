function fmt(x, es) { var s = String(Math.round(x)); return s.replace(/\B(?=(\d{3})+(?!\d))/g, es ? "." : ","); }
function midnight() { var d = new Date(); d.setHours(0, 0, 0, 0); return Math.floor(d.getTime() / 1000); }
function run(input) {
  var goal = input.goal || 8000, t;
  try { t = duo.call("motion.steps", { from: midnight() }); }
  catch (e) { return { text: { en: "I can't read your steps: allow Motion & Fitness for Duo in Settings > Privacy & Security.", es: "No puedo leer tus pasos: permite Movimiento y forma física para Duo en Ajustes > Privacidad y seguridad." }, data: { allowed: false } }; }
  var days = duo.call("motion.days", { days: 7 }), sum = 0;
  for (var i = 0; i < days.length - 1; i++) sum += days[i].steps;
  var avg = days.length > 1 ? sum / (days.length - 1) : 0, reached = t.steps >= goal;
  var km = t.meters ? Math.round(t.meters / 100) / 10 : null;
  var en = "You've walked " + fmt(t.steps) + " steps today" + (km ? " (" + km + " km)" : "") + ", " + (reached ? "goal of " + fmt(goal) + " reached." : fmt(goal - t.steps) + " short of your " + fmt(goal) + " goal.") + " Your daily average this week is " + fmt(avg) + ".";
  var es = "Hoy llevas " + fmt(t.steps, 1) + " pasos" + (km ? " (" + String(km).replace(".", ",") + " km)" : "") + ", " + (reached ? "objetivo de " + fmt(goal, 1) + " cumplido." : "te faltan " + fmt(goal - t.steps, 1) + " para tu objetivo de " + fmt(goal, 1) + ".") + " Tu media diaria esta semana es " + fmt(avg, 1) + ".";
  return { text: { en: en, es: es }, data: { allowed: true, steps: t.steps, goal: goal, reached: reached, average: Math.round(avg) } };
}

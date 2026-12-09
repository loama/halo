function fmt(x, es) { var s = String(Math.round(x)); return s.replace(/\B(?=(\d{3})+(?!\d))/g, es ? "." : ","); }
function midnight() { var d = new Date(); d.setHours(0, 0, 0, 0); return Math.floor(d.getTime() / 1000); }
function run(input) {
  var goal = input.goal || 8000, mins = Math.min(Math.max(input.minutes || 30, 1), 720);
  var t = duo.call("motion.steps", { from: midnight() }), h = new Date().getHours() + new Date().getMinutes() / 60;
  var frac = Math.min(Math.max((h - 8) / 14, 0.1), 1), expected = Math.round(goal * frac);
  if (t.steps >= expected) return { text: { en: "You're on track: " + fmt(t.steps) + " steps, about " + fmt(expected) + " expected by now.", es: "Vas bien: " + fmt(t.steps, 1) + " pasos, unos " + fmt(expected, 1) + " esperados a esta hora." }, data: { scheduled: false, steps: t.steps, expected: expected } };
  var gap = expected - t.steps;
  duo.call("notify.schedule", { title: "Time for a short walk", body: "About " + fmt(Math.min(gap, 2000)) + " steps gets you back on track.", after: mins * 60, id: "move" });
  return { text: { en: "You have " + fmt(t.steps) + " steps, " + fmt(gap) + " behind for this time. I'll remind you to take a walk in " + mins + " minutes.", es: "Llevas " + fmt(t.steps, 1) + " pasos, " + fmt(gap, 1) + " por detrás para esta hora. Te recordaré dar un paseo en " + mins + " minutos." }, data: { scheduled: true, steps: t.steps, expected: expected } };
}

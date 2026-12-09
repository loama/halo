function m(n) { return Math.round(n * 100) / 100; }
function run(input) {
  var bill = Number(input.bill), pct = Number(input.tip_percent), people = Math.max(1, Math.floor(Number(input.people) || 1));
  var tip = m(bill * pct / 100), total = m(bill + tip), each = m(total / people);
  if (input.round_up) { each = Math.ceil(each); total = m(each * people); }
  var line = "Tip " + tip.toFixed(2) + " (" + pct + "%), total " + total.toFixed(2) + ", " + each.toFixed(2) + " each for " + people + ".";
  var es = "Propina " + tip.toFixed(2) + " (" + pct + "%), total " + total.toFixed(2) + ", " + each.toFixed(2) + " por persona entre " + people + ".";
  return { text: { en: line, es: es }, data: { tip: tip, total: total, each: each, people: people } };
}

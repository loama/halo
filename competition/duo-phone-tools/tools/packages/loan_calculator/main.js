function m(n) { return Math.round(n * 100) / 100; }
function run(input) {
  var P = Number(input.principal), rate = Number(input.annual_rate) / 100 / 12, n = Math.round(Number(input.years) * 12);
  if (!(P > 0) || !(n > 0)) throw new Error("principal and years must be above zero");
  var pay = rate === 0 ? P / n : P * rate / (1 - Math.pow(1 + rate, -n));
  var interest = m(pay * n - P), rows = [], bal = P;
  for (var i = 1; i <= Math.min(Number(input.rows) || 3, 24, n); i++) {
    var int = bal * rate, princ = pay - int; bal -= princ;
    rows.push({ month: i, interest: m(int), principal: m(princ), balance: m(bal) });
  }
  var sched = rows.map(function (r) { return r.month + ": interest " + r.interest.toFixed(2) + ", principal " + r.principal.toFixed(2) + ", left " + r.balance.toFixed(2); }).join("\n");
  var schedEs = rows.map(function (r) { return r.month + ": intereses " + r.interest.toFixed(2) + ", capital " + r.principal.toFixed(2) + ", resta " + r.balance.toFixed(2); }).join("\n");
  return {
    text: { en: "Monthly payment " + m(pay).toFixed(2) + " for " + n + " months; total interest " + interest.toFixed(2) + ".\n" + sched,
            es: "Cuota mensual " + m(pay).toFixed(2) + " durante " + n + " meses; intereses totales " + interest.toFixed(2) + ".\n" + schedEs },
    data: { payment: m(pay), months: n, interest: interest, total: m(pay * n), schedule: rows }
  };
}

function money(s) { var n = s.replace(/[^\d.,]/g, ""); if (/,\d{2}$/.test(n)) n = n.replace(/\./g, "").replace(",", "."); else n = n.replace(/,/g, ""); return parseFloat(n); }
function parse(text) {
  var lines = text.split("\n").map(function (l) { return l.trim(); }).filter(Boolean);
  var merchant = lines.filter(function (l) { return /[a-záéíóúñ]{3,}/i.test(l) && !/total|iva|tarjeta|card|fecha|date/i.test(l); })[0] || "Unknown";
  var d = text.match(/\b(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{2,4})\b/), iso = text.match(/\b(20\d\d)-(\d\d)-(\d\d)\b/), date = "";
  if (iso) date = iso[0]; else if (d) { var y = d[3].length === 2 ? "20" + d[3] : d[3]; date = y + "-" + ("0" + d[2]).slice(-2) + "-" + ("0" + d[1]).slice(-2); }
  var total = NaN, amt = /(\d{1,3}(?:[.,\s]\d{3})*[.,]\d{2})/;
  lines.forEach(function (l) { if (isNaN(total) && /\b(total|importe|amount|a pagar|suma)\b/i.test(l) && !/sub ?total/i.test(l)) { var m = l.match(amt); if (m) total = money(m[1]); } });
  if (isNaN(total)) { var all = text.match(/\d+[.,]\d{2}/g) || []; all.forEach(function (a) { var v = money(a); if (isNaN(total) || v > total) total = v; }); }
  var currency = /€|eur/i.test(text) ? "EUR" : /£|gbp/i.test(text) ? "GBP" : /\$|usd/i.test(text) ? "USD" : "EUR";
  return {merchant: merchant, date: date, total: Math.round(total * 100) / 100, currency: currency};
}
function fmt(n) { return (Math.round(n * 100) / 100).toFixed(2); }
function run(input) {
  var log = duo.call("store.get", {key: "log"}) || [];
  if (input.action === "summary") {
    var month = input.month || (log.length ? log[log.length - 1].date.slice(0, 7) : "");
    var rows = log.filter(function (e) { return e.date.slice(0, 7) === month; });
    if (!rows.length) return {text: {en: "No expenses saved for " + (month || "this month") + ".", es: "No hay gastos guardados de " + (month || "este mes") + "."}, data: {count: 0, total: 0}};
    var by = {}, total = 0;
    rows.forEach(function (e) { by[e.merchant] = (by[e.merchant] || 0) + e.total; total += e.total; });
    var list = Object.keys(by).sort(function (a, b) { return by[b] - by[a]; }).map(function (k) { return k + " " + fmt(by[k]); }).join("; ");
    var cur = rows[0].currency;
    return {text: {en: month + ": " + rows.length + " expenses, " + fmt(total) + " " + cur + ". " + list + ".", es: month + ": " + rows.length + " gastos, " + fmt(total) + " " + cur + ". " + list + "."},
            data: {count: rows.length, total: Math.round(total * 100) / 100, month: month}};
  }
  if (input.action === "export") {
    if (!log.length) return {text: {en: "No expenses yet to export.", es: "Todavía no hay gastos que exportar."}, data: {rows: 0, shared: false}};
    var csv = "date,merchant,total,currency\n" + log.map(function (e) { return [e.date, '"' + e.merchant.replace(/"/g, "'") + '"', fmt(e.total), e.currency].join(","); }).join("\n") + "\n";
    var path = duo.call("file.write", {name: "expenses.csv", text: csv});
    var s = duo.call("share.sheet", {files: [path]});
    if (!s.shared) return {text: {en: "Made expenses.csv with " + log.length + " rows. Didn't share it.", es: "He hecho expenses.csv con " + log.length + " filas. No lo he compartido."}, files: [path], data: {rows: log.length, shared: false}};
    return {text: {en: "Shared expenses.csv with " + log.length + " rows.", es: "He compartido expenses.csv con " + log.length + " filas."}, files: [path], data: {rows: log.length, shared: true}};
  }
  var scan = duo.call("scan.document", {});
  if (scan.cancelled) return {text: {en: "Scan cancelled, nothing saved.", es: "Escaneo cancelado, no he guardado nada."}, data: {saved: false}};
  var e = parse(scan.text);
  if (isNaN(e.total)) return {text: {en: "I couldn't find a total on that receipt. Try again with the whole receipt in view.", es: "No encuentro el total en ese ticket. Prueba otra vez con el ticket entero a la vista."}, data: {saved: false}};
  log.push(e);
  if (log.length > 300) log = log.slice(-300);
  duo.call("store.set", {key: "log", value: log});
  var m = e.date.slice(0, 7), sum = 0, n = 0;
  log.forEach(function (x) { if (x.date.slice(0, 7) === m) { sum += x.total; n++; } });
  return {text: {en: "Saved " + fmt(e.total) + " " + e.currency + " at " + e.merchant + (e.date ? " on " + e.date : "") + ". " + n + " expenses this month, " + fmt(sum) + " " + e.currency + ".",
                 es: "He guardado " + fmt(e.total) + " " + e.currency + " en " + e.merchant + (e.date ? " el " + e.date : "") + ". " + n + " gastos este mes, " + fmt(sum) + " " + e.currency + "."},
          data: {saved: true, merchant: e.merchant, date: e.date, total: e.total, currency: e.currency}};
}

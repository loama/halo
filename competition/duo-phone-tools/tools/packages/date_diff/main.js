var DAYS_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
var DAYS_ES = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
function parse(s) {
  s = String(s || "").trim().toLowerCase();
  if (s === "today" || s === "hoy" || s === "") { var n = new Date(); return Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()); }
  var m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s) || null;
  var y, mo, d;
  if (m) { y = +m[1]; mo = +m[2]; d = +m[3]; }
  else { m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s); if (!m) throw new Error("a date like 2026-12-04: " + s); d = +m[1]; mo = +m[2]; y = +m[3]; }
  var t = Date.UTC(y, mo - 1, d), c = new Date(t);
  if (c.getUTCMonth() !== mo - 1 || c.getUTCDate() !== d) throw new Error("not a real date: " + s);
  return t;
}
function iso(t) { return new Date(t).toISOString().slice(0, 10); }
function run(input) {
  var a = parse(input.from), DAY = 86400000;
  if (input.add_days !== undefined && input.add_days !== null && (input.to === undefined || input.to === null || input.to === "")) {
    var t = a + Math.round(Number(input.add_days)) * DAY, wd = new Date(t).getUTCDay();
    return { text: { en: iso(a) + " + " + input.add_days + " days = " + iso(t) + " (" + DAYS_EN[wd] + ")",
                     es: iso(a) + " + " + input.add_days + " días = " + iso(t) + " (" + DAYS_ES[wd] + ")" }, data: { date: iso(t) } };
  }
  var b = parse(input.to), sign = b >= a ? 1 : -1, lo = Math.min(a, b), hi = Math.max(a, b);
  var days = Math.round((hi - lo) / DAY), business = 0;
  for (var x = lo + DAY; x <= hi; x += DAY) { var w = new Date(x).getUTCDay(); if (w !== 0 && w !== 6) business++; }
  var weeks = Math.floor(days / 7), rest = days % 7;
  return { text: { en: "From " + iso(a) + " to " + iso(b) + ": " + days + " days (" + weeks + " weeks and " + rest + " days), " + business + " working days" + (sign < 0 ? ", in the past." : "."),
                   es: "Del " + iso(a) + " al " + iso(b) + ": " + days + " días (" + weeks + " semanas y " + rest + " días), " + business + " días hábiles" + (sign < 0 ? ", en el pasado." : ".") },
           data: { days: days * sign, weeks: weeks, business: business } };
}

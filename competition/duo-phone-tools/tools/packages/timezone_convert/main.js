var CITIES = { "new york": "America/New_York", nyc: "America/New_York", "nueva york": "America/New_York", boston: "America/New_York", miami: "America/New_York",
  "san francisco": "America/Los_Angeles", sf: "America/Los_Angeles", "los angeles": "America/Los_Angeles", la: "America/Los_Angeles", seattle: "America/Los_Angeles",
  chicago: "America/Chicago", texas: "America/Chicago", austin: "America/Chicago", denver: "America/Denver", toronto: "America/Toronto",
  "mexico city": "America/Mexico_City", "ciudad de mexico": "America/Mexico_City", "ciudad de méxico": "America/Mexico_City", cdmx: "America/Mexico_City",
  "buenos aires": "America/Argentina/Buenos_Aires", "sao paulo": "America/Sao_Paulo", "são paulo": "America/Sao_Paulo", bogota: "America/Bogota", "bogotá": "America/Bogota", lima: "America/Lima", santiago: "America/Santiago",
  london: "Europe/London", londres: "Europe/London", madrid: "Europe/Madrid", barcelona: "Europe/Madrid", paris: "Europe/Paris", "parís": "Europe/Paris", berlin: "Europe/Berlin", "berlín": "Europe/Berlin", rome: "Europe/Rome", roma: "Europe/Rome", amsterdam: "Europe/Amsterdam", lisbon: "Europe/Lisbon", lisboa: "Europe/Lisbon",
  moscow: "Europe/Moscow", istanbul: "Europe/Istanbul", dubai: "Asia/Dubai", india: "Asia/Kolkata", delhi: "Asia/Kolkata", mumbai: "Asia/Kolkata", bangalore: "Asia/Kolkata",
  beijing: "Asia/Shanghai", "pekín": "Asia/Shanghai", shanghai: "Asia/Shanghai", "hong kong": "Asia/Hong_Kong", singapore: "Asia/Singapore", tokyo: "Asia/Tokyo", "tokio": "Asia/Tokyo", seoul: "Asia/Seoul",
  sydney: "Australia/Sydney", melbourne: "Australia/Melbourne", auckland: "Pacific/Auckland", utc: "UTC", gmt: "UTC",
  pst: "America/Los_Angeles", pdt: "America/Los_Angeles", est: "America/New_York", edt: "America/New_York", cst: "America/Chicago", cet: "Europe/Paris", cest: "Europe/Paris", jst: "Asia/Tokyo", ist: "Asia/Kolkata" };
function zone(name) {
  var k = String(name).trim().toLowerCase();
  if (CITIES[k]) return CITIES[k];
  if (k.indexOf("/") >= 0) { duo.call("time.offset", { zone: name.trim() }); return name.trim(); }
  var found = duo.call("time.zones", { query: k });
  if (!found || !found.length) throw new Error("no time zone for " + name);
  return found[0].id;
}
function clock(s) {
  s = String(s).trim().toLowerCase();
  var m = /^(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?$/.exec(s);
  if (!m) throw new Error("a time like 15:00 or 3pm: " + s);
  var h = +m[1], mi = +(m[2] || 0);
  if (m[3]) { if (h < 1 || h > 12) throw new Error("bad time " + s); h = h % 12 + (m[3][0] === "p" ? 12 : 0); }
  if (h > 23 || mi > 59) throw new Error("bad time " + s);
  return [h, mi];
}
function pad(n) { return (n < 10 ? "0" : "") + n; }
function run(input) {
  var now = duo.call("time.now", {});
  var from = input.from ? zone(input.from) : now.zone;
  var targets = String(input.to).split(",").map(function (s) { return s.trim(); }).filter(Boolean);
  var epoch;
  if (!input.time || /^(now|ahora)$/i.test(String(input.time).trim())) { epoch = now.epoch; }
  else {
    var hm = clock(input.time), y, mo, d;
    if (input.date) { var dm = /^(\d{4})-(\d{2})-(\d{2})$/.exec(input.date); if (!dm) throw new Error("date like 2026-12-04"); y = +dm[1]; mo = +dm[2]; d = +dm[3]; }
    else { var off0 = duo.call("time.offset", { zone: from, epoch: now.epoch }).offset, local = new Date((now.epoch + off0) * 1000); y = local.getUTCFullYear(); mo = local.getUTCMonth() + 1; d = local.getUTCDate(); }
    var guess = Date.UTC(y, mo - 1, d, hm[0], hm[1]) / 1000;
    var off = duo.call("time.offset", { zone: from, epoch: guess }).offset;
    epoch = guess - off;
    off = duo.call("time.offset", { zone: from, epoch: epoch }).offset;
    epoch = guess - off;
  }
  function at(z) {
    var o = duo.call("time.offset", { zone: z, epoch: epoch }), t = new Date((epoch + o.offset) * 1000);
    return { zone: z, time: pad(t.getUTCHours()) + ":" + pad(t.getUTCMinutes()), date: t.toISOString().slice(0, 10), abbreviation: o.abbreviation, offset: o.offset };
  }
  var src = at(from), rows = targets.map(function (t) { return at(zone(t)); });
  function day(r) { return r.date === src.date ? "" : r.date > src.date ? " (next day)" : " (day before)"; }
  function dayEs(r) { return r.date === src.date ? "" : r.date > src.date ? " (día siguiente)" : " (día anterior)"; }
  var label = input.from || from;
  var en = src.time + " in " + label + " (" + from + ", " + src.date + ") is:\n" + rows.map(function (r) { return "- " + r.time + day(r) + " in " + r.zone + " (" + r.abbreviation + ")"; }).join("\n");
  var es = "Las " + src.time + " en " + label + " (" + from + ", " + src.date + ") son:\n" + rows.map(function (r) { return "- " + r.time + dayEs(r) + " en " + r.zone + " (" + r.abbreviation + ")"; }).join("\n");
  return { text: { en: en, es: es }, data: { from: from, count: rows.length, times: rows } };
}

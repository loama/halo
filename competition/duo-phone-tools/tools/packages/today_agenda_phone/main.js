function hm(epoch, off) { var d = new Date((epoch + off) * 1000); return ("0" + d.getUTCHours()).slice(-2) + ":" + ("0" + d.getUTCMinutes()).slice(-2); }
function run(input) {
  var days = Math.max(1, Math.min(7, input.days || 2));
  var now = duo.call("time.now", {}), off = now.offset, start = Math.floor((now.epoch + off) / 86400) * 86400 - off;
  var r = duo.call("calendar.events", {from: start, to: start + days * 86400, limit: 100});
  var ev = r.events;
  var span = days === 1 ? "today" : "in the next " + days + " days", lapso = days === 1 ? "hoy" : "en los próximos " + days + " días";
  if (!ev.length) return {text: {en: "Nothing on your calendar " + span + ".", es: "No tienes nada en el calendario " + lapso + "."}, data: {count: 0}};
  var next = ev.filter(function (e) { return e.endEpoch > now.epoch; })[0];
  var timed = ev.filter(function (e) { return !e.allDay; }), best = 0, bestAt = "";
  for (var d = 0; d < days; d++) {
    var cursor = Math.max(start + d * 86400 + 9 * 3600, now.epoch), end = start + d * 86400 + 19 * 3600;
    timed.filter(function (e) { return e.startEpoch < end && e.endEpoch > cursor; }).forEach(function (e) {
      if (e.startEpoch - cursor > best) { best = e.startEpoch - cursor; bestAt = hm(cursor, off); }
      cursor = Math.max(cursor, e.endEpoch);
    });
    if (end - cursor > best) { best = end - cursor; bestAt = hm(cursor, off); }
  }
  var list = ev.slice(0, 6).map(function (e) { return (e.allDay ? "all day" : hm(e.startEpoch, off)) + " " + e.title; }).join("; ");
  var lista = ev.slice(0, 6).map(function (e) { return (e.allDay ? "todo el día" : hm(e.startEpoch, off)) + " " + e.title; }).join("; ");
  var free = best >= 1800 ? " Longest free stretch: " + Math.round(best / 360) / 10 + " h from " + bestAt + "." : "";
  var libre = best >= 1800 ? " Tu rato libre más largo: " + Math.round(best / 360) / 10 + " h desde las " + bestAt + "." : "";
  return {text: {en: ev.length + " events " + span + ": " + list + "." + (next ? " Next: " + next.title + (next.location ? " at " + next.location.slice(0, 60) : "") + "." : "") + free,
                 es: ev.length + " eventos " + lapso + ": " + lista + "." + (next ? " El siguiente: " + next.title + (next.location ? " en " + next.location.slice(0, 60) : "") + "." : "") + libre},
          data: {count: ev.length, next: next ? next.title : "", freeHours: Math.round(best / 360) / 10}};
}

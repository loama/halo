function list(p) {
  var en = [], es = [];
  for (var i = 0; i < p.length; i++) { var w = p[i].at ? p[i].at.slice(0, 16).replace("T", " ") : "on arrival"; en.push(p[i].title + " (" + w + ", " + p[i].id + ")"); es.push(p[i].title + " (" + (p[i].at ? w : "al llegar") + ", " + p[i].id + ")"); }
  return { en: en.join("; "), es: es.join("; ") };
}
function run(input) {
  if (input.cancel) {
    var id = String(input.cancel); if (id.indexOf("tool.") !== 0) id = "tool." + id;
    var r = duo.call("notify.cancel", { id: id });
    if (!r.found) {
      var left = duo.call("notify.pending", {});
      if (!left.length) return { text: { en: "No reminder " + id + " is scheduled, and none from Duo's tools are. Nothing was cancelled.", es: "No hay ningún aviso " + id + " programado, ni otros de las herramientas de Duo. No se canceló nada." }, data: { missing: id, count: 0 } };
      var l = list(left);
      return { text: { en: "No reminder " + id + " is scheduled. Nothing was cancelled. Scheduled: " + l.en + ".", es: "No hay ningún aviso " + id + " programado. No se canceló nada. Programados: " + l.es + "." }, data: { missing: id, count: left.length } };
    }
    if (!r.cancelled) return { text: { en: "Didn't cancel " + id + ".", es: "No se canceló " + id + "." }, data: { declined: id } };
    return { text: { en: "Cancelled " + id + ".", es: "Cancelado " + id + "." }, data: { cancelled: id } };
  }
  var p = duo.call("notify.pending", {});
  if (!p.length) return { text: { en: "No reminders from Duo's tools are scheduled.", es: "No hay avisos de las herramientas de Duo programados." }, data: { count: 0 } };
  var s = list(p);
  return { text: { en: p.length + " scheduled: " + s.en + ".", es: p.length + " programados: " + s.es + "." }, data: { count: p.length } };
}

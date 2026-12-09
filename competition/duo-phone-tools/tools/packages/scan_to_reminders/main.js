function run(input) {
  var s = duo.call("scan.text", {maxChars: 6000});
  if (s.cancelled) return {text: {en: "Scan cancelled.", es: "Escaneo cancelado."}, data: {added: 0}};
  var items = s.text.split("\n").map(function (l) { return l.replace(/^\s*([-*•·□☐✓✔]|\[ ?\]|\d+[.)])\s*/, "").trim(); })
    .filter(function (l) { return l.length >= 2; }).slice(0, 30).map(function (l) { return {title: l.slice(0, 200)}; });
  if (!items.length) return {text: {en: "I didn't find any lines to add.", es: "No he encontrado líneas que añadir."}, data: {added: 0}};
  var args = {items: items};
  if (input.list) args.list = input.list;
  var r = duo.call("reminders.add", args);
  if (!r.added) return {text: {en: "Didn't add the " + items.length + " lines I read.", es: "No he añadido las " + items.length + " líneas que leí."}, data: {added: 0}};
  var n = r.added === 1 ? "1 reminder" : r.added + " reminders", m = r.added === 1 ? "1 recordatorio" : r.added + " recordatorios";
  return {text: {en: "Added " + n + " to " + r.list + ".", es: "He añadido " + m + " a " + r.list + "."}, data: {added: r.added}};
}

function run(input) {
  var c = (duo.call("clipboard.read", {}) || "").trim();
  if (!c) return {text: {en: "The clipboard is empty, so there's nothing to remind you of.", es: "El portapapeles está vacío, así que no hay nada que recordar."}, data: {added: 0}};
  var lines = c.split("\n"), title = lines[0].slice(0, 200), notes = c.length > title.length ? c.slice(0, 1000) : undefined;
  var args = {title: title};
  if (notes) args.notes = notes;
  if (input.due) args.due = input.due;
  var r = duo.call("reminders.add", args);
  if (!r.added) return {text: {en: "Didn't add \"" + title + "\".", es: "No he añadido \"" + title + "\"."}, data: {added: 0}};
  return {text: {en: "Added the reminder \"" + title + "\" to " + r.list + ".", es: "He añadido el recordatorio \"" + title + "\" a " + r.list + "."}, data: {added: 1}};
}

function run(input) {
  if (input.label && input.action) {
    if (!/^(https|shortcuts|duosidecar):\/\//.test(input.action)) return { text: { en: "The action must be an https, shortcuts:// or duosidecar:// link.", es: "La acción tiene que ser un enlace https, shortcuts:// o duosidecar://." }, data: { saved: false } };
    duo.call("store.set", { key: String(input.label).toLowerCase().slice(0, 40), value: input.action });
    return { text: { en: "Tags labeled \"" + input.label + "\" will now run " + input.action + ".", es: "Las etiquetas con el nombre \"" + input.label + "\" ahora ejecutarán " + input.action + "." }, data: { saved: true } };
  }
  if (!duo.call("nfc.available", {})) return { text: { en: "This iPhone or build can't read NFC tags.", es: "Este iPhone o esta versión no puede leer etiquetas NFC." }, data: { acted: false, available: false } };
  var r = duo.call("nfc.read", {});
  if (!r.read) return { text: { en: "No tag was read.", es: "No se leyó ninguna etiqueta." }, data: { acted: false } };
  var map = duo.call("store.get", {}) || {}, action = null, from = null, label = null;
  for (var i = 0; i < r.records.length && !action; i++) { var x = r.records[i]; if (x.type === "text") { label = x.value; var m = map[x.value.toLowerCase()]; if (m) { action = m; from = "label"; } } }
  for (var j = 0; j < r.records.length && !action; j++) { var y = r.records[j]; if (y.type === "uri" && /^(https|shortcuts|duosidecar):\/\//.test(y.value)) { action = y.value; from = "tag"; } }
  if (!action) return { text: { en: "This tag" + (label ? " (\"" + label + "\")" : "") + " has no action. Assign one with a label and an action, or write a link to it with Set up an NFC tag.", es: "Esta etiqueta" + (label ? " (\"" + label + "\")" : "") + " no tiene acción. Asígnale una con su nombre y una acción, o escríbele un enlace con Configurar una etiqueta NFC." }, data: { acted: false, label: label } };
  var o = duo.call("open.url", { url: action });
  return { text: { en: (o.opened ? "Ran " : "Didn't run ") + action + ".", es: (o.opened ? "Ejecuté " : "No ejecuté ") + action + "." }, data: { acted: o.opened, from: from, action: action } };
}

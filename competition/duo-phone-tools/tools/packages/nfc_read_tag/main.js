function run(input) {
  if (!duo.call("nfc.available", {})) return { text: { en: "This iPhone or build can't read NFC tags.", es: "Este iPhone o esta versión no puede leer etiquetas NFC." }, data: { available: false } };
  var r = duo.call("nfc.read", {});
  if (!r.read) return { text: { en: "No tag was read.", es: "No se leyó ninguna etiqueta." }, data: { available: true, records: 0 } };
  if (!r.records.length) return { text: { en: "The tag is empty" + (r.writable ? " and can be written." : "."), es: "La etiqueta está vacía" + (r.writable ? " y se puede escribir." : ".") }, data: { available: true, records: 0, writable: r.writable } };
  var en = [], es = [];
  for (var i = 0; i < r.records.length; i++) {
    var x = r.records[i];
    if (x.type === "uri") { en.push("a link, " + x.value); es.push("un enlace, " + x.value); }
    else if (x.type === "text") { en.push("the text \"" + x.value + "\""); es.push("el texto \"" + x.value + "\""); }
    else { en.push("data (" + (x.mimeType || x.type) + ")"); es.push("datos (" + (x.mimeType || x.type) + ")"); }
  }
  return { text: { en: "The tag holds " + en.join(" and ") + ". " + (r.writable ? "It can be rewritten." : "It's locked."), es: "La etiqueta contiene " + es.join(" y ") + ". " + (r.writable ? "Se puede reescribir." : "Está bloqueada.") }, data: { available: true, records: r.records.length, writable: r.writable } };
}

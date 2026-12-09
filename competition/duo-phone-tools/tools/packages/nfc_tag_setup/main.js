function run(input) {
  var v = String(input.value).trim(), url;
  if (input.action === "link") {
    if (!/^https:\/\//.test(v)) return { text: { en: "A tag link needs to start with https://.", es: "Un enlace para la etiqueta tiene que empezar por https://." }, data: { written: false } };
    url = v;
  } else if (input.action === "tool") url = "duosidecar://tool/" + encodeURIComponent(v);
  else url = "shortcuts://run-shortcut?name=" + encodeURIComponent(v);
  if (!duo.call("nfc.available", {})) return { text: { en: "This iPhone or build can't write NFC tags.", es: "Este iPhone o esta versión no puede escribir etiquetas NFC." }, data: { written: false, available: false } };
  var records = [{ type: "uri", value: url }];
  if (input.label) records.push({ type: "text", value: String(input.label).slice(0, 40), language: "en" });
  var r = duo.call("nfc.write", { records: records });
  if (!r.written) return { text: { en: "I didn't write the tag" + (r.declined ? " (not confirmed)." : "."), es: "No escribí la etiqueta" + (r.declined ? " (no se confirmó)." : ".") }, data: { written: false } };
  return { text: { en: "The tag now holds " + url + (input.label ? " and the label \"" + input.label + "\"" : "") + ". Hold your iPhone to it to run it.", es: "La etiqueta ahora contiene " + url + (input.label ? " y la etiqueta \"" + input.label + "\"" : "") + ". Acerca el iPhone para ejecutarla." }, data: { written: true, url: url } };
}

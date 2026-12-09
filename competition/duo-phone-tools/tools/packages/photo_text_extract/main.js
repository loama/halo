function run(input) {
  var p = duo.call("photos.pick", {limit: 1});
  if (p.cancelled || !p.files.length) return {text: {en: "No photo picked.", es: "No elegiste ninguna foto."}, data: {copied: false, lines: 0}};
  var r = duo.call("image.text", {path: p.files[0]});
  if (!r.text) return {text: {en: "I didn't find any text in that photo.", es: "No he encontrado texto en esa foto."}, data: {copied: false, lines: 0}};
  if (input.copy) duo.call("clipboard.write", {text: r.text});
  var preview = r.text.replace(/\s+/g, " ").slice(0, 160);
  return {text: {en: (input.copy ? "Copied " : "Found ") + r.lines + " lines: " + preview, es: (input.copy ? "He copiado " : "He encontrado ") + r.lines + " líneas: " + preview},
          data: {copied: !!input.copy, lines: r.lines}};
}

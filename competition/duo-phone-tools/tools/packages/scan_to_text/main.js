function run(input) {
  var s = duo.call("scan.text", {maxChars: 4000});
  if (s.cancelled || !s.text) return {text: {en: "Nothing scanned, the clipboard is unchanged.", es: "No he escaneado nada, el portapapeles sigue igual."}, data: {copied: false}};
  duo.call("clipboard.write", {text: s.text});
  var preview = s.text.replace(/\s+/g, " ").slice(0, 120);
  return {text: {en: "Copied " + s.text.length + " characters: " + preview, es: "He copiado " + s.text.length + " caracteres: " + preview}, data: {copied: true, characters: s.text.length}};
}

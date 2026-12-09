function run(input) {
  var s = duo.call("scan.document", {maxChars: 2000});
  if (s.cancelled) return {text: {en: "Scan cancelled.", es: "Escaneo cancelado."}, data: {pages: 0, shared: false}};
  var first = (s.text.split("\n").filter(function (l) { return l.trim(); })[0] || "").slice(0, 80);
  var pages = s.pages === 1 ? "1 page" : s.pages + " pages", paginas = s.pages === 1 ? "1 página" : s.pages + " páginas";
  var en = "Scanned " + pages + " to a PDF" + (first ? ", starting \"" + first + "\"" : "") + ".";
  var es = "He escaneado " + paginas + " a un PDF" + (first ? ", que empieza por \"" + first + "\"" : "") + ".";
  var shared = false;
  if (input.share) {
    shared = duo.call("share.sheet", {files: [s.file]}).shared;
    en += shared ? " Shared it." : " Didn't share it."; es += shared ? " Lo he compartido." : " No lo he compartido.";
  }
  return {text: {en: en, es: es}, files: [s.file], data: {pages: s.pages, shared: shared}};
}

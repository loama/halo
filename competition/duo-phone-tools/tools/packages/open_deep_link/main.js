function run(input) {
  var r = duo.call("open.url", {url: input.url.trim()});
  var scheme = input.url.trim().split(":")[0];
  if (!r.opened) return {text: {en: "Didn't open the " + scheme + " link.", es: "No he abierto el enlace " + scheme + "."}, data: {opened: false}};
  return {text: {en: "Opened the " + scheme + " link.", es: "He abierto el enlace " + scheme + "."}, data: {opened: true}};
}

function classify(v) {
  var w = /^WIFI:/i.test(v) ? v.match(/(?:^WIFI:|;)S:((?:\\.|[^;])*)/i) : null;
  if (w) return {kind: "wifi", en: "a Wi-Fi network code for " + w[1].replace(/\\(.)/g, "$1"), es: "un código de la red Wi-Fi " + w[1].replace(/\\(.)/g, "$1")};
  if (/^BEGIN:VCARD/i.test(v)) { var fn = (v.match(/FN:([^\n;]+)/) || [])[1] || "someone"; return {kind: "contact", en: "a contact card for " + fn, es: "una tarjeta de contacto de " + fn}; }
  var g = v.match(/^geo:(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)/i);
  if (g) return {kind: "place", en: "a place at " + g[1] + ", " + g[2], es: "un lugar en " + g[1] + ", " + g[2]};
  if (/^https?:\/\//i.test(v)) { var host = v.replace(/^https?:\/\//i, "").split(/[\/?#]/)[0]; return {kind: "link", host: host, en: "a link to " + host, es: "un enlace a " + host}; }
  if (/^mailto:/i.test(v)) return {kind: "email", en: "an email address, " + v.slice(7), es: "una dirección de correo, " + v.slice(7)};
  if (/^(tel|sms):/i.test(v)) return {kind: "phone", en: "a phone number, " + v.replace(/^\w+:/, ""), es: "un número de teléfono, " + v.replace(/^\w+:/, "")};
  if (/^\d{8,14}$/.test(v)) return {kind: "product", en: "a product barcode, " + v, es: "un código de barras de producto, " + v};
  return {kind: "text", en: "this text: " + v.slice(0, 200), es: "este texto: " + v.slice(0, 200)};
}

function run(input) {
  var s = duo.call("scan.codes", {});
  if (s.cancelled || !s.codes.length) return {text: {en: "No code scanned.", es: "No he escaneado ningún código."}, data: {kind: "none", opened: false}};
  var v = s.codes[0].value, c = classify(v), opened = false;
  var en = "It's " + c.en + ".", es = "Es " + c.es + ".";
  if (c.kind === "link" && input.open) {
    opened = duo.call("open.url", {url: v}).opened;
    en += opened ? " Opened it." : " Didn't open it."; es += opened ? " Lo he abierto." : " No lo he abierto.";
  }
  return {text: {en: en, es: es}, data: {kind: c.kind, value: v, opened: opened}};
}

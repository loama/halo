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
  var p = duo.call("photos.pick", {limit: 1});
  if (p.cancelled || !p.files.length) return {text: {en: "No photo picked.", es: "No elegiste ninguna foto."}, data: {count: 0}};
  var codes = duo.call("image.codes", {path: p.files[0]});
  if (!codes.length) return {text: {en: "I didn't find a code in that picture.", es: "No he encontrado ningún código en esa imagen."}, data: {count: 0}};
  var cs = codes.map(function (c) { return classify(c.value); });
  return {text: {en: "Found " + cs.map(function (c) { return c.en; }).join("; and ") + ".", es: "He encontrado " + cs.map(function (c) { return c.es; }).join("; y ") + "."},
          data: {count: codes.length, kind: cs[0].kind, values: codes.map(function (c) { return c.value; })}};
}

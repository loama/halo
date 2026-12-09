function field(v, k) { var m = v.match(new RegExp("(?:^WIFI:|;)" + k + ":((?:\\\\.|[^;])*)", "i")); return m ? m[1].replace(/\\(.)/g, "$1") : ""; }
function run(input) {
  var s = duo.call("scan.codes", {kinds: ["qr"]});
  if (s.cancelled || !s.codes.length) return {text: {en: "No code scanned.", es: "No he escaneado ningún código."}, data: {copied: false}};
  var v = s.codes[0].value;
  if (!/^WIFI:/i.test(v)) return {text: {en: "That code isn't a Wi-Fi code.", es: "Ese código no es de una red Wi-Fi."}, data: {copied: false}};
  var ssid = field(v, "S"), pass = field(v, "P"), type = field(v, "T") || "open";
  var join = "To join, open Settings > Wi-Fi, tap " + ssid + " and paste it.", unirse = "Para unirte, abre Ajustes > Wi-Fi, toca " + ssid + " y pégala.";
  if (!pass) return {text: {en: "It's the open network " + ssid + ", with no password. Join it in Settings > Wi-Fi.", es: "Es la red abierta " + ssid + ", sin contraseña. Únete en Ajustes > Wi-Fi."}, data: {ssid: ssid, copied: false}};
  var ok = duo.call("user.confirm", {question: "Copy the password for " + ssid + " to the clipboard?"});
  if (!ok) return {text: {en: "Network " + ssid + " (" + type + "). Didn't copy the password.", es: "Red " + ssid + " (" + type + "). No he copiado la contraseña."}, data: {ssid: ssid, copied: false}};
  duo.call("clipboard.write", {text: pass});
  return {text: {en: "Network " + ssid + " (" + type + "). Copied the password. " + join, es: "Red " + ssid + " (" + type + "). He copiado la contraseña. " + unirse}, data: {ssid: ssid, copied: true}};
}

function run(input) {
  var b = duo.call("battery.info", {}), s = duo.call("system.info", {}), v = duo.call("volume.info", {}), n = duo.call("net.status", {});
  var netEn = !n.connected ? "offline" : n.interface === "wifi" ? "on Wi-Fi" : n.interface === "cellular" ? "on cellular" : "online";
  var netEs = !n.connected ? "sin conexión" : n.interface === "wifi" ? "con wifi" : n.interface === "cellular" ? "con datos móviles" : "conectado";
  var hot = s.thermal === "serious" || s.thermal === "critical";
  var en = "Battery " + b.percent + "%" + (b.charging ? " (charging)" : "") + (b.lowPower ? ", Low Power Mode on" : "") + ". Storage: " + v.freeText + " free of " + v.totalText + " (" + v.percentFree + "%). Network: " + netEn + (n.lowDataMode ? ", Low Data Mode" : "") + ". " + (hot ? "It's running hot." : "Temperature is normal.") + " " + s.os + ".";
  var es = "Batería " + b.percent + "%" + (b.charging ? " (cargando)" : "") + (b.lowPower ? ", modo de bajo consumo activado" : "") + ". Almacenamiento: " + v.freeText + " libres de " + v.totalText + " (" + v.percentFree + "%). Red: " + netEs + (n.lowDataMode ? ", modo de datos reducidos" : "") + ". " + (hot ? "Está caliente." : "La temperatura es normal.") + " " + s.os + ".";
  return { text: { en: en, es: es }, data: { percent: b.percent, charging: b.charging, percentFree: v.percentFree, network: n.connected ? n.interface : "none", thermal: s.thermal } };
}

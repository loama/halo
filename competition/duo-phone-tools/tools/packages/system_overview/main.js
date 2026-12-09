function up(s) { var d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return (d ? d + " d " : "") + h + " h " + m + " min"; }
function run(input) {
  var s = duo.call("system.info", {}), used = Math.round((1 - s.memoryFree / s.memory) * 100);
  var mem = ["Using " + used + "% of " + s.memoryText + " memory (" + s.memoryFreeText + " available).", "Usando el " + used + "% de " + s.memoryText + " de memoria (" + s.memoryFreeText + " disponibles)."];
  var upl = ["Up for " + up(s.uptime) + (s.uptime > 14 * 86400 ? "; a restart now and then clears out leftovers." : "."), "Encendido desde hace " + up(s.uptime) + (s.uptime > 14 * 86400 ? "; reiniciar de vez en cuando limpia restos." : ".")];
  var rest = [s.cores + " cores, temperature " + s.thermal + (s.lowPower ? ", Low Power Mode on" : "") + ", macOS " + s.os + ".", s.cores + " núcleos, temperatura " + s.thermal + (s.lowPower ? ", modo de bajo consumo activado" : "") + ", macOS " + s.os + "."];
  var parts = input.section === "memory" ? [mem] : input.section === "uptime" ? [upl] : [mem, upl, rest];
  return { text: { en: parts.map(function (p) { return p[0]; }).join(" "), es: parts.map(function (p) { return p[1]; }).join(" ") },
           data: { memoryUsedPercent: used, cores: s.cores, uptime: s.uptime, thermal: s.thermal } };
}

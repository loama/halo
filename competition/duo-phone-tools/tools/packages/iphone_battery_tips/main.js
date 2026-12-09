function fmt(x, es) { var s = String(Math.round(x)); return s.replace(/\B(?=(\d{3})+(?!\d))/g, es ? "." : ","); }
function run(input) {
  var b = duo.call("battery.info", {}), n = duo.call("net.status", {});
  var p = b.percent, en = [], es = [];
  en.push(p === null ? "I can't read the battery level here." : "Your iPhone is at " + p + "%" + (b.charging ? " and charging." : b.full ? " and full." : "."));
  es.push(p === null ? "Aquí no puedo leer el nivel de batería." : "Tu iPhone está al " + p + "%" + (b.charging ? " y cargando." : b.full ? " y lleno." : "."));
  var hot = b.thermal === "serious" || b.thermal === "critical";
  if (hot) { en.push("It's warm, so take off the case and keep it out of the sun while it charges."); es.push("Está caliente: quítale la funda y no lo dejes al sol mientras carga."); }
  if (!b.charging && p !== null && p <= 30) {
    if (b.lowPower) { en.push("Low Power Mode is already on."); es.push("El modo de bajo consumo ya está activado."); }
    else { en.push("Turn on Low Power Mode in Control Center. I can't switch it myself on iOS, but I can run a shortcut of yours that does."); es.push("Activa el modo de bajo consumo en el Centro de control. En iOS no puedo activarlo yo, pero puedo ejecutar un atajo tuyo que lo haga."); }
    en.push("Lower the brightness and close the camera and maps when you're done."); es.push("Baja el brillo y cierra la cámara y los mapas cuando termines.");
  } else if (b.lowPower && p !== null && p >= 80) { en.push("You can turn Low Power Mode off now; it's at " + p + "%."); es.push("Ya puedes desactivar el modo de bajo consumo: está al " + p + "%."); }
  var cell = n.interface === "cellular";
  if (cell && !b.charging) { en.push("You're on cellular, which uses more battery than Wi-Fi; join a Wi-Fi network when you can."); es.push("Estás con datos móviles, que gastan más batería que el wifi; conéctate a un wifi cuando puedas."); }
  if (en.length === 1) { en.push("Nothing to change: it's doing fine."); es.push("No hay nada que cambiar: va bien."); }
  return { text: { en: en.join(" "), es: es.join(" ") }, data: { percent: p, charging: b.charging, lowPower: b.lowPower, hot: hot, cellular: cell } };
}

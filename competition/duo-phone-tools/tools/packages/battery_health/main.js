function run(input) {
  var b = duo.call("battery.info", {});
  if (!b.present) return { text: { en: "This Mac has no battery.", es: "Este Mac no tiene batería (no battery)." }, data: { present: false } };
  if (b.percent === null || b.percent === undefined) return { text: { en: "I can't read the battery level here.", es: "No puedo leer el nivel de batería aquí." }, data: { present: true } };
  var en = "The battery is at " + b.percent + "%" + (b.charging ? ", charging" : b.onPower ? ", on power" : "") + (b.minutesLeft ? ", about " + Math.floor(b.minutesLeft / 60) + " h " + (b.minutesLeft % 60) + " min left" : "") + ".";
  var es = "La batería está al " + b.percent + "%" + (b.charging ? ", cargando" : b.onPower ? ", conectada" : "") + (b.minutesLeft ? ", quedan unas " + Math.floor(b.minutesLeft / 60) + " h " + (b.minutesLeft % 60) + " min" : "") + ".";
  var worn = false;
  if (b.cycles !== undefined) { en += " " + b.cycles + " charge cycles" + (b.designCycles ? " of about " + b.designCycles + " it's rated for" : "") + "."; es += " " + b.cycles + " ciclos de carga" + (b.designCycles ? " de unos " + b.designCycles + " previstos" : "") + "."; }
  if (b.capacityPercent !== undefined) {
    worn = b.capacityPercent < 80;
    en += " It holds " + b.capacityPercent + "% of its original capacity" + (worn ? ", worn enough that Apple would recommend service." : ".");
    es += " Aguanta el " + b.capacityPercent + "% de su capacidad original" + (worn ? ", tan gastada que Apple recomendaría cambiarla." : ".");
  }
  if (input.tips !== false && !b.charging && b.percent <= 20) { en += " Low Power Mode and dimming the screen make it last longer."; es += " El modo de bajo consumo y bajar el brillo la hacen durar más."; }
  return { text: { en: en, es: es }, data: { present: true, percent: b.percent, cycles: b.cycles, capacityPercent: b.capacityPercent, worn: worn } };
}

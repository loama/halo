function run(input) {
  var b = duo.call("battery.info", {}), on = input.turn !== "off";
  if (b.lowPower === on) return { text: { en: "Low Power Mode is already " + (on ? "on" : "off") + ".", es: "El modo de bajo consumo ya está " + (on ? "activado" : "desactivado") + "." }, data: { ran: false, lowPower: b.lowPower } };
  var r = duo.call("shortcuts.run", { name: input.shortcut, input: on ? "on" : "off" });
  if (!r.ran) return { text: { en: "I didn't run \"" + input.shortcut + "\". iOS doesn't let apps switch Low Power Mode, so it's in Control Center or Settings > Battery.", es: "No ejecuté \"" + input.shortcut + "\". iOS no deja que las apps cambien el modo de bajo consumo: está en el Centro de control o en Ajustes > Batería." }, data: { ran: false } };
  return { text: { en: "I opened Shortcuts to run \"" + input.shortcut + "\" and turn Low Power Mode " + (on ? "on" : "off") + ". If you don't have that shortcut yet, make one in Shortcuts with the Set Low Power Mode action.", es: "Abrí Atajos para ejecutar \"" + input.shortcut + "\" y " + (on ? "activar" : "desactivar") + " el modo de bajo consumo. Si aún no tienes ese atajo, créalo en Atajos con la acción Ajustar modo de bajo consumo." }, data: { ran: true, turn: on ? "on" : "off" } };
}

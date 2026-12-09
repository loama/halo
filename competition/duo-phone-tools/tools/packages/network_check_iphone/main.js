function run(input) {
  var n = duo.call("net.status", {}), en = [], es = [];
  if (!n.connected) { en.push("Your iPhone is offline. Check Airplane Mode is off, then turn Wi-Fi off and on in Control Center."); es.push("Tu iPhone no tiene conexión. Comprueba que el modo avión esté desactivado y apaga y enciende el wifi en el Centro de control."); }
  else if (n.interface === "wifi") { en.push("You're on Wi-Fi."); es.push("Estás con wifi."); }
  else if (n.interface === "cellular") { en.push("You're on cellular data, which counts toward your plan."); es.push("Estás con datos móviles, que cuentan para tu tarifa."); }
  else { en.push("You're online through " + n.interface + "."); es.push("Tienes conexión por " + n.interface + "."); }
  if (n.lowDataMode) { en.push("Low Data Mode is on, so photos and updates wait; turn it off in Settings if things are slow."); es.push("El modo de datos reducidos está activado, así que fotos y actualizaciones esperan; desactívalo en Ajustes si va lento."); }
  else if (n.expensive && n.connected) { en.push("This connection is metered."); es.push("Esta conexión es de pago por uso."); }
  en.push("iOS doesn't tell apps the Wi-Fi's name; it's in Settings > Wi-Fi."); es.push("iOS no les dice a las apps el nombre del wifi; está en Ajustes > Wi-Fi.");
  return { text: { en: en.join(" "), es: es.join(" ") }, data: { connected: n.connected, interface: n.interface, lowDataMode: n.lowDataMode, expensive: n.expensive } };
}

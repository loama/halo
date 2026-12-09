function run(input) {
  var t = input.text;
  if (!t) { var s = duo.call("scan.text", {}); if (s.cancelled) return {text: {en: "Scan cancelled.", es: "Escaneo cancelado."}, data: {reminder: false}}; t = s.text; }
  var f = t.match(/\b([A-Z][A-Z0-9]|[A-Z0-9][A-Z])\s?(\d{2,4})\b/);
  if (!f) return {text: {en: "I couldn't find a flight number on it.", es: "No encuentro un número de vuelo."}, data: {reminder: false}};
  var flight = f[1] + " " + f[2];
  var route = t.match(/\b([A-Z]{3})\s*(?:→|->|-|–|to|a)\s*([A-Z]{3})\b/);
  var gate = (t.match(/\b(?:gate|puerta)\s*:?\s*([A-Z]?\d{1,3}[A-Z]?)\b/i) || [])[1] || "";
  var board = t.match(/\b(?:boarding|embarque)\s*:?\s*(\d{1,2})[:.](\d{2})/i);
  var en = "Flight " + flight + (route ? " " + route[1] + " to " + route[2] : "") + (gate ? ", gate " + gate : "");
  var es = "Vuelo " + flight + (route ? " de " + route[1] + " a " + route[2] : "") + (gate ? ", puerta " + gate : "");
  var reminder = false, boarding = "";
  if (board) {
    boarding = ("0" + board[1]).slice(-2) + ":" + board[2];
    var now = duo.call("time.now", {}), local = now.epoch + now.offset;
    var at = Math.floor(local / 86400) * 86400 - now.offset + (+board[1]) * 3600 + (+board[2]) * 60;
    if (at - 1200 < now.epoch) at += 86400;
    duo.call("notify.schedule", {title: "Boarding " + flight + " in 20 minutes", body: (gate ? "Gate " + gate + ". " : "") + "Boarding at " + boarding + ".", after: Math.round(at - 1200 - now.epoch), timeSensitive: true, id: "boarding"});
    reminder = true;
    en += ", boarding " + boarding + ". I'll remind you 20 minutes before."; es += ", embarque a las " + boarding + ". Te aviso 20 minutos antes.";
  } else { en += ". No boarding time on it, so no reminder."; es += ". No tiene hora de embarque, así que no pongo aviso."; }
  return {text: {en: en, es: es}, data: {flight: flight, gate: gate, boarding: boarding, reminder: reminder}};
}

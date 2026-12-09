var KINDS = ["printer", "scanner"], EN = {"printer": "Printers", "scanner": "Scanners"}, ES = {"printer": "Impresoras", "scanner": "Escáneres"};
function run(input) {
  var args = { seconds: Math.min(Math.max(input.seconds || 4, 1), 10) };
  if (KINDS) args.kinds = KINDS;
  var r = duo.call("lan.browse", args), groups = {}, order = [];
  for (var i = 0; i < r.services.length; i++) { var s = r.services[i]; if (!groups[s.kind]) { groups[s.kind] = []; order.push(s.kind); } if (groups[s.kind].indexOf(s.name) < 0) groups[s.kind].push(s.name); }
  if (!order.length) return { text: { en: "No printer or scanner announced itself on this Wi-Fi. Check it's on and on the same network.", es: "Ninguna impresora ni escáner se anunció en este wifi. Comprueba que esté encendida y en la misma red." }, data: { count: 0, kinds: [] } };
  var en = [], es = [], names = [];
  for (var j = 0; j < order.length; j++) { var g = order[j]; en.push(EN[g] + ": " + groups[g].join(", ")); es.push(ES[g] + ": " + groups[g].join(", ")); names = names.concat(groups[g]); }
  return { text: { en: "On this Wi-Fi: " + en.join("; ") + ". " + "To print, open what you want, tap Share, then Print, and pick it.", es: "En este wifi: " + es.join("; ") + ". " + "Para imprimir, abre lo que quieras, toca Compartir, luego Imprimir, y elígela." }, data: { count: names.length, kinds: order, names: names } };
}

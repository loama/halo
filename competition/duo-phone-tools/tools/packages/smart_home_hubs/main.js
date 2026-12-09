var KINDS = ["homekit", "matter", "hue"], EN = {"homekit": "HomeKit", "matter": "Matter", "hue": "Philips Hue"}, ES = {"homekit": "HomeKit", "matter": "Matter", "hue": "Philips Hue"};
function run(input) {
  var args = { seconds: Math.min(Math.max(input.seconds || 4, 1), 10) };
  if (KINDS) args.kinds = KINDS;
  var r = duo.call("lan.browse", args), groups = {}, order = [];
  for (var i = 0; i < r.services.length; i++) { var s = r.services[i]; if (!groups[s.kind]) { groups[s.kind] = []; order.push(s.kind); } if (groups[s.kind].indexOf(s.name) < 0) groups[s.kind].push(s.name); }
  if (!order.length) return { text: { en: "No smart home device or bridge announced itself here.", es: "Ningún dispositivo ni puente de casa inteligente se anunció aquí." }, data: { count: 0, kinds: [] } };
  var en = [], es = [], names = [];
  for (var j = 0; j < order.length; j++) { var g = order[j]; en.push(EN[g] + ": " + groups[g].join(", ")); es.push(ES[g] + ": " + groups[g].join(", ")); names = names.concat(groups[g]); }
  return { text: { en: "On this Wi-Fi: " + en.join("; ") + ". " + "Add them in the Home app.", es: "En este wifi: " + es.join("; ") + ". " + "Añádelos en la app Casa." }, data: { count: names.length, kinds: order, names: names } };
}

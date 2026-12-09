var KINDS = ["airplay", "chromecast", "sonos", "spotify"], EN = {"airplay": "AirPlay", "chromecast": "Chromecast", "sonos": "Sonos", "spotify": "Spotify Connect"}, ES = {"airplay": "AirPlay", "chromecast": "Chromecast", "sonos": "Sonos", "spotify": "Spotify Connect"};
function run(input) {
  var args = { seconds: Math.min(Math.max(input.seconds || 4, 1), 10) };
  if (KINDS) args.kinds = KINDS;
  var r = duo.call("lan.browse", args), groups = {}, order = [];
  for (var i = 0; i < r.services.length; i++) { var s = r.services[i]; if (!groups[s.kind]) { groups[s.kind] = []; order.push(s.kind); } if (groups[s.kind].indexOf(s.name) < 0) groups[s.kind].push(s.name); }
  if (!order.length) return { text: { en: "Nothing to play to on this Wi-Fi.", es: "No hay nada a lo que enviar en este wifi." }, data: { count: 0, kinds: [] } };
  var en = [], es = [], names = [];
  for (var j = 0; j < order.length; j++) { var g = order[j]; en.push(EN[g] + ": " + groups[g].join(", ")); es.push(ES[g] + ": " + groups[g].join(", ")); names = names.concat(groups[g]); }
  return { text: { en: "On this Wi-Fi: " + en.join("; ") + ". " + "AirPlay is in Control Center; Chromecast and Spotify Connect are in their apps.", es: "En este wifi: " + es.join("; ") + ". " + "AirPlay está en el Centro de control; Chromecast y Spotify Connect, en sus apps." }, data: { count: names.length, kinds: order, names: names } };
}

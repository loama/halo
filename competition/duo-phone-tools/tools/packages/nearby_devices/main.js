var KINDS = null, EN = {"printer": "Printers", "scanner": "Scanners", "airplay": "AirPlay", "chromecast": "Chromecast", "homekit": "HomeKit", "matter": "Matter", "smb": "File sharing (SMB)", "afp": "File sharing (AFP)", "ssh": "SSH", "http": "Web pages", "spotify": "Spotify Connect", "sonos": "Sonos", "hue": "Philips Hue", "apple": "Apple devices"}, ES = {"printer": "Impresoras", "scanner": "Escáneres", "airplay": "AirPlay", "chromecast": "Chromecast", "homekit": "HomeKit", "matter": "Matter", "smb": "Archivos compartidos (SMB)", "afp": "Archivos compartidos (AFP)", "ssh": "SSH", "http": "Páginas web", "spotify": "Spotify Connect", "sonos": "Sonos", "hue": "Philips Hue", "apple": "Dispositivos Apple"};
function run(input) {
  var args = { seconds: Math.min(Math.max(input.seconds || 4, 1), 10) };
  if (KINDS) args.kinds = KINDS;
  var r = duo.call("lan.browse", args), groups = {}, order = [];
  for (var i = 0; i < r.services.length; i++) { var s = r.services[i]; if (!groups[s.kind]) { groups[s.kind] = []; order.push(s.kind); } if (groups[s.kind].indexOf(s.name) < 0) groups[s.kind].push(s.name); }
  if (!order.length) return { text: { en: "I found nothing announcing itself on this Wi-Fi. I only see devices that announce themselves with Bonjour; iOS doesn't let apps scan addresses.", es: "No encontré nada que se anuncie en este wifi. Solo veo los dispositivos que se anuncian con Bonjour; iOS no deja que las apps escaneen direcciones." }, data: { count: 0, kinds: [] } };
  var en = [], es = [], names = [];
  for (var j = 0; j < order.length; j++) { var g = order[j]; en.push(EN[g] + ": " + groups[g].join(", ")); es.push(ES[g] + ": " + groups[g].join(", ")); names = names.concat(groups[g]); }
  return { text: { en: "On this Wi-Fi: " + en.join("; ") + ". " + "I only see devices that announce themselves with Bonjour; iOS doesn't let apps scan addresses.", es: "En este wifi: " + es.join("; ") + ". " + "Solo veo los dispositivos que se anuncian con Bonjour; iOS no deja que las apps escaneen direcciones." }, data: { count: names.length, kinds: order, names: names } };
}

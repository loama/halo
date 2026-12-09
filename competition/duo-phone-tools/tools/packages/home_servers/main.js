var KINDS = ["smb", "afp", "ssh", "http"], EN = {"smb": "File sharing (SMB)", "afp": "File sharing (AFP)", "ssh": "SSH", "http": "Web pages"}, ES = {"smb": "Archivos compartidos (SMB)", "afp": "Archivos compartidos (AFP)", "ssh": "SSH", "http": "Páginas web"};
function run(input) {
  var args = { seconds: Math.min(Math.max(input.seconds || 4, 1), 10) };
  if (KINDS) args.kinds = KINDS;
  var r = duo.call("lan.browse", args), groups = {}, order = [];
  for (var i = 0; i < r.services.length; i++) { var s = r.services[i]; if (!groups[s.kind]) { groups[s.kind] = []; order.push(s.kind); } if (groups[s.kind].indexOf(s.name) < 0) groups[s.kind].push(s.name); }
  if (!order.length) return { text: { en: "No file share, SSH server or web page announced itself here.", es: "Ninguna carpeta compartida, servidor SSH ni página web se anunció aquí." }, data: { count: 0, kinds: [] } };
  var en = [], es = [], names = [];
  for (var j = 0; j < order.length; j++) { var g = order[j]; en.push(EN[g] + ": " + groups[g].join(", ")); es.push(ES[g] + ": " + groups[g].join(", ")); names = names.concat(groups[g]); }
  return { text: { en: "On this Wi-Fi: " + en.join("; ") + ". " + "File shares open in Files > Connect to Server.", es: "En este wifi: " + es.join("; ") + ". " + "Las carpetas compartidas se abren en Archivos > Conectarse al servidor." }, data: { count: names.length, kinds: order, names: names } };
}

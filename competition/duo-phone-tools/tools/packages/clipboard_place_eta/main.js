function run(input) {
  var c = (duo.call("clipboard.read", {}) || "").trim(), lat, lon, name = "";
  var ll = c.match(/[?&](?:ll|daddr|q|destination)=(-?\d{1,2}\.\d+),\s*(-?\d{1,3}\.\d+)/) || c.match(/^(-?\d{1,2}\.\d+),\s*(-?\d{1,3}\.\d+)$/) || c.match(/@(-?\d{1,2}\.\d+),(-?\d{1,3}\.\d+)/);
  if (ll) { lat = +ll[1]; lon = +ll[2]; name = ll[1] + ", " + ll[2]; }
  else {
    var q = (c.match(/[?&](?:q|daddr|address|destination)=([^&]+)/) || [])[1];
    if (q) q = decodeURIComponent(q.replace(/\+/g, " "));
    else if (/\d/.test(c) && /[a-záéíóúñ]{3,}/i.test(c) && c.length < 150 && !/^https?:/.test(c)) q = c;
    if (!q) return {text: {en: "What you copied isn't a place or a Maps link.", es: "Lo que copiaste no es un lugar ni un enlace de Mapas."}, data: {found: false}};
    var hits = duo.call("location.search", {query: q, near: "here", limit: 1});
    if (!hits.length) return {text: {en: "I couldn't find " + q + " on the map.", es: "No encuentro " + q + " en el mapa."}, data: {found: false}};
    lat = hits[0].lat; lon = hits[0].lon; name = hits[0].name;
  }
  var t = input.transport === "walking" || input.transport === "transit" ? input.transport : "automobile";
  var e = duo.call("location.eta", {lat: lat, lon: lon, transport: t});
  var how = {automobile: ["by car", "en coche"], walking: ["walking", "andando"], transit: ["by transit", "en transporte público"]}[t];
  var km = Math.round(e.meters / 100) / 10;
  return {text: {en: name + " is " + e.minutes + " min " + how[0] + " (" + km + " km) from here.", es: name + " está a " + e.minutes + " min " + how[1] + " (" + km + " km) de aquí."}, data: {found: true, minutes: e.minutes, place: name}};
}

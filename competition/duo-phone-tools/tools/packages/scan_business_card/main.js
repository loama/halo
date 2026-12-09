var TITLE = /\b(head|manager|director|ceo|cto|cfo|coo|founder|engineer|designer|lead|partner|consultant|developer|sales|marketing|officer|president|jefe|jefa|gerente|responsable|ingenier|diseñador|directora|fundador|socio|socia|comercial)\b/i;
function parse(lines) {
  var c = {emails: [], phones: [], urls: [], rest: []};
  lines.forEach(function (raw) {
    var l = raw.trim(); if (!l) return;
    var e = l.match(/[\w.+-]+@[\w-]+\.[\w.-]+/); if (e) { c.emails.push(e[0]); return; }
    var p = l.match(/\+?\d[\d\s().-]{6,}\d/);
    if (p && p[0].replace(/\D/g, "").length >= 7) { c.phones.push(p[0].trim()); return; }
    var u = l.match(/(https?:\/\/)?(www\.)?[\w-]+\.(com|io|es|org|net|co|dev|app|ai|eu|uk|de|fr|mx)(\/\S*)?/i);
    if (u && !/\s/.test(l)) { c.urls.push(/^http/i.test(u[0]) ? u[0] : "https://" + u[0]); return; }
    c.rest.push(l);
  });
  var name = c.rest.filter(function (l) { return /^[A-ZÁÉÍÓÚÑ][\wáéíóúñü'.-]+( [A-ZÁÉÍÓÚÑ][\wáéíóúñü'.-]+){1,3}$/.test(l) && !TITLE.test(l); })[0] || "";
  var title = c.rest.filter(function (l) { return TITLE.test(l); })[0] || "";
  var company = c.rest.filter(function (l) { return l !== name && l !== title; })[0] || "";
  var parts = name.split(" ");
  return {given: parts[0] || "", family: parts.slice(1).join(" "), name: name, title: title, company: company,
          emails: c.emails.slice(0, 3), phones: c.phones.slice(0, 3), urls: c.urls.slice(0, 2)};
}
function run(input) {
  var lines;
  if (input.fromPhoto) {
    var picked = duo.call("photos.pick", {limit: 1});
    if (picked.cancelled || !picked.files.length) return {text: {en: "No photo picked, so nothing was added.", es: "No elegiste ninguna foto, así que no he añadido nada."}, data: {added: false}};
    lines = duo.call("image.text", {path: picked.files[0]}).text.split("\n");
  } else {
    var s = duo.call("scan.text", {});
    if (s.cancelled) return {text: {en: "Scan cancelled, nothing was added.", es: "Escaneo cancelado, no he añadido nada."}, data: {added: false}};
    lines = s.text.split("\n");
  }
  var c = parse(lines);
  if (!c.name && !c.company) return {text: {en: "I couldn't find a name on the card. Try again with the card flat and well lit.", es: "No encuentro un nombre en la tarjeta. Prueba otra vez con la tarjeta plana y bien iluminada."}, data: {added: false}};
  var r = duo.call("contacts.add", {givenName: c.given, familyName: c.family, organization: c.company, jobTitle: c.title, emails: c.emails, phones: c.phones, urls: c.urls});
  var who = c.name || c.company;
  var bits = [c.title, c.company, c.emails[0], c.phones[0]].filter(Boolean).join(", ");
  if (!r.added) return {text: {en: "Didn't add " + who + " to Contacts. I read: " + bits + ".", es: "No he añadido a " + who + " a Contactos. Leí: " + bits + "."}, data: {added: false, name: who, email: c.emails[0] || "", company: c.company}};
  return {text: {en: "Added " + who + " to Contacts (" + bits + ").", es: "He añadido a " + who + " a Contactos (" + bits + ")."}, data: {added: true, name: who, email: c.emails[0] || "", company: c.company}};
}

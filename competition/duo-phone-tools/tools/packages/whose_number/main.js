function run(input) {
  var n = input.number.trim();
  if (n.replace(/\D/g, "").length < 5) throw new Error(n + " doesn't look like a phone number");
  var hits = duo.call("contacts.lookup", {query: n, fields: ["phones", "organization"], limit: 3});
  if (!hits.length) return {text: {en: n + " isn't in your contacts.", es: n + " no está en tus contactos."}, data: {found: false}};
  var p = hits[0], org = p.organization ? " (" + p.organization + ")" : "";
  return {text: {en: n + " is " + p.name + org + ".", es: n + " es " + p.name + org + "."}, data: {found: true, name: p.name}};
}

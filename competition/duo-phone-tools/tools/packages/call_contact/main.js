function run(input) {
  var people = duo.call("contacts.lookup", {query: input.name, fields: ["phones"], limit: 5}).filter(function (p) { return p.phones && p.phones.length; });
  if (!people.length) return {text: {en: "I couldn't find " + input.name + " with a phone number in your contacts.", es: "No encuentro a " + input.name + " con teléfono en tus contactos."}, data: {called: false}};
  var p = people[0], number = p.phones[0].replace(/[^\d+]/g, "");
  var r = duo.call("open.url", {url: "tel:" + number});
  if (!r.opened) return {text: {en: "Didn't call " + p.name + ".", es: "No he llamado a " + p.name + "."}, data: {called: false, name: p.name}};
  return {text: {en: "Calling " + p.name + " at " + p.phones[0] + ".", es: "Llamando a " + p.name + " al " + p.phones[0] + "."}, data: {called: true, name: p.name}};
}

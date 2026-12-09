function run(input) {
  var people = duo.call("contacts.lookup", {query: input.name, fields: ["phones"], limit: 5}).filter(function (p) { return p.phones && p.phones.length; });
  if (!people.length) return {text: {en: "I couldn't find " + input.name + " with a phone number in your contacts.", es: "No encuentro a " + input.name + " con teléfono en tus contactos."}, data: {opened: false}};
  var p = people[0], number = p.phones[0].replace(/[^\d+]/g, "");
  var url = "sms:" + number + (input.message ? "&body=" + encodeURIComponent(input.message.slice(0, 900)) : "");
  var r = duo.call("open.url", {url: url});
  if (!r.opened) return {text: {en: "Didn't open a message to " + p.name + ".", es: "No he abierto un mensaje a " + p.name + "."}, data: {opened: false, name: p.name}};
  return {text: {en: "Messages is open with " + p.name + (input.message ? " and your text" : "") + ". Press send when it looks right.", es: "Mensajes está abierto con " + p.name + (input.message ? " y tu texto" : "") + ". Dale a enviar cuando esté bien."}, data: {opened: true, name: p.name}};
}

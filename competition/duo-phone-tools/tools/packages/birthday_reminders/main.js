function run(input) {
  var people = duo.call("contacts.lookup", {birthdaysWithinDays: input.days, fields: ["birthday"]});
  if (!people.length) return {text: {en: "No birthdays in the next " + input.days + " days.", es: "No hay cumpleaños en los próximos " + input.days + " días."}, data: {added: 0}};
  var now = duo.call("time.now", {}), today = new Date((now.epoch + now.offset) * 1000).toISOString().slice(0, 10);
  var items = [], names = [];
  people.slice(0, 30).forEach(function (p) {
    if (!p.birthday) return;
    var md = p.birthday.slice(-5), y = +today.slice(0, 4), day = y + "-" + md;
    if (day < today) day = (y + 1) + "-" + md;
    items.push({title: p.name + "'s birthday", due: day + "T09:00"});
    names.push(p.name + " (" + day + ")");
  });
  if (!items.length) return {text: {en: "No birthdays with a date.", es: "No hay cumpleaños con fecha."}, data: {added: 0}};
  var r = duo.call("reminders.add", {items: items});
  var list = names.join(", ");
  if (!r.added) return {text: {en: "Coming up: " + list + ". Didn't add reminders.", es: "Se acercan: " + list + ". No he añadido recordatorios."}, data: {added: 0}};
  return {text: {en: "Coming up: " + list + ". Added " + r.added + " reminders.", es: "Se acercan: " + list + ". He añadido " + r.added + " recordatorios."}, data: {added: r.added}};
}

function run(input) {
  var args = {title: input.title.slice(0, 200), start: input.start, minutes: Math.max(1, Math.min(1440, input.minutes))};
  if (input.location) args.location = input.location.slice(0, 200);
  var r = duo.call("calendar.add", args);
  if (!r.added) return {text: {en: "Didn't add " + args.title + ".", es: "No he añadido " + args.title + "."}, data: {added: 0}};
  return {text: {en: "Added " + args.title + " on " + input.start + " for " + args.minutes + " min to " + r.calendar + ".", es: "He añadido " + args.title + " el " + input.start + " durante " + args.minutes + " min a " + r.calendar + "."}, data: {added: 1, id: r.id}};
}

function run(input) {
  var args = {name: input.name};
  if (input.input) args.input = input.input;
  var r = duo.call("shortcuts.run", args);
  if (!r.ran) return {text: {en: "Didn't run " + input.name + ".", es: "No he ejecutado " + input.name + "."}, data: {ran: false}};
  return {text: {en: "Running your shortcut " + input.name + " in the Shortcuts app.", es: "Ejecutando tu atajo " + input.name + " en la app Atajos."}, data: {ran: true}};
}

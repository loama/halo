function run(input) {
  var on = input.on !== false, level = Math.min(Math.max(input.level || 1, 0.1), 1);
  var r = duo.call("device.torch", { on: on, level: level });
  var pct = Math.round(r.level * 100);
  return { text: on ? { en: "Flashlight on at " + pct + "%.", es: "Linterna encendida al " + pct + "%." } : { en: "Flashlight off.", es: "Linterna apagada." }, data: { on: r.on, level: r.level } };
}

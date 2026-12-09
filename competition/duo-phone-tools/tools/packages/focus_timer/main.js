function run(input) {
  var m = Math.min(Math.max(input.minutes || 25, 1), 180), b = Math.min(Math.max(input.breakMinutes || 5, 1), 60);
  var r = duo.call("notify.schedule", { title: "Focus done", body: "Take a " + b + " minute break.", after: m * 60, timeSensitive: true, id: "focus" });
  duo.call("device.haptic", { style: "success" });
  return { text: { en: "Focus for " + m + " minutes. I'll let you know when it's time for a " + b + " minute break.", es: "Concéntrate " + m + " minutos. Te aviso cuando toque un descanso de " + b + " minutos." }, data: { minutes: m, breakMinutes: b, scheduled: r.scheduled, at: r.at } };
}

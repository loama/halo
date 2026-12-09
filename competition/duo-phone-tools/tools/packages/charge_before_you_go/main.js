function run(input) {
  var hours = Math.min(Math.max(input.hours || 6, 1), 48), below = input.below || 40;
  var b = duo.call("battery.info", {});
  if (b.percent === null || b.charging || b.percent >= below) {
    return { text: { en: "The battery has enough (" + b.percent + "%" + (b.charging ? ", charging" : "") + "), no reminder needed.", es: "La batería tiene suficiente (" + b.percent + "%" + (b.charging ? ", cargando" : "") + "), no hace falta recordatorio." }, data: { scheduled: false, percent: b.percent } };
  }
  var now = duo.call("time.now", {});
  var ev = duo.call("calendar.events", { from: now.epoch, to: now.epoch + hours * 3600, includeAllDay: false, limit: 5 }).events;
  if (!ev.length) return { text: { en: "Nothing in your calendar in the next " + hours + " h, so no reminder.", es: "No tienes nada en el calendario en las próximas " + hours + " h, así que no hay recordatorio." }, data: { scheduled: false, percent: b.percent } };
  var e = ev[0], after = Math.max(60, Math.round(e.startEpoch - now.epoch - 2 * 3600));
  var r = duo.call("notify.schedule", { title: "Charge your iPhone", body: "It's at " + b.percent + "% and " + e.title + " is coming up.", after: after, timeSensitive: true, id: "charge_" + e.id });
  return { text: { en: "Your iPhone is at " + b.percent + "%. I'll remind you to charge it before " + e.title + ".", es: "Tu iPhone está al " + b.percent + "%. Te recordaré cargarlo antes de " + e.title + "." }, data: { scheduled: true, event: e.title, percent: b.percent, at: r.at } };
}

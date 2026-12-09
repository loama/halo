function run(input) {
  var text = input.text ? String(input.text) : null, fromClip = false;
  if (!text || !text.trim()) { text = duo.call("clipboard.read", {}) || ""; fromClip = true; }
  text = text.trim();
  if (!text) return { text: { en: "Nothing to read: give me text or copy some first.", es: "No hay nada que leer: dame un texto o copia alguno antes." }, data: { characters: 0 } };
  text = text.slice(0, 2000);
  var args = { text: text }; if (input.language) args.language = input.language;
  duo.call("speech.say", args);
  return { text: { en: "Read " + text.length + " characters aloud" + (fromClip ? " from the clipboard." : "."), es: "Leí " + text.length + " caracteres en voz alta" + (fromClip ? " del portapapeles." : ".") }, data: { characters: text.length, fromClipboard: fromClip } };
}

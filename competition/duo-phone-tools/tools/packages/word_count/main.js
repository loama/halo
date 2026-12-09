function dur(min, es) {
  var s = Math.round(min * 60);
  if (s < 60) return s + (es ? " s" : " s");
  var m = Math.floor(s / 60), r = s % 60;
  return m + " min" + (r ? " " + r + " s" : "");
}
function run(input) {
  var t = String(input.text);
  var words = (t.match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) || []).length;
  var sentences = t.split(/[.!?¡¿…]+/).filter(function (s) { return /[\p{L}\p{N}]/u.test(s); }).length;
  var paragraphs = t.split(/\n\s*\n/).filter(function (s) { return s.trim(); }).length;
  var chars = Array.from(t).length, noSpace = Array.from(t.replace(/\s/g, "")).length;
  var read = words / 238, speak = words / 150;
  return { text: { en: words + " words, " + chars + " characters (" + noSpace + " without spaces), " + sentences + " sentences, " + paragraphs + " paragraphs. Reading about " + dur(read) + ", saying it about " + dur(speak) + ".",
                   es: words + " palabras, " + chars + " caracteres (" + noSpace + " sin espacios), " + sentences + " frases, " + paragraphs + " párrafos. Leerlo lleva unos " + dur(read, true) + ", decirlo unos " + dur(speak, true) + "." },
           data: { words: words, characters: chars, charactersNoSpaces: noSpace, sentences: sentences, paragraphs: paragraphs, readingSeconds: Math.round(read * 60) } };
}

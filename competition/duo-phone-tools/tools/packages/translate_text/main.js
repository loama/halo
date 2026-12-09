// Translation by Duo's model; there is no offline fallback.
function run(input) {
  if (!duo.call("model.available", {})) throw new Error("Duo's model isn't available, so I can't translate right now");
  var out = duo.call("model.complete", {
    instruction: "Translate the text into " + input.to + ". Keep its tone, line breaks and formatting. Reply with only the translation.",
    text: input.text
  });
  return { text: { en: out, es: out }, data: { to: input.to, characters: input.text.length } };
}

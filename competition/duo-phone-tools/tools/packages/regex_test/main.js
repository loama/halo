function run(input) {
  var p = String(input.pattern), t = String(input.text), flags = String(input.flags || "").replace(/[^gimsuy]/g, "");
  if (p.length > 1000 || t.length > 200000) throw new Error("pattern or text too long");
  if (flags.indexOf("g") < 0) flags += "g";
  var re;
  try { re = new RegExp(p, flags); } catch (e) { throw new Error("invalid pattern: " + e.message); }
  var matches = [], m;
  while ((m = re.exec(t)) && matches.length < 200) {
    matches.push({ match: m[0], index: m.index, groups: m.slice(1) });
    if (m[0] === "") re.lastIndex++;
  }
  var lines = matches.slice(0, 20).map(function (x, i) { return (i + 1) + ". \"" + x.match + "\" at " + x.index + (x.groups.length ? " groups " + JSON.stringify(x.groups) : ""); });
  return { text: { en: matches.length + " matches.\n" + lines.join("\n"), es: matches.length + " coincidencias.\n" + lines.join("\n") },
           data: { count: matches.length, first: matches.length ? matches[0].match : null, matches: matches } };
}

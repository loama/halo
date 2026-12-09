var SMALL = ["a", "an", "the", "and", "but", "or", "for", "nor", "on", "at", "to", "by", "of", "in", "de", "la", "el", "y", "en", "del", "los", "las"];
function split(t) {
  return t.replace(/([a-z\d])([A-Z])/g, "$1 $2").replace(/([A-Z]+)([A-Z][a-z])/g, "$1 $2")
    .split(/[^\p{L}\p{N}]+/u).filter(Boolean);
}
function plain(s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, ""); }
function cap(w) { return w.charAt(0).toUpperCase() + w.slice(1).toLowerCase(); }
function run(input) {
  var t = String(input.text), w = split(t), r;
  switch (input.to) {
    case "upper": r = t.toUpperCase(); break;
    case "lower": r = t.toLowerCase(); break;
    case "sentence": r = t.toLowerCase().replace(/(^\s*|[.!?]\s+)(\p{L})/gu, function (m, a, b) { return a + b.toUpperCase(); }); break;
    case "title": var i = 0; r = t.toLowerCase().replace(/\p{L}[\p{L}'’]*/gu, function (x) { var first = i++ === 0; return !first && SMALL.indexOf(x) >= 0 ? x : cap(x); }); break;
    case "camel": r = w.map(function (x, i) { return i ? cap(x) : x.toLowerCase(); }).join(""); break;
    case "pascal": r = w.map(cap).join(""); break;
    case "snake": r = w.map(function (x) { return x.toLowerCase(); }).join("_"); break;
    case "kebab": r = w.map(function (x) { return x.toLowerCase(); }).join("-"); break;
    case "constant": r = w.map(function (x) { return x.toUpperCase(); }).join("_"); break;
    case "slug": r = split(plain(t)).map(function (x) { return x.toLowerCase(); }).join("-"); break;
    default: throw new Error("unknown case " + input.to);
  }
  return { text: { en: r, es: r }, data: { result: r } };
}

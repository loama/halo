var EN1 = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ");
var EN10 = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];
var ENB = [[1e12, "trillion"], [1e9, "billion"], [1e6, "million"], [1e3, "thousand"]];
function en(n) {
  if (n < 20) return EN1[n];
  if (n < 100) return EN10[Math.floor(n / 10)] + (n % 10 ? "-" + EN1[n % 10] : "");
  if (n < 1000) return EN1[Math.floor(n / 100)] + " hundred" + (n % 100 ? " " + en(n % 100) : "");
  for (var i = 0; i < ENB.length; i++) if (n >= ENB[i][0]) { var q = Math.floor(n / ENB[i][0]), r = n % ENB[i][0]; return en(q) + " " + ENB[i][1] + (r ? " " + en(r) : ""); }
}
var ES1 = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve".split(" ");
var ES10 = ["", "", "", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa"];
var ES100 = ["", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos", "seiscientos", "setecientos", "ochocientos", "novecientos"];
function es(n, apocope) {
  if (n < 30) { var w = ES1[n]; if (apocope) { if (n === 1) return "un"; if (n === 21) return "veintiún"; } return w; }
  if (n < 100) { var u = n % 10; return ES10[Math.floor(n / 10)] + (u ? " y " + (apocope && u === 1 ? "un" : ES1[u]) : ""); }
  if (n === 100) return "cien";
  if (n < 1000) return ES100[Math.floor(n / 100)] + (n % 100 ? " " + es(n % 100, apocope) : "");
  if (n < 1e6) { var th = Math.floor(n / 1000), r = n % 1000; return (th === 1 ? "mil" : es(th, true) + " mil") + (r ? " " + es(r, apocope) : ""); }
  if (n < 1e12) { var mi = Math.floor(n / 1e6), rr = n % 1e6; return (mi === 1 ? "un millón" : es(mi, true) + " millones") + (rr ? " " + es(rr, apocope) : ""); }
  var bi = Math.floor(n / 1e12), r2 = n % 1e12; return (bi === 1 ? "un billón" : es(bi, true) + " billones") + (r2 ? " " + es(r2, apocope) : "");
}
function run(input) {
  var lang = input.language || duo.language || "en", n = Number(input.number);
  if (!isFinite(n) || Math.abs(n) >= 1e15) throw new Error("numbers below a quadrillion only");
  var neg = n < 0; n = Math.abs(n);
  var whole = Math.floor(n), frac = String(n).split(".")[1] || "";
  var say = lang === "es" ? es : en, words = say(whole);
  if (frac) words += (lang === "es" ? " coma " : " point ") + frac.split("").map(function (d) { return say(+d); }).join(" ");
  if (neg) words = (lang === "es" ? "menos " : "minus ") + words;
  return { text: { en: words, es: words }, data: { result: words } };
}

function r(n) { return Math.round(n * 1e4) / 1e4; }
function run(input) {
  var a = Number(input.a), b = Number(input.b), res, en, es;
  if (input.mode === "of") {
    res = r(a * b / 100);
    en = a + "% of " + b + " is " + res + "."; es = "El " + a + "% de " + b + " es " + res + ".";
  } else if (input.mode === "change") {
    if (a === 0) throw new Error("can't work out a change from zero");
    res = r((b - a) / Math.abs(a) * 100);
    var up = res >= 0;
    en = "From " + a + " to " + b + " is " + (up ? "up " : "down ") + Math.abs(res) + "%.";
    es = "De " + a + " a " + b + " " + (up ? "sube un " : "baja un ") + Math.abs(res) + "%.";
  } else {
    if (b === 0) throw new Error("can't divide by zero");
    res = r(a / b * 100);
    en = a + " is " + res + "% of " + b + "."; es = a + " es el " + res + "% de " + b + ".";
  }
  return { text: { en: en, es: es }, data: { result: res } };
}

// Uniform integers in [0, n) from Duo's secure random bytes, by rejection (no modulo bias).
var __pool = [];
function byte() { if (!__pool.length) __pool = duo.call("random.bytes", { count: 256 }); return __pool.pop(); }
function uniform(n) {
  if (n <= 1) return 0;
  if (n <= 256) { var lim = 256 - (256 % n), b; do { b = byte(); } while (b >= lim); return b % n; }
  var lim32 = 4294967296 - (4294967296 % n), v;
  do { v = ((byte() * 16777216) + (byte() << 16) + (byte() << 8) + byte()) >>> 0; } while (v >= lim32);
  return v % n;
}

function run(input) {
  var mode = input.mode || "coin";
  if (mode === "coin") {
    var heads = uniform(2) === 0;
    return { text: { en: heads ? "Heads." : "Tails.", es: heads ? "Cara." : "Cruz." }, data: { mode: "coin", result: heads ? "heads" : "tails" } };
  }
  if (mode === "dice") {
    var m = /^(\d*)d(\d+)([+-]\d+)?$/i.exec(String(input.dice).replace(/\s/g, ""));
    if (!m) throw new Error("dice like 2d6 or d20+3");
    var n = Math.min(parseInt(m[1] || "1", 10), 100), sides = parseInt(m[2], 10), mod = parseInt(m[3] || "0", 10), rolls = [];
    if (sides < 2) throw new Error("a die needs 2 sides or more");
    for (var i = 0; i < n; i++) rolls.push(uniform(sides) + 1);
    var total = rolls.reduce(function (a, b) { return a + b; }, 0) + mod;
    var line = input.dice + ": " + rolls.join(" + ") + (mod ? (mod > 0 ? " + " : " - ") + Math.abs(mod) : "") + " = " + total;
    return { text: { en: line, es: line }, data: { mode: "dice", rolls: rolls, total: total, count: rolls.length } };
  }
  if (mode === "pick") {
    var items = String(input.items || "").split(/[\n,]/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!items.length) throw new Error("give items to pick from");
    var k = Math.min(Math.max(Math.floor(Number(input.count) || 1), 1), items.length), pool = items.slice(), picked = [];
    for (var j = 0; j < k; j++) picked.push(pool.splice(uniform(pool.length), 1)[0]);
    return { text: { en: "Picked: " + picked.join(", "), es: "Elegido: " + picked.join(", ") }, data: { mode: "pick", picked: picked, count: picked.length } };
  }
  var lo = Math.ceil(Number(input.min)), hi = Math.floor(Number(input.max));
  if (hi < lo) throw new Error("max must be at least min");
  var r = lo + uniform(hi - lo + 1);
  return { text: { en: "Number between " + lo + " and " + hi + ": " + r, es: "Número entre " + lo + " y " + hi + ": " + r }, data: { mode: "number", result: r } };
}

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
  var len = Math.floor(Number(input.length));
  if (!(len >= 8 && len <= 256)) throw new Error("length must be at least 8 and at most 256");
  var similar = input.avoid_similar !== false ? "Il1O0o" : "";
  function keep(s) { return s.split("").filter(function (c) { return similar.indexOf(c) < 0; }).join(""); }
  var sets = [keep("abcdefghijklmnopqrstuvwxyz")];
  if (input.uppercase !== false) sets.push(keep("ABCDEFGHIJKLMNOPQRSTUVWXYZ"));
  if (input.digits !== false) sets.push(keep("0123456789"));
  if (input.symbols !== false) sets.push("!@#$%^&*-_=+?");
  var alphabet = sets.join(""), pw;
  for (var tries = 0; tries < 50; tries++) {
    pw = "";
    for (var i = 0; i < len; i++) pw += alphabet[uniform(alphabet.length)];
    var all = sets.every(function (s) { return pw.split("").some(function (c) { return s.indexOf(c) >= 0; }); });
    if (all || len < sets.length) break;
  }
  var bits = Math.floor(len * Math.log(alphabet.length) / Math.LN2);
  return { text: { en: pw + "\n" + len + " characters from " + alphabet.length + " possible, about " + bits + " bits of entropy.",
                   es: pw + "\n" + len + " caracteres de " + alphabet.length + " posibles, unos " + bits + " bits de entropía." },
           data: { password: pw, length: len, alphabet: alphabet.length, entropy: bits } };
}

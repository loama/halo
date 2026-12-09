var A = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function utf8(s) {
  var out = [];
  for (var i = 0; i < s.length; i++) {
    var c = s.codePointAt(i); if (c > 0xffff) i++;
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xc0 | c >> 6, 0x80 | c & 63);
    else if (c < 0x10000) out.push(0xe0 | c >> 12, 0x80 | c >> 6 & 63, 0x80 | c & 63);
    else out.push(0xf0 | c >> 18, 0x80 | c >> 12 & 63, 0x80 | c >> 6 & 63, 0x80 | c & 63);
  }
  return out;
}
function fromUtf8(b) {
  var s = "", i = 0;
  while (i < b.length) {
    var c = b[i++], n = 0, cp;
    if (c < 0x80) cp = c; else if (c >> 5 === 6) { cp = c & 31; n = 1; } else if (c >> 4 === 14) { cp = c & 15; n = 2; } else if (c >> 3 === 30) { cp = c & 7; n = 3; } else throw new Error("not UTF-8 text");
    for (; n > 0; n--) { if ((b[i] & 0xc0) !== 0x80) throw new Error("not UTF-8 text"); cp = cp << 6 | b[i++] & 63; }
    s += String.fromCodePoint(cp);
  }
  return s;
}
function run(input) {
  var t = String(input.text), out;
  if (input.mode === "decode") {
    var clean = t.replace(/\s/g, "").replace(/-/g, "+").replace(/_/g, "/").replace(/=+$/, "");
    if (/[^A-Za-z0-9+/]/.test(clean) || clean.length % 4 === 1) throw new Error("not valid base64");
    var bytes = [], buf = 0, bits = 0;
    for (var i = 0; i < clean.length; i++) { buf = buf << 6 | A.indexOf(clean[i]); bits += 6; if (bits >= 8) { bits -= 8; bytes.push(buf >> bits & 255); } }
    out = fromUtf8(bytes);
  } else {
    var b = utf8(t); out = "";
    for (var j = 0; j < b.length; j += 3) {
      var n = b[j] << 16 | (b[j + 1] || 0) << 8 | (b[j + 2] || 0);
      out += A[n >> 18 & 63] + A[n >> 12 & 63] + (j + 1 < b.length ? A[n >> 6 & 63] : "=") + (j + 2 < b.length ? A[n & 63] : "=");
    }
    if (input.url_safe) out = out.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  return { text: { en: out, es: out }, data: { output: out } };
}

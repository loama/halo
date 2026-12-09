function parseColor(s) {
  s = String(s).trim().toLowerCase();
  var NAMED = { black: "#000000", white: "#ffffff", red: "#ff0000", green: "#008000", blue: "#0000ff", gray: "#808080", grey: "#808080", orange: "#ffa500", yellow: "#ffff00", purple: "#800080" };
  if (NAMED[s]) s = NAMED[s];
  var m = /^#?([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/.exec(s);
  if (m) {
    var h = m[1]; if (h.length === 3) h = h.split("").map(function (c) { return c + c; }).join("");
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  m = /^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/.exec(s);
  if (m) return [+m[1], +m[2], +m[3]].map(function (v) { return Math.min(255, v); });
  m = /^hsla?\(\s*([\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%/.exec(s);
  if (m) return hslToRgb(+m[1], +m[2] / 100, +m[3] / 100);
  m = /^hsv\(\s*([\d.]+)[\s,]+([\d.]+)%[\s,]+([\d.]+)%/.exec(s);
  if (m) { var H = +m[1], S = +m[2] / 100, V = +m[3] / 100, L = V * (1 - S / 2), SL = L === 0 || L === 1 ? 0 : (V - L) / Math.min(L, 1 - L); return hslToRgb(H, SL, L); }
  throw new Error("not a color I can read: " + s);
}
function hslToRgb(h, s, l) {
  var a = s * Math.min(l, 1 - l);
  function f(n) { var k = (n + h / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); }
  return [f(0), f(8), f(4)];
}
function rgbToHsl(c) {
  var r = c[0] / 255, g = c[1] / 255, b = c[2] / 255, max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min, h = 0, s = 0;
  if (d) {
    s = d / (1 - Math.abs(2 * l - 1));
    h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    h *= 60; if (h < 0) h += 360;
  }
  return [Math.round(h), Math.round(s * 100), Math.round(l * 100)];
}
function rgbToHsv(c) {
  var r = c[0] / 255, g = c[1] / 255, b = c[2] / 255, max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min, h = rgbToHsl(c)[0];
  return [h, Math.round(max ? d / max * 100 : 0), Math.round(max * 100)];
}
function hex(c) { return "#" + c.map(function (v) { return (v + 256).toString(16).slice(1); }).join("").toUpperCase(); }
function describe(c) {
  var hsl = rgbToHsl(c), hsv = rgbToHsv(c);
  return { hex: hex(c), rgb: c, rgbText: "rgb(" + c.join(", ") + ")", hsl: hsl, hslText: "hsl(" + hsl[0] + ", " + hsl[1] + "%, " + hsl[2] + "%)",
           hsv: hsv, hsvText: "hsv(" + hsv[0] + ", " + hsv[1] + "%, " + hsv[2] + "%)" };
}

function lum(c) {
  var v = c.map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
}
function run(input) {
  var f = parseColor(input.foreground), b = parseColor(input.background), a = lum(f), c = lum(b);
  var ratio = Math.round((Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05) * 100) / 100;
  var r = { ratio: ratio, aa: ratio >= 4.5, aaLarge: ratio >= 3, aaa: ratio >= 7, aaaLarge: ratio >= 4.5 };
  function yn(x, es) { return x ? (es ? "pasa" : "passes") : (es ? "no pasa" : "fails"); }
  return { text: { en: hex(f) + " on " + hex(b) + ": " + ratio + ":1. AA " + yn(r.aa) + " (large text " + yn(r.aaLarge) + "), AAA " + yn(r.aaa) + " (large text " + yn(r.aaaLarge) + ").",
                   es: hex(f) + " sobre " + hex(b) + ": " + ratio + ":1. AA " + yn(r.aa, 1) + " (texto grande " + yn(r.aaLarge, 1) + "), AAA " + yn(r.aaa, 1) + " (texto grande " + yn(r.aaaLarge, 1) + ")." },
           data: r };
}

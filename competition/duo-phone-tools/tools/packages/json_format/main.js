// A strict JSON reader that knows where it stopped, so an error says its line and column.
function locate(s) {
  var i = 0;
  function ws() { while (i < s.length && " \t\n\r".indexOf(s[i]) >= 0) i++; }
  function fail(what) { throw { at: i, what: what }; }
  function value() {
    ws();
    var c = s[i];
    if (c === "{") { i++; ws(); if (s[i] === "}") { i++; return; } for (;;) { ws(); if (s[i] !== '"') fail("expected a key in quotes"); str(); ws(); if (s[i] !== ":") fail("expected :"); i++; value(); ws(); if (s[i] === ",") { i++; continue; } if (s[i] === "}") { i++; return; } fail("expected , or }"); } }
    if (c === "[") { i++; ws(); if (s[i] === "]") { i++; return; } for (;;) { value(); ws(); if (s[i] === ",") { i++; continue; } if (s[i] === "]") { i++; return; } fail("expected , or ]"); } }
    if (c === '"') return str();
    var m = /^-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?/.exec(s.slice(i));
    if (m && m[0]) { i += m[0].length; return; }
    var lits = ["true", "false", "null"];
    for (var k = 0; k < 3; k++) if (s.substr(i, lits[k].length) === lits[k]) { i += lits[k].length; return; }
    fail(i >= s.length ? "unexpected end" : "unexpected " + JSON.stringify(c));
  }
  function str() { i++; while (i < s.length && s[i] !== '"') { if (s[i] === "\\") i++; else if (s.charCodeAt(i) < 32) fail("control character in a string"); i++; } if (s[i] !== '"') fail("unclosed string"); i++; }
  try { value(); ws(); if (i < s.length) fail("extra text after the JSON"); return null; }
  catch (e) { if (e.at === undefined) throw e; var before = s.slice(0, e.at).split("\n"); return { line: before.length, column: before[before.length - 1].length + 1, what: e.what }; }
}
function run(input) {
  var t = String(input.text), err = locate(t);
  if (err) {
    var en = "Invalid JSON at line " + err.line + ", column " + err.column + ": " + err.what + ".";
    var es = "JSON no válido en la línea " + err.line + ", columna " + err.column + ": " + err.what + ".";
    return { text: { en: en, es: es }, data: { valid: false, line: err.line, column: err.column } };
  }
  var v = JSON.parse(t), out;
  if (input.mode === "validate") return { text: { en: "Valid JSON.", es: "JSON válido." }, data: { valid: true } };
  out = input.mode === "minify" ? JSON.stringify(v) : JSON.stringify(v, null, Math.min(Math.max(Number(input.indent) || 2, 1), 8));
  return { text: { en: out, es: out }, data: { valid: true, output: out } };
}

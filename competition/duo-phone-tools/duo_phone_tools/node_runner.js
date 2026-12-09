// Runs the mock phone's program files the way macOS `jsc a.js b.js c.js d.js` does: one fresh global context with
// only the JS built-ins and `print`, each file its own script (so a "use strict" in one file does not reach the
// next), `var`s shared as globals. Usage: node node_runner.js <file>...
//
// Two V8-vs-JavaScriptCore differences a tool can show to the model are smoothed over so the output is byte for
// byte what jsc gave (parity/ has the proof):
//   - the text of a RegExp syntax error ("missing )" in JSC, "/(/: Unterminated group" in V8);
//   - the short time zone name GMT, which JSC (via ICU) writes "GMT+0".
// Known leftovers that no patch can fix are time zone rules (jsc's ICU is older: Africa/Casablanca, America/Havana,
// a few Canadian zones in summer) and regex features one engine lacks (jsc has `(?i:...)` modifiers, node 22 not).
"use strict";
const fs = require("fs");
const vm = require("vm");

const PATCH = `
(function () {
  var JSC = {
    "Unterminated group": "missing )", "Unmatched ')'": "unmatched parentheses", "Nothing to repeat": "nothing to repeat",
    "Unterminated character class": "missing terminating ] for character class",
    "Range out of order in character class": "range out of order in character class",
    "\\\\ at end of pattern": "\\\\ at end of pattern", "numbers out of order in {} quantifier": "numbers out of order in {} quantifier",
    "Invalid group": "unrecognized character after (?", "Invalid capture group name": "invalid group specifier name",
    "Duplicate capture group name": "duplicate group specifier name", "Invalid named capture referenced": "invalid \\\\k<> named backreference",
    "Invalid named reference": "invalid \\\\k<> named backreference", "Invalid Unicode escape": "invalid Unicode \\\\u escape",
    "Incomplete quantifier": "incomplete {} quantifier for Unicode pattern", "Invalid property name": "invalid property expression",
    "Invalid escape": "invalid escaped character for Unicode pattern", "Invalid character class": "invalid range in character class for Unicode pattern",
    "Invalid quantifier": "nothing to repeat"
  };
  function fix(e) {
    if (!(e instanceof SyntaxError)) return e;
    var m = /^Invalid regular expression: \\/([\\s\\S]*)\\/([a-z]*): ([\\s\\S]*)$/.exec(e.message);
    if (m) {
      var msg = m[3] === "Lone quantifier brackets" ? (/[\\]}]/.test(m[1]) ? "unmatched ] or } bracket for Unicode pattern" : "incomplete {} quantifier for Unicode pattern") : JSC[m[3]];
      if (msg) e.message = "Invalid regular expression: " + msg;
    } else if (/^Invalid flags supplied to RegExp constructor/.test(e.message)) {
      e.message = "Invalid flags supplied to RegExp constructor.";
    }
    return e;
  }
  var Native = RegExp;
  RegExp = new Proxy(Native, {
    construct: function (t, a, nt) { try { return Reflect.construct(t, a, nt); } catch (e) { throw fix(e); } },
    apply: function (t, th, a) { try { return Reflect.apply(t, th, a); } catch (e) { throw fix(e); } }
  });
  var parts = Intl.DateTimeFormat.prototype.formatToParts;
  Intl.DateTimeFormat.prototype.formatToParts = function () {
    var r = parts.apply(this, arguments);
    for (var i = 0; i < r.length; i++) if (r[i].type === "timeZoneName" && r[i].value === "GMT") r[i] = { type: "timeZoneName", value: "GMT+0" };
    return r;
  };
})();
`;

const ctx = vm.createContext({ print: function (s) { fs.writeSync(1, String(s) + "\n"); } });
vm.runInContext(PATCH, ctx, { filename: "node_runner-patch.js" });
for (const f of process.argv.slice(2)) {
  try {
    vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
  } catch (e) {
    // jsc prints an uncaught exception to stderr and exits 3.
    fs.writeSync(2, "Exception: " + String(e) + "\n");
    process.exit(3);
  }
}

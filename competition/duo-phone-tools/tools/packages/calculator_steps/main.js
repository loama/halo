// A small recursive descent parser (no eval): builds a tree, then evaluates it, writing each operation as a step.
function tokenize(s) {
  s = s.replace(/×/g, "*").replace(/÷/g, "/").replace(/−/g, "-").replace(/π/g, "pi").replace(/\*\*/g, "^");
  var out = [], i = 0;
  while (i < s.length) {
    var ch = s[i];
    if (/\s/.test(ch)) { i++; continue; }
    var num = /^(\d+\.?\d*|\.\d+)(e[+-]?\d+)?/i.exec(s.slice(i));
    if (num) { out.push({ t: "num", v: parseFloat(num[0]) }); i += num[0].length; continue; }
    var id = /^[a-z]+/i.exec(s.slice(i));
    if (id) { out.push({ t: "id", v: id[0].toLowerCase() }); i += id[0].length; continue; }
    if ("+-*/^%()".indexOf(ch) >= 0) { out.push({ t: ch }); i++; continue; }
    throw new Error("unexpected '" + ch + "'");
  }
  return out;
}
var FUNCS = { sqrt: Math.sqrt, abs: Math.abs, ln: Math.log, log: function (x) { return Math.log(x) / Math.LN10; }, exp: Math.exp,
  round: Math.round, floor: Math.floor, ceil: Math.ceil, sin: 1, cos: 1, tan: 1 };
function parse(tokens) {
  var p = 0;
  function peek() { return tokens[p]; }
  function eat(t) { if (!tokens[p] || tokens[p].t !== t) throw new Error("expected " + (t === ")" ? "a closing parenthesis" : t)); return tokens[p++]; }
  function startsOperand(tk) { return tk && (tk.t === "num" || tk.t === "id" || tk.t === "("); }
  function add() {
    var left = mul();
    while (peek() && (peek().t === "+" || peek().t === "-")) {
      var op = tokens[p++].t, right = mul();
      left = right.k === "pct" ? { k: "addpct", op: op, l: left, r: right.e } : { k: "bin", op: op, l: left, r: right };
    }
    return left;
  }
  function mul() {
    var left = unary();
    for (;;) {
      var tk = peek();
      if (tk && (tk.t === "*" || tk.t === "/" || (tk.t === "%" && startsOperand(tokens[p + 1])))) {
        p++; left = { k: "bin", op: tk.t, l: left, r: unary() };
      } else if (tk && (tk.t === "(" || tk.t === "id") && left.k !== "pct") {
        left = { k: "bin", op: "*", l: left, r: unary() };
      } else return left;
    }
  }
  function unary() {
    if (peek() && peek().t === "-") { p++; return { k: "neg", e: unary() }; }
    if (peek() && peek().t === "+") { p++; return unary(); }
    return power();
  }
  function power() {
    var base = postfix();
    if (peek() && peek().t === "^") { p++; return { k: "bin", op: "^", l: base, r: unary() }; }
    return base;
  }
  function postfix() {
    var e = atom();
    if (peek() && peek().t === "%" && !startsOperand(tokens[p + 1])) { p++; return { k: "pct", e: e }; }
    return e;
  }
  function atom() {
    var tk = tokens[p++];
    if (!tk) throw new Error("the expression ends too soon");
    if (tk.t === "num") return { k: "num", v: tk.v };
    if (tk.t === "(") { var e = add(); eat(")"); return e; }
    if (tk.t === "id") {
      if (tk.v === "pi") return { k: "num", v: Math.PI, name: "π" };
      if (tk.v === "e") return { k: "num", v: Math.E, name: "e" };
      if (FUNCS[tk.v]) {
        var arg;
        if (peek() && peek().t === "(") { p++; arg = add(); eat(")"); } else arg = power();
        return { k: "fn", f: tk.v, e: arg };
      }
      throw new Error("unknown name " + tk.v);
    }
    throw new Error("unexpected " + tk.t);
  }
  var tree = add();
  if (p < tokens.length) throw new Error(tokens[p].t === ")" ? "a closing parenthesis has no opening one" : "unexpected " + (tokens[p].v || tokens[p].t));
  return tree;
}
function fmt(n) { if (!isFinite(n)) return String(n); var r = Math.round(n * 1e10) / 1e10; return String(r); }
function run(input) {
  var deg = input.angles === "deg", steps = [];
  function ev(n) {
    switch (n.k) {
      case "num": return n.v;
      case "neg": var v = ev(n.e); return -v;
      case "pct": var pv = ev(n.e); steps.push(fmt(pv) + "% = " + fmt(pv / 100)); return pv / 100;
      case "addpct":
        var a = ev(n.l), b = ev(n.r), part = a * b / 100;
        steps.push(fmt(b) + "% of " + fmt(a) + " = " + fmt(part));
        var s = n.op === "+" ? a + part : a - part;
        steps.push(fmt(a) + " " + n.op + " " + fmt(part) + " = " + fmt(s)); return s;
      case "fn":
        var x = ev(n.e), r;
        if (n.f === "sin" || n.f === "cos" || n.f === "tan") { r = Math[n.f](deg ? x * Math.PI / 180 : x); }
        else r = FUNCS[n.f](x);
        if (n.f === "sqrt" && x < 0) throw new Error("square root of a negative number");
        steps.push(n.f + "(" + fmt(x) + (deg && /sin|cos|tan/.test(n.f) ? "°" : "") + ") = " + fmt(r)); return Math.round(r * 1e12) / 1e12;
      case "bin":
        var l = ev(n.l), rr = ev(n.r), out;
        if (n.op === "+") out = l + rr; else if (n.op === "-") out = l - rr; else if (n.op === "*") out = l * rr;
        else if (n.op === "/") { if (rr === 0) throw new Error("division by zero"); out = l / rr; }
        else if (n.op === "%") out = l % rr; else out = Math.pow(l, rr);
        steps.push(fmt(l) + " " + n.op + " " + fmt(rr) + " = " + fmt(out)); return out;
    }
  }
  var result = ev(parse(tokenize(String(input.expression))));
  result = Math.round(result * 1e10) / 1e10;
  var lines = steps.map(function (s, i) { return (i + 1) + ". " + s; }).join("\n");
  return { text: { en: input.expression + " = " + fmt(result) + (steps.length ? "\nSteps:\n" + lines : ""),
                   es: input.expression + " = " + fmt(result) + (steps.length ? "\nPasos:\n" + lines : "") },
           data: { result: result, steps: steps.length } };
}

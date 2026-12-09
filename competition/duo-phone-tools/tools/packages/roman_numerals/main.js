var V = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
function toRoman(n) { var s = ""; V.forEach(function (p) { while (n >= p[0]) { s += p[1]; n -= p[0]; } }); return s; }
function run(input) {
  var v = String(input.value).trim(), result;
  if (/^\d+$/.test(v)) {
    var n = parseInt(v, 10);
    if (n < 1 || n > 3999) throw new Error("Roman numerals go from 1 to 3999");
    result = toRoman(n);
  } else {
    var s = v.toUpperCase(), i = 0, total = 0;
    if (!/^[MDCLXVI]+$/.test(s)) throw new Error("not a Roman numeral");
    V.forEach(function (p) { while (s.substr(i, p[1].length) === p[1]) { total += p[0]; i += p[1].length; } });
    if (i !== s.length || toRoman(total) !== s) throw new Error("not a well formed Roman numeral");
    result = total;
  }
  var line = v + " = " + result;
  return { text: { en: line, es: line }, data: { result: result } };
}

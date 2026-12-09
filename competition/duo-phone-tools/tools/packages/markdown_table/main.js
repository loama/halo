function parse(text) {
  var first = text.split("\n")[0], d = first.indexOf("\t") >= 0 ? "\t" : (first.split(";").length > first.split(",").length ? ";" : ",");
  var rows = [], row = [], cell = "", q = false;
  for (var i = 0; i < text.length; i++) {
    var c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
    else if (c === '"' && cell === "") q = true;
    else if (c === d) { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += c;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  return rows.filter(function (r) { return r.some(function (x) { return x.trim() !== ""; }); });
}
function run(input) {
  var rows = parse(String(input.text));
  if (!rows.length) throw new Error("no rows");
  var cols = Math.max.apply(null, rows.map(function (r) { return r.length; }));
  function line(r) { var cells = []; for (var i = 0; i < cols; i++) cells.push(String(r[i] || "").trim().replace(/\|/g, "\\|").replace(/\n/g, " ")); return "| " + cells.join(" | ") + " |"; }
  var head = input.header === false ? Array.apply(null, Array(cols)).map(function (_, i) { return "Column " + (i + 1); }) : rows.shift();
  var sep = "| " + Array.apply(null, Array(cols)).map(function () { return "---"; }).join(" | ") + " |";
  var out = [line(head), sep].concat(rows.map(line)).join("\n");
  return { text: { en: out, es: out }, data: { rows: rows.length, columns: cols, output: out } };
}

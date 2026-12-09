function run(input) {
  var count = Math.min(Math.max(Math.floor(Number(input.count) || 1), 1), 50), out = [];
  var bytes = duo.call("random.bytes", { count: 16 * count });
  for (var i = 0; i < count; i++) {
    var b = bytes.slice(i * 16, i * 16 + 16);
    b[6] = (b[6] & 0x0f) | 0x40; b[8] = (b[8] & 0x3f) | 0x80;
    var h = b.map(function (x) { return (x + 256).toString(16).slice(1); }).join("");
    var u = h.slice(0, 8) + "-" + h.slice(8, 12) + "-" + h.slice(12, 16) + "-" + h.slice(16, 20) + "-" + h.slice(20);
    out.push(input.uppercase ? u.toUpperCase() : u);
  }
  var valid = out.every(function (u) { return /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(u); });
  return { text: { en: out.join("\n"), es: out.join("\n") }, data: { uuids: out, count: out.length, valid: valid } };
}

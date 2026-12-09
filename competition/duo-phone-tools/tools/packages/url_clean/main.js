var DROP = /^(utm_[a-z_]+|fbclid|gclid|gclsrc|dclid|msclkid|mc_eid|mc_cid|igshid|yclid|twclid|ttclid|_hsenc|_hsmi|__hssc|__hstc|__hsfp|hsctatracking|mkt_tok|oly_anon_id|oly_enc_id|vero_id|wickedid|ref_src|ref_url|s_cid|spm|si)$/i;
function clean(u) {
  var hash = "", q = "", base = u, removed = 0;
  var h = base.indexOf("#"); if (h >= 0) { hash = base.slice(h); base = base.slice(0, h); }
  var k = base.indexOf("?"); if (k >= 0) { q = base.slice(k + 1); base = base.slice(0, k); }
  var keep = q ? q.split("&").filter(function (p) { var name = decodeURIComponent(p.split("=")[0] || ""); if (p && DROP.test(name)) { removed++; return false; } return !!p; }) : [];
  return { url: base + (keep.length ? "?" + keep.join("&") : "") + hash, removed: removed };
}
function run(input) {
  var text = String(input.url), removed = 0, count = 0;
  var out = text.replace(/https?:\/\/[^\s<>"']+/g, function (u) { var c = clean(u); removed += c.removed; count++; return c.url; });
  if (!count) throw new Error("no link found");
  return { text: { en: out + "\nRemoved " + removed + " tracking tags.", es: out + "\nQuité " + removed + " etiquetas de rastreo." },
           data: { output: out, removed: removed, links: count } };
}

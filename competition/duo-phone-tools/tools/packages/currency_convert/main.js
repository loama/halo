var NAMES = { dollar: "USD", dollars: "USD", "dólar": "USD", "dólares": "USD", dolares: "USD", euro: "EUR", euros: "EUR",
  pound: "GBP", pounds: "GBP", libras: "GBP", yen: "JPY", yenes: "JPY", peso: "MXN", pesos: "MXN", "peso mexicano": "MXN",
  real: "BRL", reales: "BRL", "canadian dollars": "CAD", franc: "CHF", francs: "CHF", francos: "CHF", yuan: "CNY", rupees: "INR", rupias: "INR",
  "$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY" };
var CODES = "AUD BGN BRL CAD CHF CNY CZK DKK EUR GBP HKD HUF IDR ILS INR ISK JPY KRW MXN MYR NOK NZD PHP PLN RON SEK SGD THB TRY USD ZAR".split(" ");
function code(s) {
  var k = String(s).trim().toLowerCase();
  var c = NAMES[k] || k.toUpperCase();
  if (CODES.indexOf(c) < 0) throw new Error("unknown currency " + s + " (ECB rates cover " + CODES.join(", ") + ")");
  return c;
}
function run(input) {
  var amount = Number(input.amount), from = code(input.from);
  var to = String(input.to).split(",").map(function (s) { return code(s); }).filter(function (c) { return c !== from; });
  if (!to.length) throw new Error("pick a currency other than " + from);
  var r = duo.call("net.fetch", { url: "https://api.frankfurter.app/latest?from=" + from + "&to=" + to.join(",") });
  var rates = r.json && r.json.rates;
  if (r.status !== 200 || !rates) throw new Error("the rates service didn't answer");
  var results = to.map(function (c) {
    if (rates[c] === undefined) throw new Error("no rate for currency " + c);
    return { currency: c, rate: rates[c], amount: Math.round(amount * rates[c] * 100) / 100 };
  });
  var lines = results.map(function (x) { return amount + " " + from + " = " + x.amount.toFixed(2) + " " + x.currency + " (1 " + from + " = " + x.rate + ")"; });
  var date = r.json.date || "";
  return { text: { en: lines.join("\n") + "\nECB rates of " + date + ".", es: lines.join("\n") + "\nTasas del BCE del " + date + "." },
           data: { result: results[0].amount, count: results.length, results: results, date: date } };
}

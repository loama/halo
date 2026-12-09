// Exact unit conversion: each unit is a factor to its dimension's base unit (temperatures are affine).
var U = {
  length: { m: 1, km: 1000, cm: 0.01, mm: 0.001, um: 1e-6, nm: 1e-9, mi: 1609.344, yd: 0.9144, ft: 0.3048, "in": 0.0254, nmi: 1852, ly: 9.4607304725808e15, au: 149597870700 },
  mass: { kg: 1, g: 0.001, mg: 1e-6, t: 1000, lb: 0.45359237, oz: 0.028349523125, st: 6.35029318, ton: 907.18474 },
  volume: { l: 1, ml: 0.001, cl: 0.01, dl: 0.1, m3: 1000, cm3: 0.001, gal: 3.785411784, qt: 0.946352946, pt: 0.473176473, cup: 0.2365882365, floz: 0.0295735295625, tbsp: 0.01478676478125, tsp: 0.00492892159375, impgal: 4.54609 },
  speed: { "m/s": 1, "km/h": 1 / 3.6, mph: 0.44704, kn: 0.514444444444, "ft/s": 0.3048 },
  area: { m2: 1, km2: 1e6, cm2: 1e-4, ha: 1e4, acre: 4046.8564224, ft2: 0.09290304, in2: 0.00064516, mi2: 2589988.110336 },
  data: { b: 1, kb: 1e3, mb: 1e6, gb: 1e9, tb: 1e12, pb: 1e15, kib: 1024, mib: 1048576, gib: 1073741824, tib: 1099511627776, bit: 0.125, mbit: 125000, gbit: 125000000 },
  time: { s: 1, ms: 0.001, min: 60, h: 3600, day: 86400, week: 604800, year: 31557600 },
  energy: { j: 1, kj: 1000, cal: 4.184, kcal: 4184, wh: 3600, kwh: 3.6e6, btu: 1055.05585262 },
  pressure: { pa: 1, kpa: 1000, bar: 1e5, atm: 101325, psi: 6894.757293168, mmhg: 133.322387415 }
};
var ALIASES = {
  meter: "m", meters: "m", metre: "m", metro: "m", metros: "m", kilometer: "km", kilometers: "km", "kilómetros": "km", kilometros: "km",
  centimeter: "cm", centimeters: "cm", "centímetros": "cm", millimeter: "mm", mile: "mi", miles: "mi", millas: "mi", milla: "mi",
  yard: "yd", yards: "yd", foot: "ft", feet: "ft", pies: "ft", pie: "ft", inch: "in", inches: "in", pulgadas: "in", pulgada: "in", '"': "in",
  kilogram: "kg", kilograms: "kg", kilo: "kg", kilos: "kg", gram: "g", grams: "g", gramos: "g", pound: "lb", pounds: "lb", lbs: "lb", libras: "lb", libra: "lb",
  ounce: "oz", ounces: "oz", onzas: "oz", tonne: "t", tonnes: "t", liter: "l", liters: "l", litre: "l", litros: "l", litro: "l",
  milliliter: "ml", milliliters: "ml", gallon: "gal", gallons: "gal", galones: "gal", cups: "cup", taza: "cup", tazas: "cup",
  kph: "km/h", kmh: "km/h", "km/hr": "km/h", knots: "kn", "nudos": "kn",
  byte: "b", bytes: "b", kilobytes: "kb", megabytes: "mb", gigabytes: "gb", terabytes: "tb",
  second: "s", seconds: "s", sec: "s", segundos: "s", minute: "min", minutes: "min", minutos: "min", hour: "h", hours: "h", hr: "h", horas: "h",
  days: "day", "día": "day", dias: "day", "días": "day", weeks: "week", semanas: "week", years: "year", "años": "year",
  calories: "kcal", "calorías": "kcal", joules: "j", "°c": "c", celsius: "c", "°f": "f", fahrenheit: "f", kelvin: "k", "°k": "k",
  "sq m": "m2", "m²": "m2", "km²": "km2", "ft²": "ft2", "sq ft": "ft2", hectares: "ha", "hectáreas": "ha", acres: "acre"
};
var TEMPS = { c: [1, 0], f: [5 / 9, -32], k: [1, -273.15] };

function norm(u) {
  var k = String(u).trim().toLowerCase();
  return ALIASES[k] || k;
}
function find(u) {
  for (var dim in U) { if (Object.prototype.hasOwnProperty.call(U[dim], u)) return dim; }
  return TEMPS[u] ? "temperature" : null;
}
function toCelsius(v, u) { return u === "c" ? v : u === "f" ? (v - 32) * 5 / 9 : v - 273.15; }
function fromCelsius(v, u) { return u === "c" ? v : u === "f" ? v * 9 / 5 + 32 : v + 273.15; }
function fmt(n) { return Number.isInteger(n) ? String(n) : String(Math.round(n * 1e4) / 1e4); }

function run(input) {
  var from = norm(input.from), to = norm(input.to), v = Number(input.value);
  var a = find(from), b = find(to);
  if (!a || !b) throw new Error("unknown unit " + (!a ? input.from : input.to));
  if (a !== b) throw new Error("can't convert " + a + " to " + b);
  var result = a === "temperature" ? fromCelsius(toCelsius(v, from), to) : v * U[a][from] / U[a][to];
  result = Math.round(result * 1e10) / 1e10;
  var line = fmt(v) + " " + input.from + " = " + fmt(result) + " " + input.to;
  return { text: { en: line, es: line }, data: { result: result, dimension: a } };
}

function run(input) {
  var v = duo.call("volume.info", {}), gb = v.free / 1e9, min = input.minimumGB || 10, low = gb < min;
  var en = "Your iPhone has " + v.freeText + " free of " + v.totalText + " (" + v.percentFree + "%).";
  var es = "Tu iPhone tiene " + v.freeText + " libres de " + v.totalText + " (" + v.percentFree + "%).";
  if (low) { en += " That's running low: updates need about 6 GB."; es += " Se está quedando corto: las actualizaciones necesitan unos 6 GB."; }
  en += " Settings > General > iPhone Storage lists the biggest apps; Offload Unused Apps and Optimize iPhone Storage in Photos free the most without losing anything.";
  es += " En Ajustes > General > Almacenamiento del iPhone verás las apps que más ocupan; Desinstalar apps no usadas y Optimizar almacenamiento en Fotos liberan más sin perder nada.";
  return { text: { en: en, es: es }, data: { freeGB: Math.round(gb * 10) / 10, percentFree: v.percentFree, low: low } };
}

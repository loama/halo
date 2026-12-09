function run(input) {
  var args = {};
  if (input.text) args.text = input.text;
  if (input.url) args.url = input.url;
  var r = duo.call("share.sheet", args);
  if (!r.shared) return {text: {en: "Didn't share it.", es: "No lo he compartido."}, data: {shared: false}};
  return {text: {en: "Shared it.", es: "Lo he compartido."}, data: {shared: true}};
}

function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var p=duo.call("location.place",{});
  var line=[p.street||p.name,[p.postalCode,p.locality].filter(function(x){return x}).join(" "),p.country].filter(function(x){return x}).join(", ");
  duo.call("clipboard.write",{text:line});}catch(e){return denied(e)}
 return {text:{en:"Copied: "+line,es:"Copiado: "+line},data:{address:line}};
}

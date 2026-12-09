function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{
  var p=duo.call("location.search",{query:input.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:"I couldn't find "+input.place+".",es:"No he encontrado "+input.place+"."},data:{shared:false}};
  var eta=duo.call("location.eta",{lat:p.lat,lon:p.lon,transport:input.transport});
  var msg="I'll be at "+p.name+" around "+hm(eta.arrivalEpoch)+" ("+eta.minutes+" min).";
  var r=duo.call("share.sheet",{text:msg});
 }catch(e){return denied(e)}
 if(!r.shared)return {text:{en:"Okay, I didn't share it.",es:"Vale, no lo he compartido."},data:{shared:false}};
 return {text:{en:"Shared: "+msg,es:"Compartido: llegaré a "+p.name+" sobre las "+hm(eta.arrivalEpoch)+" ("+eta.minutes+" min)."},data:{shared:true,minutes:eta.minutes}};
}

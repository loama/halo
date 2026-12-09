function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var p=duo.call("location.search",{query:input.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:"I couldn't find "+input.place+".",es:"No he encontrado "+input.place+"."},data:{found:false}};
  var e=duo.call("location.eta",{lat:p.lat,lon:p.lon,transport:"walking"});}catch(x){return denied(x)}
 return {text:{en:p.name+" is "+e.minutes+" min on foot ("+km(e.meters)+"), arriving around "+hm(e.arrivalEpoch)+".",es:p.name+" está a "+e.minutes+" min andando ("+km(e.meters)+"), llegarías sobre las "+hm(e.arrivalEpoch)+"."},data:{found:true,minutes:e.minutes}};
}

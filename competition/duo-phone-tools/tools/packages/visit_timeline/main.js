function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var r=duo.call("location.visits",{hours:Math.min(Math.max(input.hours,1),168),limit:30});}catch(e){return denied(e)}
 if(!r.visits.length)return {text:{en:"No places noted in the last "+input.hours+" hours."+(r.tracking?"":" Turn on place tracking and I'll keep a timeline on this iPhone."),
  es:"No hay lugares anotados en las últimas "+input.hours+" horas."+(r.tracking?"":" Activa el seguimiento de lugares y guardaré una cronología en este iPhone.")},data:{count:0,tracking:r.tracking}};
 var en=[],es=[];
 for(var i=r.visits.length-1;i>=0;i--){var v=r.visits[i],n=v.place||(v.lat+", "+v.lon),d=v.minutes>=60?Math.floor(v.minutes/60)+" h "+(v.minutes%60)+" min":v.minutes+" min";
  en.push(hm(v.arrivalEpoch)+" "+n+" ("+(v.departure?d:"since then")+")");es.push(hm(v.arrivalEpoch)+" "+n+" ("+(v.departure?d:"desde entonces")+")");}
 return {text:{en:"Your places: "+en.join("; ")+"."+(r.tracking?"":" Place tracking is off now."),es:"Tus lugares: "+es.join("; ")+"."+(r.tracking?"":" El seguimiento de lugares está desactivado.")},data:{count:r.visits.length,tracking:r.tracking}};
}

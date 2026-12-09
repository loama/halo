function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{
  if(input.remove){var r=duo.call("geofence.remove",{id:input.remove});
   if(!r.found)return {text:{en:"I couldn't find that place reminder.",es:"No encuentro ese recordatorio de lugar."},data:{removed:false}};
   if(!r.removed)return {text:{en:"Okay, I left it.",es:"Vale, lo dejo."},data:{removed:false}};
   return {text:{en:"Removed it.",es:"Quitado."},data:{removed:true}};}
  var l=duo.call("geofence.list",{});
 }catch(e){return denied(e)}
 if(!l.length)return {text:{en:"You have no place reminders.",es:"No tienes recordatorios de lugar."},data:{count:0}};
 var en=l.map(function(f){return "\""+f.title+"\" when you "+(f.onExit?"leave":"arrive")+" ("+f.id+")"}),es=l.map(function(f){return "\""+f.title+"\" al "+(f.onExit?"salir":"llegar")+" ("+f.id+")"});
 return {text:{en:"Place reminders: "+en.join("; ")+".",es:"Recordatorios de lugar: "+es.join("; ")+"."},data:{count:l.length}};
}

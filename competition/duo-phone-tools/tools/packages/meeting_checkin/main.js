function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 var now=Math.floor(Date.now()/1000),ev=null;
 try{
  var list=duo.call("calendar.events",{from:now,to:now+Math.min(Math.max(input.hours,1),72)*3600,includeAllDay:false,limit:50}).events;
  for(var i=0;i<list.length&&!ev;i++){var loc=(list[i].location||"").replace(/https?:\/\/\S+/g,"").trim();if(loc&&list[i].startEpoch>now){ev=list[i];ev.place=loc;}}
  if(!ev)return {text:{en:"No meetings with a place in the next "+input.hours+" hours.",es:"No tienes reuniones con lugar en las próximas "+input.hours+" horas."},data:{found:false}};
  var p=duo.call("location.search",{query:ev.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:ev.title+" is at "+ev.place+", which I couldn't find on the map.",es:ev.title+" es en "+ev.place+", que no encuentro en el mapa."},data:{found:true}};
  var eta=duo.call("location.eta",{lat:p.lat,lon:p.lon}),leave=ev.startEpoch-eta.minutes*60-600,alert=false;
  if(leave>now+60){duo.call("notify.schedule",{id:"meeting_leave",title:"Leave for "+ev.title,body:eta.minutes+" min to "+ev.place,at:leave,timeSensitive:true});alert=true;}
  var g=duo.call("geofence.add",{id:"meeting",lat:p.lat,lon:p.lon,radius:150,title:"You're at "+ev.title,place:ev.place});
 }catch(e){return denied(e)}
 var en=ev.title+" at "+hm(ev.startEpoch)+" is at "+ev.place+", "+eta.minutes+" min away by car."+(alert?" I'll tell you to leave at "+hm(leave)+".":" Leave now.")+(g.added?" I'll check you in when you arrive.":"");
 var es=ev.title+" a las "+hm(ev.startEpoch)+" es en "+ev.place+", a "+eta.minutes+" min en coche."+(alert?" Te aviso para salir a las "+hm(leave)+".":" Sal ya.")+(g.added?" Te aviso cuando llegues.":"");
 return {text:{en:en,es:es},data:{found:true,title:ev.title,minutes:eta.minutes,checkIn:g.added}};
}

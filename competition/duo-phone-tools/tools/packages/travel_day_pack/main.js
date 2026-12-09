function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 var now=Math.floor(Date.now()/1000),dep=input.departsInMinutes?now+input.departsInMinutes*60:null,name="your flight";
 try{
  if(!dep){var ev=duo.call("calendar.events",{from:now,to:now+36*3600,includeAllDay:false,limit:50}).events;
   for(var i=0;i<ev.length&&!dep;i++)if(/flight|vuelo|\bIB ?\d|\bVY ?\d|\bUX ?\d|airport|aeropuerto/i.test(ev[i].title+" "+(ev[i].location||""))){dep=ev[i].startEpoch;name=ev[i].title;}}
  if(!dep)return {text:{en:"No flight in your calendar for the next 36 hours. Tell me when it leaves and I'll plan the day.",es:"No hay vuelos en tu calendario en las próximas 36 horas. Dime a qué hora sale y planeo el día."},data:{found:false}};
  var a=duo.call("location.search",{query:input.airport,near:"here",limit:1})[0];
  if(!a)return {text:{en:"I couldn't find the airport.",es:"No encuentro el aeropuerto."},data:{found:true}};
  var eta=duo.call("location.eta",{lat:a.lat,lon:a.lon}),leave=dep-7200-eta.minutes*60,b=duo.call("battery.info",{});
  var items=input.items.split(/\s*,\s*/).filter(function(x){return x}).slice(0,10);
  var plan="Leave for "+a.name+" at "+hm(Math.max(leave,now))+" ("+eta.minutes+" min), alert then, and add "+items.length+" packing reminders?";
  if(!duo.call("user.confirm",{question:plan,faceID:true,reason:"Set up your travel day"}))return {text:{en:"Okay, nothing set.",es:"Vale, no he preparado nada."},data:{set:false}};
  if(leave>now+60)duo.call("notify.schedule",{id:"airport",title:"Leave for "+a.name,body:name+" at "+hm(dep),at:leave,timeSensitive:true});
  var r=duo.call("reminders.add",{items:items.map(function(t){return {title:t,due:Math.max(leave,now+600)}})});
 }catch(e){return denied(e)}
 var low=b.percent!==null&&b.percent<50&&!b.charging;
 var en="Leave for "+a.name+" at "+hm(Math.max(leave,now))+", "+eta.minutes+" min by car, 2 h before "+name+" at "+hm(dep)+". Added "+(r.added||0)+" packing reminders. Battery "+b.percent+"%"+(low?": charge before you go.":".");
 var es="Sal hacia "+a.name+" a las "+hm(Math.max(leave,now))+", "+eta.minutes+" min en coche, 2 h antes del vuelo de las "+hm(dep)+". He añadido "+(r.added||0)+" recordatorios para la maleta. Batería al "+b.percent+"%"+(low?": cárgala antes de salir.":".");
 return {text:{en:en,es:es},data:{set:true,minutes:eta.minutes,reminders:r.added||0}};
}

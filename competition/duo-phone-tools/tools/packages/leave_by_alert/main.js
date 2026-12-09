function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function target(input){
 var now=Date.now()/1000;
 if(input.inMinutes)return now+input.inMinutes*60;
 var m=/^(\d{1,2}):(\d{2})$/.exec(input.arriveBy||"");
 if(m){var d=new Date();d.setHours(+m[1],+m[2],0,0);var t=d.getTime()/1000;return t<now?t+86400:t;}
 var p=Date.parse(input.arriveBy||"");return isNaN(p)?null:p/1000;
}
function run(input){
 var at=target(input);if(!at)throw new Error("arriveBy must be like 18:30 or give inMinutes");
 try{
  var p=duo.call("location.search",{query:input.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:"I couldn't find "+input.place+".",es:"No he encontrado "+input.place+"."},data:{found:false}};
  var eta=duo.call("location.eta",{lat:p.lat,lon:p.lon,transport:input.transport});
  var leave=at-eta.minutes*60-input.buffer*60,now=Date.now()/1000;
  if(leave<=now+60){var late=Math.round((now+eta.minutes*60-at)/60);
   return {text:{en:"Leave now: "+p.name+" is "+eta.minutes+" min away"+(late>0?", so you'll be about "+late+" min late.":", you'll just make it."),
    es:"Sal ya: "+p.name+" está a "+eta.minutes+" min"+(late>0?", así que llegarás unos "+late+" min tarde.":", llegarás justo.")},data:{leaveNow:true,minutes:eta.minutes,late:Math.max(late,0)}};}
  duo.call("notify.schedule",{id:"leave",title:"Leave now for "+p.name,body:eta.minutes+" min to get there by "+hm(at),at:Math.round(leave),timeSensitive:true});
 }catch(e){return denied(e)}
 return {text:{en:"Leave at "+hm(leave)+" for "+p.name+" ("+eta.minutes+" min, "+input.buffer+" min spare). I'll alert you then.",
  es:"Sal a las "+hm(leave)+" hacia "+p.name+" ("+eta.minutes+" min, "+input.buffer+" min de margen). Te aviso a esa hora."},data:{leaveNow:false,leaveAt:Math.round(leave),minutes:eta.minutes}};
}

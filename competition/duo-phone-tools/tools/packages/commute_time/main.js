function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 var es={home:"casa",work:"el trabajo"};
 try{
  if(input.setHere){var h=duo.call("location.current",{precise:true});duo.call("store.set",{key:input.setHere,value:{lat:h.lat,lon:h.lon}});
   return {text:{en:"Saved this place as "+input.setHere+".",es:"He guardado este sitio como "+es[input.setHere]+"."},data:{saved:input.setHere}};}
  var t=duo.call("store.get",{key:input.to});
  if(!t)return {text:{en:"I don't know where "+input.to+" is yet. Ask me from there to save it.",es:"Aún no sé dónde está "+es[input.to]+". Pídemelo desde allí para guardarlo."},data:{known:false}};
  var car=duo.call("location.eta",{lat:t.lat,lon:t.lon,transport:"automobile"}),bus=duo.call("location.eta",{lat:t.lat,lon:t.lon,transport:"transit"});
 }catch(e){return denied(e)}
 return {text:{en:"To "+input.to+": "+car.minutes+" min by car, "+bus.minutes+" min by public transport ("+km(car.meters)+").",
  es:"A "+es[input.to]+": "+car.minutes+" min en coche, "+bus.minutes+" min en transporte público ("+km(car.meters)+")."},data:{known:true,car:car.minutes,transit:bus.minutes}};
}

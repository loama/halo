function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{
  if(input.save){var h=duo.call("location.current",{precise:true});duo.call("store.set",{key:"spot",value:{lat:h.lat,lon:h.lon,at:Math.round(h.epoch)}});
   return {text:{en:"Saved this spot as where you parked.",es:"He guardado este sitio como donde has aparcado."},data:{saved:true}};}
  var spot=null,fences=duo.call("geofence.list",{});
  for(var i=0;i<fences.length;i++)if(fences[i].id==="tool.parking")spot={lat:fences[i].lat,lon:fences[i].lon,note:fences[i].title.replace(/^Your car is here ?\(?|\)$/g,"")};
  if(!spot)spot=duo.call("store.get",{key:"spot"});
  if(!spot)return {text:{en:"You haven't saved a parking spot yet. Say \"I parked here\" when you leave the car.",es:"Aún no has guardado dónde aparcaste. Di \"he aparcado aquí\" al dejar el coche."},data:{found:false}};
  var eta=duo.call("location.eta",{lat:spot.lat,lon:spot.lon,transport:"walking"});
 }catch(e){return denied(e)}
 var url="https://maps.apple.com/?ll="+spot.lat+","+spot.lon;
 var note=spot.note?" ("+spot.note+")":"",when=spot.at?" Saved at "+hm(spot.at)+".":"",whenEs=spot.at?" Guardado a las "+hm(spot.at)+".":"";
 return {text:{en:"Your car is "+km(eta.straightMeters)+" away"+note+", about "+eta.minutes+" min on foot."+when+" Maps: "+url,
  es:"Tu coche está a "+km(eta.straightMeters)+note+", a unos "+eta.minutes+" min andando."+whenEs+" Mapa: "+url},data:{found:true,minutes:eta.minutes,meters:eta.straightMeters,mapsURL:url}};
}

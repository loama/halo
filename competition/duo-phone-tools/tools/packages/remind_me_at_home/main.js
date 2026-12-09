function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 var home,saved="",savedEs="";
 try{
  if(input.setHomeHere){var h=duo.call("location.current",{precise:true});home={lat:h.lat,lon:h.lon};duo.call("store.set",{key:"home",value:home});saved="Saved this place as home. ";savedEs="He guardado este sitio como casa. ";}
  else home=duo.call("store.get",{key:"home"});
  if(!home){
   var v=duo.call("location.visits",{hours:168}).visits,best=null;
   for(var i=0;i<v.length;i++)if(v[i].departure&&(!best||v[i].minutes>best.minutes))best=v[i];
   if(best&&best.minutes>=240){home={lat:best.lat,lon:best.lon};duo.call("store.set",{key:"home",value:home});}
  }
  if(!home)return {text:{en:"I don't know where home is yet. Ask me again from home with \"set home here\", or turn on place tracking.",
   es:"Aún no sé dónde está tu casa. Vuelve a pedírmelo desde casa con \"guardar casa aquí\", o activa el seguimiento de lugares."},data:{set:false}};
  var r=duo.call("geofence.add",{id:"home_"+Math.floor(Date.now()/1000)%100000,lat:home.lat,lon:home.lon,radius:150,title:input.text,place:"home"});
 }catch(e){return denied(e)}
 if(!r.added)return {text:{en:saved+"Okay, I didn't set the reminder.",es:savedEs+"Vale, no he puesto el recordatorio."},data:{set:false}};
 return {text:{en:saved+"I'll remind you \""+input.text+"\" when you get home.",es:savedEs+"Te recordaré \""+input.text+"\" cuando llegues a casa."},data:{set:true,id:r.id}};
}

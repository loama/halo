function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{
  var p=duo.call("location.search",{query:input.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:"I couldn't find "+input.place+" near you.",es:"No he encontrado "+input.place+" cerca de ti."},data:{set:false}};
  var r=duo.call("geofence.add",{lat:p.lat,lon:p.lon,radius:150,title:input.text,place:p.name});
 }catch(e){return denied(e)}
 if(!r.added)return {text:{en:"Okay, I didn't set the reminder.",es:"Vale, no he puesto el recordatorio."},data:{set:false}};
 return {text:{en:"I'll remind you \""+input.text+"\" when you get to "+p.name+" ("+addr(p)+").",es:"Te recordaré \""+input.text+"\" cuando llegues a "+p.name+" ("+addr(p)+")."},data:{set:true,place:p.name}};
}

function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{
  var h=duo.call("location.current",{precise:true}),p=duo.call("location.place",{lat:h.lat,lon:h.lon});
  var r=duo.call("geofence.add",{lat:h.lat,lon:h.lon,radius:input.radius,title:input.text,place:addr(p),onExit:true,onEnter:false});
 }catch(e){return denied(e)}
 if(!r.added)return {text:{en:"Okay, I didn't set the reminder.",es:"Vale, no he puesto el recordatorio."},data:{set:false}};
 return {text:{en:"I'll remind you \""+input.text+"\" when you leave "+addr(p)+".",es:"Te recordaré \""+input.text+"\" cuando salgas de "+addr(p)+"."},data:{set:true,id:r.id}};
}

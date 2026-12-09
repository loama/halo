function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var r=duo.call("location.track",{mode:"visits",on:input.on});}catch(e){return denied(e)}
 if(r.declined)return {text:{en:"Okay, I left it off.",es:"Vale, lo he dejado desactivado."},data:{on:false}};
 if(!r.on)return {text:{en:"Place tracking is off.",es:"El seguimiento de lugares está desactivado."},data:{on:false}};
 return {text:{en:"Place tracking is on. Duo notes where you stay, and it stays on this iPhone.",es:"El seguimiento de lugares está activado. Duo anota dónde te quedas, y se queda en este iPhone."},data:{on:true}};
}

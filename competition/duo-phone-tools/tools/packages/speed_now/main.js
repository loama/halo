function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var l=duo.call("location.current",{precise:true});}catch(e){return denied(e)}
 if(l.speed===null||l.speed===undefined)return {text:{en:"I can't tell your speed right now; GPS needs a moment of movement.",es:"Ahora no puedo saber tu velocidad; el GPS necesita que te muevas un poco."},data:{kmh:null}};
 var k=Math.round(l.speed*3.6);
 if(k<1)return {text:{en:"You're not moving.",es:"No te estás moviendo."},data:{kmh:0}};
 return {text:{en:"You're going about "+k+" km/h.",es:"Vas a unos "+k+" km/h."},data:{kmh:k}};
}

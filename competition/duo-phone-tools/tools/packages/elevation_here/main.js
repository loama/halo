function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 var a=null,l=null,err=null;
 try{a=duo.call("motion.altitude",{seconds:2});}catch(e){err=e}
 try{l=duo.call("location.current",{precise:true});}catch(e){err=e}
 var m=a&&a.absoluteMeters!==null?a.absoluteMeters:(l?l.altitude:null);
 if(m===null||m===undefined)return denied(err||new Error("no altitude here"));
 var pr=a?", air pressure "+a.pressureKPa+" kPa":"",prEs=a?", presión del aire "+a.pressureKPa+" kPa":"";
 return {text:{en:"You're about "+Math.round(m)+" m above sea level"+pr+".",es:"Estás a unos "+Math.round(m)+" m sobre el nivel del mar"+prEs+"."},data:{meters:Math.round(m),pressureKPa:a?a.pressureKPa:null}};
}

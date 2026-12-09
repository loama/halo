function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var p=duo.call("location.search",{query:input.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:"I couldn't find "+input.place+".",es:"No he encontrado "+input.place+"."},data:{opened:false}};
  var q=encodeURIComponent(p.name),ll=p.lat+","+p.lon,url={apple:"https://maps.apple.com/?q="+q+"&ll="+ll,google:"comgooglemaps://?q="+q+"&center="+ll,waze:"waze://?ll="+ll+"&navigate=yes"}[input.app];
  var r=duo.call("open.url",{url:url});}catch(e){return denied(e)}
 var app={apple:"Apple Maps",google:"Google Maps",waze:"Waze"}[input.app];
 if(!r.opened)return {text:{en:"I couldn't open "+app+".",es:"No he podido abrir "+app+"."},data:{opened:false}};
 return {text:{en:"Opened "+p.name+" in "+app+".",es:"He abierto "+p.name+" en "+app+"."},data:{opened:true}};
}

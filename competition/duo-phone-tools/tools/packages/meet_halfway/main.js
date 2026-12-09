function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{
  var h=duo.call("location.current",{}),p=duo.call("location.search",{query:input.place,near:"here",limit:1})[0];
  if(!p)return {text:{en:"I couldn't find "+input.place+".",es:"No he encontrado "+input.place+"."},data:{found:false}};
  var lat=Math.round((h.lat+p.lat)/2*1e4)/1e4,lon=Math.round((h.lon+p.lon)/2*1e4)/1e4;
  var s=duo.call("location.search",{query:input.what,lat:lat,lon:lon,limit:3});
 }catch(e){return denied(e)}
 if(!s.length)return {text:{en:"Halfway is around "+lat+", "+lon+", but I found no "+input.what+" there.",es:"El punto medio está por "+lat+", "+lon+", pero no hay "+input.what+" allí."},data:{found:false}};
 var n=s.map(function(x){return x.name+" ("+addr(x)+")"}).join("; ");
 return {text:{en:"Halfway between you and "+p.name+": "+n+".",es:"A medio camino entre tú y "+p.name+": "+n+"."},data:{found:true,first:s[0].name,lat:lat,lon:lon}};
}

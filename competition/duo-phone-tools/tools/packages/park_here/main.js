function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 var here,place;
 try{here=duo.call("location.current",{precise:true});place=duo.call("location.place",{lat:here.lat,lon:here.lon});}catch(e){return denied(e)}
 var extra=[input.level?"level "+input.level:"",input.note||""].filter(function(x){return x}).join(", ");
 var extraEs=[input.level?"planta "+input.level:"",input.note||""].filter(function(x){return x}).join(", ");
 var r=duo.call("geofence.add",{id:"parking",lat:here.lat,lon:here.lon,radius:100,title:"Your car is here"+(extra?" ("+extra+")":""),place:addr(place)});
 if(!r.added)return {text:{en:"Okay, I didn't save the spot.",es:"Vale, no he guardado el sitio."},data:{saved:false}};
 var en="Saved where you parked: "+addr(place)+(extra?", "+extra:"")+". I'll tell you when you're back near it. Maps: "+here.mapsURL;
 var es="He guardado dónde has aparcado: "+addr(place)+(extraEs?", "+extraEs:"")+". Te aviso cuando vuelvas cerca. Mapa: "+here.mapsURL;
 return {text:{en:en,es:es},data:{saved:true,lat:here.lat,lon:here.lon,note:input.note,level:input.level}};
}
